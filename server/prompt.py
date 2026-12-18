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


def _many_greeting(to: list[str]) -> str:
    """recipients.md: four or more in To → name only the first. Stated outright, because the
    model otherwise tends to list everyone."""
    if len(to) < 4:
        return ""
    named = [re.sub(r"\s*<[^>]*>$", "", r).strip() for r in to]
    named = [n for n in named if n and "@" not in n and not n.startswith("me, the user")]
    if not named:
        return (f"  Greeting: To has {len(to)} people and none has a name, "
                f"so greet them as 'Hi all,'.")
    first = named[0].split()[0]
    return (f"  Greeting: To has {len(to)} people (four or more), so name only the first: "
            f"'Hi {first} and all,' (formal: 'Dear {named[0]} and all,'). Do not list the others.")


def format_input(request: str, thread: list[dict], draft: str,
                 recipients: dict | None = None, sender: dict | None = None) -> str:
    """thread: oldest first, each {"from", "to", "date", "body"}.
    recipients: {"to": [...], "cc": [...], "bcc": [...]}, or None when not known.
    sender: {"name", "has_signature"}, or None when not known."""
    lines = [f"User's request: {request}", ""]
    if sender is not None:
        lines.append(f"From (the user): {sender.get('name') or '(name not known)'}")
        lines.append("Gmail signature: " + ("added below the draft (has the user's name)"
                                            if sender.get("has_signature") else "none"))
        lines.append("")
    if recipients is not None:
        lines.append("Recipients of this draft (see recipients.md):")
        for field in ("to", "cc", "bcc"):
            names = recipients.get(field) or []
            lines.append(f"  {field.capitalize()}: {', '.join(names) if names else '(none)'}")
        hint = _many_greeting(recipients.get("to") or [])
        if hint:
            lines.append(hint)
        lines.append("")
    if thread:
        lines.append(f"Thread ({len(thread)} messages, oldest first):")
        for i, m in enumerate(thread, 1):
            lines.append(f"--- message {i} · from {m.get('from', '')} · to {m.get('to', '')} · "
                         f"{m.get('date', '')}\n{m.get('body', '')}")
    else:
        lines.append("Thread: none (new email).")
    lines += ["", "Draft:", draft]
    return "\n".join(lines)
