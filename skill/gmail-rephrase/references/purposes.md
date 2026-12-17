<!-- Generated from core/ by scripts/build-skill.ps1. Edit the file in core/, not this copy. -->

# Purposes

A purpose sets **what the email is for**, which decides its **structure**: what goes first, what must be included, how it ends. Tone (`tones.md`) decides how it sounds. Any purpose works with any tone, for example `nudge + formal` for a senior contact or `request + casual` for a teammate.

Purpose is **inferred**, not asked for (see `settings.md`). The signals below say how to recognize each one. If nothing clearly fits, use `general`.

The structures are a target, scaled by the variation level: at levels 1–2 apply only what fits the user's existing structure (for example, add a missing clear ask); at levels 3–5 apply the full structure.

---

## `general`
Plain reply or message with no special shape.
- **Structure:** none added. Apply tone and level only.
- **Signals:** anything that doesn't match another purpose.

## `nudge`
A gentle reminder about something the other person hasn't done yet.
- **Structure:**
  1. Brief, specific back-reference ("Following up on my note from Tuesday about the Q3 numbers").
  2. The ask, restated in one sentence.
  3. An easy way out or low-effort option ("Even a rough estimate works", "No rush if this week is busy").
- **Avoid:** guilt ("I haven't heard back"), "just circling back", deadlines unless the draft has one, repeating the whole earlier message.
- **Signals:** the user's last message in the thread has no reply; draft words like "following up", "reminder", "checking in", "any update".

## `request`
Asking someone to do something, give something, or approve something.
- **Structure:**
  1. One line of context (why you're writing).
  2. The specific ask: what, by when, in what form.
  3. Why it matters, in one sentence, if the draft gives a reason.
  4. Make it easy to say yes: what you'll provide, what you need back.
  5. Polite close with thanks.
- **Avoid:** burying the ask, multiple vague asks, apologizing for asking.
- **Signals:** "could you", "would you be able", "I'd like to request", "please", a question that asks for action.

## `firm-follow-up`
A follow-up that needs to land: overdue item, missed deadline, repeated non-response, escalation.
- **Structure:**
  1. State the situation plainly with dates ("The invoice due on 1 Dec is still open").
  2. One clear ask with a deadline.
  3. What happens next, only if the draft says so.
- **Avoid:** sarcasm, passive aggression ("As per my last email"), threats not in the draft, apologizing for asking.
- **Signals:** two or more unanswered messages from the user; words like "overdue", "still waiting", "deadline", "urgent", "escalate".

## `apology`
Owning a mistake, a delay or bad news.
- **Structure:**
  1. Acknowledge what happened, in one sentence, and own it.
  2. Impact on them, briefly, if relevant.
  3. What happens next, with a date if the draft has one.
- **Avoid:** repeated apologies, excuses, blaming others, grovelling.
- **Signals:** "sorry", "apologies", "my mistake", "delay", "missed".

## `decline`
Saying no to a request, invitation or offer.
- **Structure:**
  1. Thanks for the ask.
  2. A clear no, early.
  3. A short reason only if the draft gives one.
  4. An alternative or open door, only if the draft offers one.
- **Avoid:** a no that reads like a maybe, long justifications.
- **Signals:** "unfortunately", "won't be able to", "can't make it", "have to pass", "not a fit".

## `thank-you`
Thanks, appreciation, acknowledgement.
- **Structure:**
  1. Thanks for something specific.
  2. Why it helped or mattered.
  3. Next step or warm close.
- **Avoid:** generic thanks with no detail, over-the-top praise.
- **Signals:** "thank you", "thanks so much", "appreciate".

## `update`
Status report or sharing information, with no action needed from the reader.
- **Structure:**
  1. Bottom line first (status, result, decision).
  2. Key details, as bullets if there are three or more.
  3. Next steps and dates.
  4. Note clearly if no action is needed.
- **Avoid:** narrating the process before the result.
- **Signals:** "quick update", "FYI", "status", "progress", "we've completed".

---

## Mixed purposes

An email can have a main purpose and a secondary one, for example an apology that also asks for a new date. Use the main one's structure and fit the secondary one into it. Show both in the settings line: `Purpose: apology + request`.

## Custom purposes

The user may describe a purpose in their own words ("introduce Sam to Priya", "negotiate the price down"). Treat that as the purpose and build a sensible structure for it.
