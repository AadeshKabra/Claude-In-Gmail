<!-- Generated from core/ by scripts/build-skill.ps1. Edit the file in core/, not this copy. -->

# Output contract

What a rephrase returns, on every surface.

## Shown to the user

1. **Settings line:** tone, level and purpose, marking which were inferred. This is how the user checks and corrects the automatic choices in one action, so always show it, and keep it to one line.
   Example: `Tone: professional (auto) · Level: 2 · Purpose: nudge (auto)`
2. **The rewrite:** the email body only, ready to send. Include a subject line only when writing a new email or when the user asked to change it.
3. **Flags (only if any):** short bullets for problems **the user should act on before sending**. Every flag costs the user reading time, so most rewrites should have none. A flag must be one of:
   - a question or request from the other person that the draft doesn't answer,
   - a date, amount or name in the draft that conflicts with the thread (quote both),
   - a promise that contradicts something already agreed,
   - the draft mentions an attachment, but the draft has none,
   - something the purpose needs that only the user can supply, for example a nudge or firm follow-up with no deadline when one is clearly needed.

   **Not flags:** what you changed (that goes in *changes*), a missing sign-off name (Gmail adds the signature), a subject you suggested, or anything you can't point to a specific conflict for.
4. **Changes (level 3 and above, optional):** one or two lines on what changed and why, for example "Put the ask first; cut the opening apology."

Nothing else: no preamble ("Here's your rewritten email!"), no thread brief unless asked (see `thread-context.md`), no closing offers beyond the save question.

## Saved to Gmail

- Only after the user agrees to the rewrite. "Rephrase and save it" counts as agreement up front.
- Update the existing draft when the user is rephrasing a draft; create a new draft (as a reply in the thread) otherwise.
- **Never send.** Sending is always the user's action.
- Keep the draft's recipients, CC, BCC and attachments unchanged unless the user asks.

## Machine-readable form (API surfaces)

Surfaces that call the API directly ask for this JSON. The extension uses the `*_source` fields to show which chips were chosen automatically.

```json
{
  "tone": "professional",
  "tone_source": "user | remembered | profile | inferred",
  "level": 2,
  "purpose": "nudge",
  "secondary_purpose": null,
  "purpose_source": "user | inferred",
  "subject": null,
  "body": "…",
  "flags": ["…"],
  "changes": "…",
  "thread_brief": "… (returned so the advanced panel can show and edit it)"
}
```
