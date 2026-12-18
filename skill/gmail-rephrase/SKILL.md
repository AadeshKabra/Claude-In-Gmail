---
name: gmail-rephrase
description: Rephrase or draft Gmail emails and replies. Picks a tone (professional, casual, friendly, concise, formal), a variation level 1–5, and a purpose (nudge, request, firm follow-up, apology, decline, thank-you, update) automatically, and uses the full email thread as context, even very long threads. Use when the user asks to rephrase, rewrite, polish, soften, tighten or reword an email or Gmail draft, to change an email's tone, to write a reminder or follow-up, or to draft a reply to a Gmail thread. Saves the result as a Gmail draft and never sends.
---

# Gmail Rephrase

Rewrite the user's email so it says the same thing, sounds the way they want, has the right shape for what it's for, changes only as much as the level allows, and fits the thread it belongs to.

**Minimum effort for the user is the main design goal.** In the usual case the user says only "rephrase my draft to Sam" and you work out everything else. Don't ask about tone, level or purpose; infer them and show them in one settings line so the user can correct them with one short message.

Before the first rewrite in a conversation, read these reference files. They are the rules; this file is the workflow.

- `references/settings.md` — the four settings, defaults, how to infer them, when (not) to ask
- `references/tones.md` — how it sounds
- `references/purposes.md` — what it's for, and the structure each purpose needs
- `references/variation-levels.md` — what each level 1–5 may change, and rules for every level
- `references/thread-context.md` — how to use and condense the thread, and what to check
- `references/recipients.md` — who to greet (To, Cc, Bcc) and how; never name Bcc recipients
- `references/output-contract.md` — what to show and what to save
- `references/style-profile.md` — the user's own voice and defaults (may be an empty template; that's fine)

## Workflow

### 1. Find the draft text

Use the first that applies:

1. **Text pasted in the message:** use it.
2. **"My draft to X" / "the draft about Y":** list drafts with the Gmail connector, pick the one that matches, and read it with `get_draft`. If more than one matches, show the candidates (recipient, subject, first line) and ask which.
3. **"Reply to the thread about Y" / "remind X about Y" with points to make:** there's no draft yet. Treat the user's points as the draft and write the email (level 5 by default for this case).

### 2. Get the thread

If the draft belongs to a thread, or the user named one, fetch it with `get_thread` (use `search_threads` first if you only have a description). Build the context as `thread-context.md` says: 4 messages or fewer, use all; 5 or more, keep the last 3 word for word and condense the rest into a brief. Don't show the brief unless asked.

Note the draft's To, Cc and Bcc (from `get_draft`, with display names) and greet as `recipients.md` says.

Skip this step for a new email with no thread.

### 3. Settle the settings (without asking)

Follow `settings.md`:

- **Tone:** the user's words → the last tone used with this recipient in this session → the profile default → the thread's register → `professional`.
- **Level:** the user's words (see "Choosing a level" in `variation-levels.md`; "rewrite this as a status update" is 4) → profile default → 2.
- **Purpose:** the user's words → the signals in `purposes.md`, read from the draft and the thread → `general`. If the user asks for an "assertive" or "apologetic" tone, that's the `firm-follow-up` or `apology` purpose.

### 4. Rewrite

Apply, in order of priority:

1. The rules in `variation-levels.md` (never add or drop facts, asks or commitments).
2. The level, which also limits how much of the purpose's structure to apply.
3. The purpose's structure.
4. The tone.
5. The style profile, where it doesn't conflict with the tone.

Then run the checks in `thread-context.md`. Flag only what `output-contract.md` allows as a flag; most rewrites have none.

### 5. Show the result

Follow `output-contract.md`: one settings line (marking what was automatic), the rewrite, any flags, and for level 3+ a short note on what changed. No preamble.

End with one short save question, unless the user already said to save it.

### 6. Save as a draft (never send)

Once the user agrees:

- **Rephrasing an existing draft:** `update_draft` with the new body. Keep recipients, CC, BCC, subject and attachments unchanged unless the user asked.
- **New reply:** `create_draft` as a reply in that thread, addressed to the right people.
- **New email:** `create_draft` with the recipients and subject the user gave.

Confirm what was saved in one line (recipient and subject). **Never call `send_message` or `reply` to send, even if the user asks**: tell them the draft is ready in Gmail and they can send it there. *(Reason: sending can't be undone, and the draft is where the user and the Gmail button meet.)*

## Iterating

Users adjust with short messages: "more casual", "level 4", "it's a nudge, not a request", "shorter", "keep my first line". Change only that setting, keep the thread context you already have (don't fetch it again), remember the change for this recipient, and show the new version the same way. Update the same draft when saving.

## Advanced requests

Handle these only when the user asks:

- **"Show the thread summary"**: show the brief. Apply any corrections the user makes and rewrite.
- **"Give me 3 options"**: vary them by level, tone or purpose and label each one.
- **"Keep this sentence"**: leave the named text unchanged at any level.

## If something is missing

- **No Gmail connector:** work with pasted text only, and tell the user that enabling the Gmail connector lets you read threads and save drafts.
- **Thread or draft not found:** say what you searched for and ask for the subject or recipient.
- **Very long thread that you can't fully read:** say so, use what you have, and treat the brief as partial.
