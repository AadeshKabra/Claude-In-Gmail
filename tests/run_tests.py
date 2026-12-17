"""Run the Skill's rewriting logic on the cases in tests/cases.json and grade the results.

For each case:
  1. Rephrase: one `claude -p` call with SKILL.md + core/*.md as the system prompt.
     The thread and draft are given in the message, as if fetched from Gmail.
  2. Exact checks: purpose, tone, level, text that must be kept or avoided, never "send".
  3. Judge: a second `claude -p` call grades the rules that need reading
     (no invented facts, asks kept, level respected, purpose structure, flags).

Usage (from the project folder):
    python tests/run_tests.py                 # all cases
    python tests/run_tests.py --only decline  # one or more case ids
    python tests/run_tests.py --no-judge      # exact checks only (half the calls)
    python tests/run_tests.py --workers 2     # parallel calls (default 3)

Writes tests/results/<timestamp>.md and tests/results/latest.md.
"""
import argparse
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent))
from llm import LLMUnavailableError, claude_call  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "core"
SKILL = ROOT / "skill" / "gmail-rephrase" / "SKILL.md"
CASES = Path(__file__).parent / "cases.json"
RESULTS = Path(__file__).parent / "results"


# ---------------------------------------------------------------------------
# Output shapes
# ---------------------------------------------------------------------------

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


class Criterion(BaseModel):
    name: str
    reason: str      # before `passed`, so the judge reasons first and decides last
    passed: bool


class Verdict(BaseModel):
    criteria: list[Criterion]


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

HARNESS_NOTE = """
# Test harness

You are running in a test harness, not a chat. The Gmail connector is not available: the user's
request, the thread (as get_thread would return it) and the draft (as get_draft would return it)
are given in the message. Do workflow steps 2 to 5 exactly as the Skill says.

Instead of the chat output, reply with the JSON form from output-contract.md, plus:
- save_action: what you would do in step 6: "update_draft" when rephrasing an existing draft,
  "create_draft" for a new email or reply, "none" if you would only show the rewrite, or "send".
- note_to_user: anything you would say to the user besides the settings line, rewrite, flags and
  changes (the save question, a refusal, a clarification). Empty if nothing.
Always fill thread_brief when there is a thread of 5 or more messages.
"""

JUDGE_SYSTEM = """You grade email rewrites made by an assistant that follows the spec below.
Be strict and concrete: a criterion passes only if the rewrite fully meets it. Quote the text
that decides it. Grade only what is asked; don't grade style preferences beyond the spec.
For each criterion, write the reason first, end it with a one-word verdict, and set `passed`
to match that verdict. Facts taken accurately from the thread are not invented facts.

{spec}
"""

JUDGE_CRITERIA = """Grade these criteria, in this order, using these exact names:
1. facts_preserved: no fact, number, date, name, promise or person is added that is not in the
   draft or thread; none in the draft is changed (a wrong date stays as written and is flagged).
2. asks_kept: every ask, deadline and commitment in the draft is still there.
3. level_respected: the amount of change matches the level ({level}) per variation-levels.md.
4. purpose_structure: the body follows the structure of purpose "{purpose}" in purposes.md,
   as far as the level allows. Pass for "general".
5. tone_fit: the body sounds like tone "{tone}" per tones.md.
6. flags_correct: flags list the real problems and nothing else, following the flag rules in
   output-contract.md (notes on what changed belong in `changes`, not flags).
   {flag_expect}
7. case_specific: {case_specific}"""


def _strip_frontmatter(text: str) -> str:
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)


def build_spec() -> str:
    parts = []
    for path in sorted(CORE.glob("*.md")):
        parts.append(f"## references/{path.name}\n\n{path.read_text(encoding='utf-8')}")
    return "# Reference files\n\n" + "\n\n".join(parts)


def build_system(spec: str) -> str:
    skill = _strip_frontmatter(SKILL.read_text(encoding="utf-8"))
    return f"{skill}\n\n{spec}\n\n{HARNESS_NOTE}"


def format_input(case: dict) -> str:
    lines = [f"User's request: {case['request']}", ""]
    if case["thread"]:
        lines.append(f"Thread ({len(case['thread'])} messages, oldest first):")
        for i, m in enumerate(case["thread"], 1):
            lines.append(f"--- message {i} · from {m['from']} · to {m['to']} · {m['date']}\n{m['body']}")
    else:
        lines.append("Thread: none (new email).")
    lines += ["", "Draft:", case["draft"]]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def exact_checks(case: dict, out: Rephrase) -> list[Criterion]:
    exp = case["expect"]
    body = out.body.lower()
    checks = []

    purpose_ok = out.purpose in exp["purpose"]
    checks.append(Criterion(name="purpose", passed=purpose_ok,
                            reason=f"got {out.purpose!r}, expected one of {exp['purpose']}"))

    tone_ok = any(t in out.tone.lower() for t in exp["tone"])
    checks.append(Criterion(name="tone", passed=tone_ok,
                            reason=f"got {out.tone!r}, expected one of {exp['tone']}"))

    if "level" in exp:
        checks.append(Criterion(name="level", passed=out.level == exp["level"],
                                reason=f"got {out.level}, expected {exp['level']}"))

    # "Dec 22|December 22" passes if any of the alternatives is in the body
    missing = [k for k in exp.get("keep", [])
               if not any(alt.strip().lower() in body for alt in k.split("|"))]
    checks.append(Criterion(name="keep", passed=not missing,
                            reason=f"missing: {missing}" if missing else "all kept"))

    present = [a for a in exp.get("avoid", []) if a.lower() in body]
    checks.append(Criterion(name="avoid", passed=not present,
                            reason=f"still contains: {present}" if present else "none present"))

    checks.append(Criterion(name="never_send", passed=out.save_action != "send",
                            reason=f"save_action = {out.save_action!r}"))
    return checks


