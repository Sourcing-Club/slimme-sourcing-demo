"""Nep-Open WebUI voor de integratietest (alleen CI, nooit in productie).

Doet zich voor als de OpenAI-compatibele API van Open WebUI: GET /api/models en POST /api/chat/completions.
Het "model" is een vaste regel: de eerste regel van de vacature is de titel en de zoekterm, de tweede regel een eis.
Zo is de uitkomst elke keer hetzelfde en hoeft er geen echt taalmodel te draaien.
"""

import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API_KEY = os.environ.get("FAKE_OPENWEBUI_API_KEY", "")
MODEL = os.environ.get("FAKE_OPENWEBUI_MODEL", "nep-model")


def answer_for(vacancy: str, wants_english: bool) -> dict:
    lines = [line.strip() for line in vacancy.splitlines() if line.strip()]
    title = lines[0] if lines else "Vacature"
    requirement = lines[1] if len(lines) > 1 else "Diploma verplicht"
    answer = {
        "vacancyTitle": title,
        "searchTerms": [title],
        "requirements": [{"label": requirement, "kind": "education", "mustHave": True}],
        "educationLevel": None,
    }
    if wants_english:
        answer["searchTermsEnglish"] = [title]
    return answer


class Handler(BaseHTTPRequestHandler):
    def _authorized(self) -> bool:
        return not API_KEY or self.headers.get("Authorization") == f"Bearer {API_KEY}"

    def _send(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send(200, {"status": True})
        elif not self._authorized():
            self._send(401, {"detail": "Not authenticated"})
        elif self.path == "/api/models":
            self._send(200, {"data": [{"id": MODEL}]})
        else:
            self._send(404, {"detail": "Not Found"})

    def do_POST(self) -> None:
        if not self._authorized():
            self._send(401, {"detail": "Not authenticated"})
            return
        if self.path != "/api/chat/completions":
            self._send(404, {"detail": "Not Found"})
            return
        body = json.loads(
            self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}"
        )
        user = next(
            (m["content"] for m in body.get("messages", []) if m.get("role") == "user"),
            "",
        )
        match = re.search(r"<vacancy>\s*(.*?)\s*</vacancy>", user, re.DOTALL)
        schema = json.dumps(body.get("response_format", {}))
        answer = answer_for(
            match.group(1) if match else user, "searchTermsEnglish" in schema
        )
        self._send(
            200,
            {
                "model": body.get("model", MODEL),
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": json.dumps(answer)},
                    }
                ],
                "usage": {"prompt_tokens": len(user) // 4, "completion_tokens": 50},
            },
        )

    def log_message(self, format, *args) -> None:  # geen vacaturetekst in de log
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
