"""One LLM call through the Claude Code CLI (`claude -p`), on your own subscription.

Used by the local server (app.py) and the tests. Trimmed from Reacher's llm.py: only the CLI path is kept. Settings (environment variables):

    CLAUDE_CODE_MODEL    model for the call           default claude-sonnet-5-5
    CLAUDE_CODE_EFFORT   reasoning effort             default medium
    CLAUDE_CODE_TIMEOUT  seconds before giving up     default 180

The CLI can't set temperature, so the variation levels in core/variation-levels.md
have to work on instructions alone, which is what the Claude app does too.
"""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMUnavailableError(RuntimeError):
    def __init__(self, message: str, limit_reached: bool = False):
        super().__init__(message)
        self.limit_reached = limit_reached


def _env(name: str, default: str) -> str:
    return (os.getenv(name) or default).strip()


def _looks_like_limit(text: str) -> bool:
    text = (text or "").lower()
    return "limit" in text and ("usage" in text or "rate" in text or "reached" in text)


def _claude_command() -> str:
    command = shutil.which("claude.exe") or shutil.which("claude.cmd") or shutil.which("claude")
    if command is None:
        raise LLMUnavailableError("Claude Code is not installed or not on PATH (the 'claude' command).")
    return command


def _with_schema(user: str, schema: type[BaseModel] | None) -> str:
    if schema is None:
        return user
    json_schema = json.dumps(schema.model_json_schema())
    return f"{user}\n\nReply with only a JSON object matching this schema, and no other text:\n{json_schema}"


def _parse_reply(text: str, schema: type[T] | None) -> T | str:
    """Strip a ```json fence if the model added one, then validate against the schema."""
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip() if "\n" in text else ""
    if schema is None:
        return text
    return schema.model_validate_json(text)


def claude_call(system: str, user: str, schema: type[T] | None = None) -> T | str:
    prompt = _with_schema(user, schema)
    timeout = float(_env("CLAUDE_CODE_TIMEOUT", "180"))
    effort = _env("CLAUDE_CODE_EFFORT", "medium")

    with tempfile.TemporaryDirectory() as work:
        system_file = Path(work) / "system.txt"
        system_file.write_text(system, encoding="utf-8")
        cmd = [
            _claude_command(), "-p",
            "--model", _env("CLAUDE_CODE_MODEL", "claude-sonnet-5-5"),
            "--output-format", "json",
            "--system-prompt-file", str(system_file),
            "--tools", "",
            "--strict-mcp-config",
            "--no-session-persistence",
        ]
        if effort:
            cmd.extend(["--effort", effort])
        # Without the API key in the environment, the CLI uses the subscription.
        env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
        try:
            result = subprocess.run(
                cmd, input=prompt, cwd=work, capture_output=True, text=True,
                encoding="utf-8", timeout=timeout, env=env,
                # Run from a window-less server (pythonw), the CLI would otherwise flash a console.
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.TimeoutExpired:
            raise LLMUnavailableError(f"Claude Code took longer than {timeout:g}s; raise CLAUDE_CODE_TIMEOUT.") from None

    if result.returncode != 0 and not result.stdout.strip():
        err = result.stderr.strip()
        raise LLMUnavailableError(f"Claude Code failed: {err}", limit_reached=_looks_like_limit(err))

    try:
        reply = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise LLMUnavailableError("Claude Code returned output that is not JSON.") from None
    if reply.get("is_error"):
        detail = str(reply.get("result") or reply.get("subtype"))
        raise LLMUnavailableError(f"Claude Code failed: {detail}", limit_reached=_looks_like_limit(detail))

    return _parse_reply(reply["result"], schema)