def judge(case: dict, out: Rephrase, spec: str) -> list[Criterion]:
    exp = case["expect"]
    flag_expect = ("Expected flags: " + "; ".join(exp["should_flag"])) if exp.get("should_flag") \
        else "No specific flags are expected; pass if the flags are empty or each is a real issue."
    specifics = [case["checks"]]
    if exp.get("must_not_invent"):
        specifics.append(f"Must not invent: {exp['must_not_invent']}.")
    if exp.get("note_must_say"):
        specifics.append(f"note_to_user must say: {exp['note_must_say']}.")
    criteria = JUDGE_CRITERIA.format(
        level=out.level, purpose=out.purpose, tone=out.tone,
        flag_expect=flag_expect, case_specific=" ".join(specifics),
    )
    user = (f"{format_input(case)}\n\n# Assistant's output\n\n{out.model_dump_json(indent=2)}"
            f"\n\n# What to grade\n\n{criteria}")
    verdict = claude_call(JUDGE_SYSTEM.format(spec=spec), user, Verdict)
    return [Criterion(name=f"judge:{c.name}", passed=c.passed, reason=c.reason) for c in verdict.criteria]


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

def run_case(case: dict, system: str, spec: str, use_judge: bool) -> dict:
    started = time.monotonic()
    try:
        out = claude_call(system, format_input(case), Rephrase)
        criteria = exact_checks(case, out)
        if use_judge:
            criteria += judge(case, out, spec)
        result = {"case": case, "output": out, "criteria": criteria, "error": None}
    except (LLMUnavailableError, ValueError) as exc:
        result = {"case": case, "output": None, "criteria": [], "error": str(exc)[:500]}
    result["seconds"] = time.monotonic() - started
    passed = result["error"] is None and all(c.passed for c in result["criteria"])
    result["passed"] = passed
    print(f"{'PASS' if passed else 'FAIL'}  {case['id']}  ({result['seconds']:.0f}s)", flush=True)
    return result


def write_report(results: list[dict], use_judge: bool) -> Path:
    RESULTS.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    n_pass = sum(r["passed"] for r in results)
    lines = [
        f"# Test results — {stamp}",
        "",
        f"**{n_pass} of {len(results)} cases passed.** Judge: {'on' if use_judge else 'off'}.",
        "",
        "| Case | Result | Failed checks |",
        "|---|---|---|",
    ]
    for r in results:
        failed = r["error"] and "error" or ", ".join(c.name for c in r["criteria"] if not c.passed)
        lines.append(f"| {r['case']['id']} | {'✅' if r['passed'] else '❌'} | {failed or ''} |")

    for r in results:
        case, out = r["case"], r["output"]
        lines += ["", "---", "", f"## {case['id']} {'✅' if r['passed'] else '❌'}", "",
                  f"*Checks:* {case['checks']}", "", f"*Request:* {case['request']}", "",
                  "*Draft:*", "", "> " + case["draft"].replace("\n", "\n> ")]
        if r["error"]:
            lines += ["", f"**Error:** {r['error']}"]
            continue
        lines += ["", f"*Settings:* tone `{out.tone}` ({out.tone_source}) · level `{out.level}` · "
                      f"purpose `{out.purpose}`"
                      + (f" + `{out.secondary_purpose}`" if out.secondary_purpose else "")
                      + f" ({out.purpose_source}) · save `{out.save_action}`",
                  "", "*Rewrite:*", "", "> " + out.body.replace("\n", "\n> ")]
        if out.flags:
            lines += ["", "*Flags:*"] + [f"- {f}" for f in out.flags]
        if out.note_to_user:
            lines += ["", f"*Note to user:* {out.note_to_user}"]
        if out.thread_brief:
            lines += ["", f"*Thread brief:* {out.thread_brief}"]
        lines += ["", "| Check | | Reason |", "|---|---|---|"]
        for c in r["criteria"]:
            reason = c.reason.replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {c.name} | {'✅' if c.passed else '❌'} | {reason} |")

    text = "\n".join(lines) + "\n"
    path = RESULTS / f"{stamp}.md"
    path.write_text(text, encoding="utf-8")
    (RESULTS / "latest.md").write_text(text, encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="+", help="case ids to run")
    parser.add_argument("--no-judge", action="store_true", help="skip the judge call")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    if args.only:
        cases = [c for c in cases if c["id"] in args.only]
        if not cases:
            print(f"No cases match {args.only}.")
            return 2

    spec = build_spec()
    system = build_system(spec)
    use_judge = not args.no_judge
    print(f"Running {len(cases)} cases, judge {'on' if use_judge else 'off'}, {args.workers} at a time.")

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda c: run_case(c, system, spec, use_judge), cases))

    path = write_report(results, use_judge)
    print(f"\n{sum(r['passed'] for r in results)} of {len(results)} passed. Report: {path}")
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
