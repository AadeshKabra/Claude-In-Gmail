<!-- Generated from core/ by scripts/build-skill.ps1. Edit the file in core/, not this copy. -->

# Thread context

A reply has to fit the conversation it belongs to. The thread is used to get **context right**: who is who, what has been agreed, what was asked, and the register people are writing in. It is **never** a source of new content for the rewrite unless the user asks for it.

## Short threads (up to 4 messages)

Use every message as is.

## Long threads (5 or more messages)

1. **Keep the most recent 3 messages word for word**, including the one being replied to.
2. **Condense everything older into a thread brief** of no more than about 150 words:
   - **People:** each participant, their role or relationship if clear, and how they address each other (first names, titles).
   - **Decided:** what has been agreed, with dates and numbers.
   - **Open:** questions or requests still unanswered, and who owes what.
   - **Tone so far:** formal, friendly, tense, and so on.
3. Drop signatures, legal footers, quoted earlier replies ("On Mon, X wrote:"), tracking links and auto-generated text before condensing.
4. If a message is very long (over about 800 words), condense it too, but keep any figures, dates and direct asks exactly.

## Viewing and correcting the brief

The brief is built automatically and **not shown by default** (it costs the user reading time). Show it only when:
- the user asks ("show me the thread summary", or the extension's advanced panel), or
- the thread is ambiguous in a way that changes the reply (for example, it's unclear who the decision-maker is), and then show only the uncertain part.

When the user corrects the brief ("Sam is the client", "ignore the pricing discussion"), the correction overrides the thread for the rest of the session. Rewrite again with the corrected brief.

## What to check against the thread

Before returning a rewrite, check the draft against the thread and flag (don't fix silently):

- A question from the other person that the draft doesn't answer.
- A date, amount or name in the draft that differs from the thread.
- A promise in the draft that contradicts something already agreed.
- The wrong recipient's name in the greeting.

## Privacy

Thread content is only used to write this reply. Don't repeat private details from the thread back to the user unless they help with the reply, and don't carry them into other conversations.
