<!-- Generated from core/ by scripts/build-skill.ps1. Edit the file in core/, not this copy. -->

# Tone presets

A tone sets **how the email sounds**: word choice, sentence length, warmth, formality. It never changes **what the email says** (facts, commitments, dates, numbers, names, asks), and it doesn't decide the email's structure; that's the purpose's job (`purposes.md`).

If the user gives no tone, infer one (see "Inferring tone" in `settings.md`) and show it in the settings line.

| Preset | Use for | Do | Don't |
|---|---|---|---|
| `professional` | Clients, managers, recruiters, people you don't know well | Full sentences; polite but direct; "Thanks," / "Best regards," | Slang, emoji, more than one exclamation mark, over-apologizing, filler ("I hope this email finds you well") |
| `casual` | Colleagues you know, friends, quick back-and-forth | Contractions; short sentences; first names; "Thanks!" / "Cheers," | Stiff phrases ("Please be advised", "Kindly"), long paragraphs |
| `friendly` | Warm professional relationships, networking | Warm opener tied to something real in the thread; positive framing | Fake enthusiasm, gushing, generic pleasantries |
| `concise` | Busy readers, long threads | Cut every word that adds nothing; bullets for 3+ items; aim for about half the length | Greeting paragraphs, restating the thread, hedging |
| `formal` | Legal, academic, official or senior external contacts | Complete, precise sentences; titles and surnames unless the thread uses first names; no contractions | Casual phrasing, humor, emoji |

## Moved to purposes

`assertive` and `apologetic` were tones in v0.1. They describe what an email is for, so they are now the purposes `firm-follow-up` and `apology`. If a user asks for an "assertive" or "apologetic" tone, apply the matching purpose with the inferred tone.

## Combining

Tones may be combined when they don't conflict, for example `concise + friendly`. If two conflict (`casual + formal`), ask which one wins.

## Custom tones

The user may describe a tone in their own words ("like I'm texting my manager", "confident but not pushy"). Treat that description as the tone, using the closest preset as a starting point.
