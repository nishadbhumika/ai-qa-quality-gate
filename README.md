# AI QA Agent: healthcare claims quality gate

A small learning project. The claims API and all data are
synthetic. It is not connected to any real company system.

## Flow
Requirement -> LLM writes test cases (JSON) -> schema guardrail
-> coverage check (re-asks up to 3 times) -> run against API
-> LLM triage of failures -> deterministic PASS/FAIL gate.

## Run (Python 3.10+, no packages to install)
    python -m unittest discover -s tests -v
    python agent/qa_agent.py

Without GEMINI_API_KEY it runs saved sample cases (no AI).
With the key it uses the LLM. BUG=1 plants a boundary defect.

## Design choices
- The model returns data, never code that gets executed.
- Code, not the model, decides the gate.
- A human reviews generated cases (reports/cases.json).

## Limits
One endpoint, simple schema check, no retries on API errors.
