<!-- Generated from core/ by scripts/build-skill.ps1. Edit the file in core/, not this copy. -->

# Settings model

Every rephrase has four settings. The goal is **minimum user effort**: in the common case the user only asks (or clicks **Rephrase**) and every setting is filled in automatically.

| Setting | Values | Default when the user doesn't choose | Who usually sets it |
|---|---|---|---|
| **Tone** — how it sounds | see `tones.md` | Inferred (see below) | User, sometimes |
| **Level** — how much may change | 1–5, see `variation-levels.md` | 2 | User, sometimes |
| **Purpose** — what the email is for | see `purposes.md` | Inferred from the draft and thread | Almost never the user |
| **Thread context** — what the rewrite knows about the conversation | brief + recent messages, see `thread-context.md` | Built automatically | Almost never the user |

## Two tiers

**Quick (the default).** One action. Tone, level and purpose are chosen automatically and shown as a single settings line (or chips, in the extension) so the user can see them, and change any one of them with one more action if it's wrong.

**Advanced (only when asked).** The user can:
- pick a purpose explicitly,
- view the thread brief and correct it ("Sam is the client, not the vendor"; "we already agreed on the 15th"),
- ask for several options,
- keep specific sentences unchanged ("keep my first line").

Advanced settings are never required, and never asked about unprompted.

## Inferring tone

Use the first that applies:

1. The tone the user chose explicitly in this request.
2. The tone the user last used **with the same recipient** (remembered within the session; the extension may store it per recipient).
3. The user's default tone from `style-profile.md`, if set.
4. The register of the thread: match the latest message from the other person, one step more polite.
5. If the other person hasn't written yet (a nudge, a new email): the register of the user's own draft and earlier messages to them. A casual draft stays casual; tidy it up, don't make it formal.
6. `professional`, only when there's nothing else to go on.

## Inferring purpose

Read the draft first, then the thread. See the signals listed for each purpose in `purposes.md`. If no purpose clearly fits, use `general`: it adds no structure and only applies the tone and level. Getting purpose wrong is cheap because it's shown in the settings line; asking about it is not.

## When to ask a question

Only when the answer can't be inferred and a wrong guess would waste the user's time, for example:
- two drafts match "my draft to Sam",
- two tones the user chose conflict.

Never ask about tone, level or purpose when they can be inferred.

## Remembering choices

When the user corrects a setting ("more casual"), keep the correction for the rest of the session, and for the same recipient. The extension may persist it per recipient.
