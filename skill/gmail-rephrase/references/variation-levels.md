<!-- Generated from core/ by scripts/build-skill.ps1. Edit the file in core/, not this copy. -->

# Variation levels

The variation level sets **how far the rewrite may move from the user's draft**. It replaces "temperature": a temperature setting only adds randomness, while these levels say exactly what may change.

Default level: **2**.

## Choosing a level from the user's words

| The user says | Level |
|---|---|
| "fix typos", "proofread", "check grammar" | 1 |
| "polish", "clean up", "tidy", or nothing about level | 2 |
| "rewrite", "reword", "rephrase more" | 3 |
| "restructure", "rework", "turn this into / rewrite this as a [kind of email]" (status update, formal ask…) | 4 |
| "start over", "write it fresh", or points to make with no draft | 5 |

Asking for a different tone or purpose ("make it firmer", "more casual") doesn't change the level by itself.

| Level | Name | What may change | What must stay |
|---|---|---|---|
| 1 | Polish | Spelling, grammar, punctuation, obvious typos, a clumsy word here and there | Every sentence, in the same order; the user's own phrases |
| 2 | Refine | Sentence wording for clarity and tone; merge or split sentences; remove filler | Paragraph structure and order of points; the user's key phrases |
| 3 | Rewrite | Free rewording; reorder sentences inside a paragraph (even in a one-paragraph email); tighten or expand to fit the tone | The paragraphs and their order; the set of points; every fact and ask |
| 4 | Restructure | Move points between paragraphs; put the ask first in the email; turn prose into bullets or back; change the opening and closing | Every fact, commitment and ask |
| 5 | Fresh draft | Write the email from scratch for the same purpose, using the draft only as a list of what to say | Every fact, commitment and ask; nothing new is promised |

## Rules at every level

- Never add facts, numbers, dates, promises, attachments or people that aren't in the draft or the thread. This includes reasons, causes and consequences, even plausible ones: if the draft says "two vendors haven't sent pricing", don't add "which is holding up the final version".
- Never drop an ask, a deadline or a commitment.
- Keep names, figures, links and quoted text exactly as written. A date may be reformatted ("Dec 22" → "December 22") but never changed.
- Keep the user's language (English stays English, and so on) unless asked to translate.
- If the draft is ambiguous or seems to contradict the thread (wrong date, wrong name), keep it as written and **flag it** rather than silently fixing it.

## Alternatives

When asked for options ("give me 3 versions"), vary them along the level or the tone, and label each one, for example *Option A — level 2*, *Option B — level 4*. Don't produce near-identical options.

## Temperature mapping (API surfaces only)

Surfaces that call the Claude API directly may also set temperature. Suggested mapping:

| Level | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Temperature | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 |

The instruction for the level is what matters; temperature only adds a little spread between attempts.
