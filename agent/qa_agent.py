"""QA agent: plan tests, check coverage, execute, triage, gate."""
import json
import os
import re
import sys
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent.llm import ask_json          # noqa: E402
from app.claims_api import Handler      # noqa: E402

PROMPT = """You are a senior QA engineer.
Write API test cases for the requirement below.
Cover every rule ID, boundaries and negative input.
Return only a JSON list. Each item has: id, rule, title,
payload (object), code (200 or 400),
status (APPROVED, DENIED, PENDED or null).
Do not invent rules. Use synthetic data only.
"""


def valid(case):
    """Guardrail: accept only well-formed model output."""
    return (isinstance(case, dict)
            and isinstance(case.get("payload"), dict)
            and case.get("code") in (200, 400)
            and case.get("status") in
            ("APPROVED", "DENIED", "PENDED", None)
            and all(k in case for k in ("id", "rule", "title")))


def plan(requirement, live):
    """Generate cases, then re-ask if a rule has no test."""
    rules = set(re.findall(r"R\d+", requirement))
    if not live:
        text = (ROOT / "agent/sample_cases.json").read_text()
        cases = json.loads(text)
    else:
        cases = []
        missing = rules
        for _ in range(3):              # hard stop on the loop
            extra = (f"\nRules still uncovered: {sorted(missing)}"
                     if cases else "")
            new = ask_json(PROMPT + requirement + extra)
            cases += [c for c in new if valid(c)]
            missing = rules - {c["rule"] for c in cases}
            if not missing:
                break
    return cases, sorted(rules - {c["rule"] for c in cases})


def execute(base, case):
    """Tool: call the API and compare with expectation."""
    req = urllib.request.Request(
        base + "/claims",
        data=json.dumps(case["payload"]).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as res:
            code, body = res.status, json.load(res)
    except urllib.error.HTTPError as err:
        code, body = err.code, json.load(err)
    ok = (code == case["code"]
          and body.get("status") == case["status"])
    return {**case, "actual_code": code,
            "actual_status": body.get("status"), "passed": ok}


def triage(requirement, failures, live):
    if not failures:
        return "No failures."
    if not live:
        return "Offline mode: a human must triage the failures."
    return json.dumps(ask_json(
        "For each failed test say if it is a product defect or "
        "a wrong test, with the reason. Return JSON.\n"
        + requirement + json.dumps(failures)), indent=2)


def main():
    live = bool(os.getenv("GEMINI_API_KEY"))
    requirement = (ROOT / "requirements/claim_rules.md").read_text()
    cases, uncovered = plan(requirement, live)

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever,
                     daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    results = [execute(base, c) for c in cases]
    server.shutdown()

    failures = [r for r in results if not r["passed"]]
    gate = "PASS" if results and not failures \
        and not uncovered else "FAIL"    # code decides, not AI

    lines = [
        "# Quality Gate: " + gate,
        "Mode: " + ("LLM" if live else "offline sample cases"),
        f"Passed: {len(results) - len(failures)}/{len(results)}",
        f"Uncovered rules: {uncovered or 'none'}", "",
        "| ID | Rule | Title | Expected | Actual | Result |",
        "|---|---|---|---|---|---|"]
    for r in results:
        lines.append(
            f"| {r['id']} | {r['rule']} | {r['title']} "
            f"| {r['code']} {r['status']} "
            f"| {r['actual_code']} {r['actual_status']} "
            f"| {'PASS' if r['passed'] else 'FAIL'} |")
    lines += ["", "## Triage", triage(requirement, failures, live)]
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    (out / "report.md").write_text("\n".join(lines))
    (out / "cases.json").write_text(json.dumps(cases, indent=2))
    print("\n".join(lines))
    sys.exit(0 if gate == "PASS" else 1)


if __name__ == "__main__":
    main()
