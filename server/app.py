"""Local rephrase server for the Gmail extension.

    python server/app.py          # run in a console
    pythonw server/app.py         # run with no window (what auto-start uses)

Endpoints (http://127.0.0.1:8787):
    GET  /health      {"ok": true, "provider": "claude_cli"}
    POST /rephrase    body: RephraseRequest JSON, reply: core/output-contract.md JSON

Settings (environment variables):
    REPHRASE_PORT          default 8787
    LLM_PROVIDER           claude_cli (only one so far; anthropic_api is planned for deployment)
    ALLOWED_EXTENSION_ID   if set, only that Chrome extension may call /rephrase
    CLAUDE_CODE_MODEL / CLAUDE_CODE_EFFORT / CLAUDE_CODE_TIMEOUT   see llm.py

Only accepts connections from this computer, and refuses requests from web pages: a request
must come from a Chrome extension (Origin chrome-extension://...) or carry no Origin at all
(curl, scripts, tests).
"""
import json
import logging
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field, ValidationError

sys.path.insert(0, str(Path(__file__).parent))
from llm import LLMUnavailableError, claude_call  # noqa: E402
from prompt import Rephrase, build_system, format_input  # noqa: E402

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[RotatingFileHandler(LOG_DIR / "server.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")]
    + ([logging.StreamHandler()] if sys.stderr else []),   # pythonw has no console
)
log = logging.getLogger("rephrase")


class ThreadMessage(BaseModel):
    sender: str = Field("", alias="from")
    to: str = ""
    date: str = ""
    body: str


class Recipients(BaseModel):
    """Each entry "Name <address>" or just "address" (core/recipients.md)."""
    to: list[str] = []
    cc: list[str] = []
    bcc: list[str] = []


class Sender(BaseModel):
    """The user, for the sign-off (core/recipients.md, "Sign-off")."""
    name: str = ""
    has_signature: bool = False           # a Gmail signature is added below the draft


class RephraseRequest(BaseModel):
    draft: str = Field(min_length=1)
    thread: list[ThreadMessage] = []
    recipients: Optional[Recipients] = None   # None: not known (the model uses the thread)
    sender: Optional[Sender] = None
    request: str = ""                     # free text, e.g. "make it shorter" (later: the text box)
    tone: Optional[str] = None            # set only when the user picked it; otherwise inferred
    level: Optional[int] = Field(None, ge=1, le=5)
    purpose: Optional[str] = None


def request_text(req: RephraseRequest) -> str:
    """What the user asked, in words, as the Skill expects it. Unset settings stay unsaid,
    so the model infers them (core/settings.md)."""
    text = req.request.strip() or "Rephrase my draft."
    chosen = [f"tone: {req.tone}" if req.tone else "",
              f"level: {req.level}" if req.level else "",
              f"purpose: {req.purpose}" if req.purpose else ""]
    chosen = [c for c in chosen if c]
    if chosen:
        text += " Settings I picked: " + ", ".join(chosen) + "."
    return text


def rephrase(req: RephraseRequest) -> Rephrase:
    provider = (os.getenv("LLM_PROVIDER") or "claude_cli").strip().lower()
    if provider != "claude_cli":
        raise LLMUnavailableError(f"LLM_PROVIDER={provider!r} is not supported yet; use claude_cli.")
    thread = [m.model_dump(by_alias=True) for m in req.thread]
    recipients = req.recipients.model_dump() if req.recipients else None
    sender = req.sender.model_dump() if req.sender else None
    out = claude_call(build_system(),
                      format_input(request_text(req), thread, req.draft, recipients, sender), Rephrase)
    if out.save_action == "send":          # never send: the extension only writes into the draft
        out.save_action = "update_draft"
    return out


class Handler(BaseHTTPRequestHandler):
    server_version = "GmailRephrase/0.1"

    def log_message(self, fmt, *args):     # route http.server's access log to our log
        log.info("%s %s", self.address_string(), fmt % args)

    def _send(self, status: int, payload: dict) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _origin_allowed(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True
        allowed_id = (os.getenv("ALLOWED_EXTENSION_ID") or "").strip()
        if allowed_id:
            return origin == f"chrome-extension://{allowed_id}"
        return origin.startswith("chrome-extension://")

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"ok": True, "provider": os.getenv("LLM_PROVIDER") or "claude_cli"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/rephrase":
            return self._send(404, {"error": "not found"})
        if not self._origin_allowed():
            log.warning("refused origin %s", self.headers.get("Origin"))
            return self._send(403, {"error": "origin not allowed"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            req = RephraseRequest.model_validate_json(self.rfile.read(length))
        except (ValueError, ValidationError) as exc:
            return self._send(400, {"error": f"bad request: {str(exc)[:300]}"})

        started = time.monotonic()
        try:
            out = rephrase(req)
        except LLMUnavailableError as exc:
            log.error("rephrase failed: %s", exc)
            return self._send(429 if exc.limit_reached else 503,
                              {"error": str(exc), "limit_reached": exc.limit_reached})
        except ValueError as exc:          # model reply didn't match the schema
            log.error("bad model reply: %s", str(exc)[:300])
            return self._send(502, {"error": "The model's reply was not in the expected format. Try again."})
        log.info("rephrased: %d chars, %d thread msgs, tone=%s level=%s purpose=%s, %.1fs",
                 len(req.draft), len(req.thread), out.tone, out.level, out.purpose,
                 time.monotonic() - started)
        self._send(200, out.model_dump())


def main() -> None:
    port = int(os.getenv("REPHRASE_PORT") or 8787)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    log.info("listening on http://127.0.0.1:%d", port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
