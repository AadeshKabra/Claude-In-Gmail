"""The rephrase prompt, shared by the local server and the tests.

The system prompt is SKILL.md + every core/*.md file + a note for surfaces that call the
model directly (no Gmail connector). It is rebuilt on every call, so edits to core/ take
effect without restarting the server.
"""
import re
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "core"
SKILL = ROOT / "skill" / "gmail-rephrase" / "SKILL.md"


class Rephrase(BaseModel):
    """core/output-contract.md's JSON form, plus what step 6 would do."""
    tone: str
    tone_source: str
    level: int
    purpose: str
    secondary_purpose: Optional[str] = None
    purpose_source: str
    subject: Optional[str] = None
    body: str
    flags: list[str] = []
    changes: str = ""
    thread_brief: str = ""
    save_action: Literal["update_draft", "create_draft", "none", "send"]
    note_to_user: str = ""


SURFACE_NOTE = """
# Direct-call mode

You are called directly by an app (the Gmail extension or the test runner), not in a chat.
The Gmail connector is not available: the user's request, the thread (as get_thread would
return it) and the draft (as get_draft would return it) are given in the message. Do workflow
steps 2 to 5 exactly as the Skill says.

Instead of the chat output, reply with the JSON form from output-contract.md, plus:
- save_action: what you would do in step 6: "update_draft" when rephrasing an existing draft,
  "create_draft" for a new email or reply, "none" if you would only show the rewrite, or "send".
- note_to_user: anything you would say to the user besides the settings line, rewrite, flags and
  changes (a refusal, a clarification). Empty if nothing. A problem the user should fix before
  sending always goes in flags, never only here: the app shows flags next to the rewrite.
Always fill thread_brief when there is a thread of 5 or more messages.
"""


def _strip_frontmatter(text: str) -> str:
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)


def build_spec() -> str:
    parts = []
    for path in sorted(CORE.glob("*.md")):
        parts.append(f"## references/{path.name}\n\n{path.read_text(encoding='utf-8')}")
    return "# Reference files\n\n" + "\n\n".join(parts)


def build_system(spec: str | None = None) -> str:
    skill = _strip_frontmatter(SKILL.read_text(encoding="utf-8"))
    return f"{skill}\n\n{spec or build_spec()}\n\n{SURFACE_NOTE}"


def format_input(request: str, thread: list[dict], draft: str) -> str:
    """thread: oldest first, each {"from", "to", "date", "body"}."""
    lines = [f"User's request: {request}", ""]
    if thread:
        lines.append(f"Thread ({len(thread)} messages, oldest first):")
        for i, m in enumerate(thread, 1):
            lines.append(f"--- message {i} · from {m.get('from', '')} · to {m.get('to', '')} · "
                         f"{m.get('date', '')}\n{m.get('body', '')}")
    else:
        lines.append("Thread: none (new email).")
    lines += ["", "Draft:", draft]
    return "\n".join(lines)
