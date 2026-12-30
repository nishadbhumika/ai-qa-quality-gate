"""Gemini REST call, standard library only."""
import json
import os
import urllib.request

MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
URL = ("https://generativelanguage.googleapis.com/v1beta/"
       "models/{}:generateContent")


def ask_json(prompt):
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json"},
    }
    req = urllib.request.Request(
        URL.format(MODEL),
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=60) as res:
        out = json.load(res)
    found = out.get("candidates") or [{}]
    parts = found[0].get("content", {}).get("parts")
    if not parts:
        reason = (out.get("promptFeedback", {}).get("blockReason")
                  or found[0].get("finishReason")
                  or "unknown")
        raise SystemExit(f"Quality Gate: FAIL, no AI answer ({reason})")
    return json.loads(parts[0]["text"])
