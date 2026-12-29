"""Tiny demo claims API. Set BUG=1 to plant a defect."""
import json
import os
from http.server import BaseHTTPRequestHandler


def adjudicate(claim):
    amount = claim.get("amount")
    if type(amount) not in (int, float) or amount <= 0:
        return 400, {"error": "invalid amount"}
    if claim.get("member_active") is not True:
        return 200, {"status": "DENIED"}
    if amount > 100000:
        return 200, {"status": "DENIED"}
    limit = 999 if os.getenv("BUG") == "1" else 1000
    if amount > limit and claim.get("prior_auth") is not True:
        return 200, {"status": "PENDED"}
    return 200, {"status": "APPROVED"}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        try:
            claim = json.loads(self.rfile.read(size))
            code, body = adjudicate(claim)
        except (ValueError, AttributeError):
            code, body = 400, {"error": "bad request"}
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass
