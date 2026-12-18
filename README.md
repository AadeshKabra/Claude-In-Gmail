# Claude-Gmail Rephraser

Rephrase Gmail drafts with Claude, with control over **tone**, **purpose** and **how much the wording changes**, and with awareness of the **whole email thread**, even a very long one.

**Designed for minimum clicks:** in the usual case you just ask (or, later, click **Rephrase**). Tone, level and purpose are chosen automatically and shown in one line you can correct.

It works in two places, both driven by one shared spec:

| Surface | For whom | Status |
|---|---|---|
| **Claude Skill** (`skill/gmail-rephrase`) | People who write and answer email from the Claude app, using the Gmail connector | Built (v0.3) |
| **Local server** (`server/`) | Backend for the Chrome extension: runs the rephrase on your PC with `claude -p` | Built (v0.4) |
| **Chrome extension** (`extension/`) | People who write in Gmail itself and want a "Rephrase" button | Built (v0.5), working in Gmail |

## Architecture

```mermaid
flowchart TB
    subgraph CORE["core/ — single source of truth"]
        ST["settings.md<br/>defaults · inference<br/>quick vs advanced"]
        T["tones.md<br/>how it sounds"]
        P["purposes.md<br/>what it's for"]
        V["variation-levels.md<br/>levels 1–5"]
        C["thread-context.md<br/>long-thread condensing"]
        S["style-profile.md<br/>your personal voice"]
        O["output-contract.md<br/>what a rephrase returns"]
    end

    CORE -->|"copied in by<br/>scripts/build-skill.ps1"| SKILL
    CORE -->|"read on every request<br/>by server/prompt.py"| SRV

    subgraph SKILL["Claude Skill — Claude app"]
        SK["SKILL.md<br/>workflow + rules"]
        GC["Gmail connector<br/>get_thread · get_draft<br/>create_draft · update_draft"]
        SK --> GC
    end

    subgraph EXT["Chrome extension — Gmail UI"]
        BTN["Rephrase button + chips<br/>tone · level · purpose · undo"]
        RD["Reads draft + thread<br/>from the Gmail page"]
        BTN --- RD
    end

    subgraph SRV["Local server — your PC, starts at login"]
        APP["server/app.py<br/>127.0.0.1:8787 · POST /rephrase"]
        CLI["claude -p<br/>your subscription"]
        APP --> CLI
    end

    EXT -->|"draft + thread + chosen settings"| APP
    APP -->|"rewrite JSON"| EXT
    SRV -.->|"later: LLM_PROVIDER=anthropic_api,<br/>deploy to the cloud"| CLOUD(["Cloud host + Claude API"])

    GC --> D[("Gmail Drafts")]
    EXT -->|"writes the rewrite<br/>into the compose box"| D
    D -->|"you review and<br/>send yourself"| SEND(["Sent"])
```

### Settings

| Setting | Question it answers | Values | Default |
|---|---|---|---|
| **Tone** | How should it sound? | professional, casual, friendly, concise, formal | Inferred |
| **Level** | How much may change? | 1 (polish) … 5 (fresh draft) | 2 |
| **Purpose** | What is it for? | general, nudge, request, firm-follow-up, apology, decline, thank-you, update | Inferred |
| **Thread context** | What does it know about the conversation? | brief of older messages + last 3 word for word | Built automatically |

- **Quick (default):** one action. Everything is filled in automatically and shown as `Tone: professional (auto) · Level: 2 · Purpose: nudge (auto)`. Fixing a wrong guess takes one more action ("make it casual").
- **Advanced (only when asked):** pick a purpose explicitly, view and correct the thread summary, ask for several options, keep specific sentences unchanged.

### Principles

1. **One spec, two surfaces.** Tones, variation levels, thread handling and your style live in `core/`. Neither surface has its own copy of those rules: the Skill gets a copy at build time, and the local server reads the same files on every request (so the tests, which use the server's prompt code, test exactly what the extension gets).
2. **Minimum clicks.** Infer every setting that can be inferred; never ask about tone, level or purpose. Show the choices instead, so correcting them is one action.
3. **Tone and purpose are separate.** Tone is how it sounds; purpose is its structure. Any tone works with any purpose (`nudge + formal`, `request + casual`).
4. **Variation is an instruction, not only a temperature setting.** Each level says exactly what may change. The Claude app has no temperature control, so the levels have to work without it. The extension may also map levels to temperature.
5. **Long threads are condensed the same way everywhere.** The last few messages are kept word for word; older ones become a short brief, hidden unless you ask to see or correct it.
6. **Never send automatically.** Both surfaces only create or update a **Gmail draft**. You send it yourself.
7. **Drafts are where the surfaces meet.** A draft made in the Claude app can be refined later with the extension button, and the other way round.

## Repository layout

```
core/                     Shared spec (edit these)
  settings.md             Defaults, inference, quick vs advanced
  tones.md
  purposes.md
  variation-levels.md
  thread-context.md
  recipients.md           Who to greet (To/Cc/Bcc); Bcc never named
  style-profile.md        Fill in with your own voice
  output-contract.md
skill/gmail-rephrase/     The Claude Skill
  SKILL.md
  references/             Generated from core/ by the build script (don't edit)
extension/                Chrome extension (Manifest V3)
  manifest.json
  content.js              Runs in Gmail: Rephrase bar, reads draft + thread, writes the rewrite
  content.css
  background.js           The only part that calls the local server
  popup.html / popup.js   Click the extension icon: is the server running?
  dev/mock-gmail.html     Fake Gmail page for testing content.js
server/                   Local server for the Chrome extension
  app.py                  HTTP server: /health, /rephrase
  prompt.py               Builds the prompt from SKILL.md + core/ (shared with the tests)
  llm.py                  One call through the Claude Code CLI (`claude -p`)
  logs/                   server.log
scripts/
  build-skill.ps1         Syncs core/ into the Skill and zips it
  install-autostart.ps1   Starts the server at every Windows login
tests/
  cases.json              Sample threads and drafts, with expected results
  run_tests.py            Runs the cases and grades them
  results/                Reports (latest.md is the newest)
dist/                     Build output (gmail-rephrase.zip)
```

## Using the Skill

1. Fill in `core/style-profile.md` with your own details (optional, but it makes the output sound like you).
2. Build the Skill:
   ```powershell
   .\scripts\build-skill.ps1
   ```
3. In the Claude app, go to **Settings → Capabilities → Skills**, upload `dist/gmail-rephrase.zip`, and make sure the **Gmail connector** is enabled.
4. Ask Claude, for example:
   - "Rephrase my draft to Priya." *(everything inferred)*
   - "Nudge Sam about the Q3 numbers, formal."
   - "Reply to the vendor thread about the invoice. Casual, level 3. Say we'll pay by Friday."
   - "Make this more concise: *(paste text)*"

Claude shows you the rewrite, then saves it as a Gmail draft when you agree.

## Gmail extension

**Install (once):**
1. Make sure the local server is running (see below; `.\scripts\install-autostart.ps1` starts it at every login).
2. In Chrome, open `chrome://extensions` and turn on **Developer mode** (top right).
3. Click **Load unpacked** and choose the `extension` folder of this project.
4. Reload any open Gmail tabs.
5. Optional: copy the extension's ID from `chrome://extensions` and set it as `ALLOWED_EXTENSION_ID` for the server, so no other extension can use it.

**Use:** open a reply or a new email and click **✨ Rephrase** above the message body.
- Your text is replaced with the rewrite. Your signature and the quoted earlier email are left alone, and Gmail autosaves the draft as usual.
- The chips **Tone**, **Level**, **Purpose** show from the start. Picking one only sets it; nothing runs until you click **Rephrase**, which then uses your picks (and rewrites from your **original** text if you already rephrased). After a rewrite the chips show what was chosen, marked *(auto)*. A tone you pick is remembered for that recipient.
- **Undo** puts your original text back.
- Flags (problems to fix before sending) show in yellow under the bar.

**Recipients** (To, Cc, Bcc, with display names) are read from the compose box, so the greeting uses the right first names (`core/recipients.md`). The status line shows who it found, e.g. "Rephrasing for Dana Ruiz…". If it shows no name, Gmail's recipient markup didn't match and the rewrite falls back to the thread.

**Thread context** is read from the Gmail page: open messages in full, collapsed ones as a preview only (and the rewrite is told the thread is partial). Gmail hides some middle messages entirely in long threads; reading through the Gmail API is on the roadmap.

**After editing the extension's files**, click the reload icon on its card in `chrome://extensions`, then reload Gmail.

**Testing without Gmail:** serve the folder and open the fake page:
```powershell
python -m http.server 8790 --bind 127.0.0.1 --directory extension
```
then open `http://127.0.0.1:8790/dev/mock-gmail.html`. It stubs the extension APIs and records what would be sent to the server in `window.__payloads`.

**If it stops working in Gmail:** Gmail's page structure isn't a public API, and Google changes it from time to time. The selectors content.js depends on are all in one place, `SEL` at the top of `extension/content.js`.

## Local server

The Chrome extension can't run programs itself, so a small server on your PC does the rephrasing with `claude -p`, on your Claude subscription (no API key, no extra cost; it counts toward your plan's usage). It uses only the Python standard library and `pydantic`.

**Start it at every login (once):**
```powershell
.\scripts\install-autostart.ps1
```
This registers a Task Scheduler task, `GmailRephraseServer`, that runs the server with no window, and starts it now. To remove it: `.\scripts\install-autostart.ps1 -Uninstall`. To run it by hand instead: `python server/app.py`.

**API** (`http://127.0.0.1:8787`):

| | |
|---|---|
| `GET /health` | `{"ok": true, "provider": "claude_cli"}` |
| `POST /rephrase` | Body: `{"draft": "...", "thread": [{"from", "to", "date", "body"}], "recipients"?: {"to": [...], "cc": [...], "bcc": [...]}, "sender"?: {"name", "has_signature"}, "tone"?, "level"?, "purpose"?, "request"?}`. Recipients are `"Name <address>"` or just the address. Unset settings are inferred. Reply: the JSON in `core/output-contract.md`. |

**Security:** listens on `127.0.0.1` only, and refuses requests from web pages: only Chrome extensions (or local tools with no `Origin`) may call `/rephrase`. Set `ALLOWED_EXTENSION_ID` to allow only this project's extension.

**Speed:** about 4–6 seconds per rephrase in testing. Each call starts a `claude` process, which needs a fair amount of memory: running many at once (for example the test suite plus the server) can fail with "The paging file is too small".

**Settings** (environment variables): `REPHRASE_PORT` (8787), `ALLOWED_EXTENSION_ID`, `CLAUDE_CODE_MODEL`, `CLAUDE_CODE_EFFORT`, `CLAUDE_CODE_TIMEOUT`, `LLM_PROVIDER` (`claude_cli`; `anthropic_api` is planned, for deploying to the cloud).

## Testing

Tests run the Skill's rewriting rules on sample emails (no real Gmail), using the Claude Code CLI on your own subscription. No API key is needed.

```powershell
python tests/run_tests.py
```

For each case in `tests/cases.json`:

1. **Rephrase:** `claude -p` with the same prompt the local server uses (`server/prompt.py`: `SKILL.md` + `core/*.md`). The thread and draft are given in the message as if read from Gmail.
2. **Exact checks:** purpose, tone and level picked; text that must be kept or removed; never sends.
3. **Judge:** a second `claude -p` call grades what needs reading: no invented facts, asks kept, level respected, purpose structure, tone, flags.

The report goes to `tests/results/latest.md`. Options: `--only <case-id> ...`, `--no-judge` (half the calls), `--workers N`, and the `CLAUDE_CODE_MODEL` environment variable.

Requires Python 3.10+, `pydantic`, and the `claude` CLI signed in. A full run is 28 CLI calls.

This tests the rewriting rules, not the Gmail steps (finding drafts, saving). Those are tested by using the Skill in the Claude app.

## Changelog

- **v0.5** — Chrome extension (`extension/`, v0.2.1): Rephrase bar in every Gmail compose and reply, Tone/Level/Purpose chips (shown from the start; picking one rephrases right away), Undo, flags, thread read from the page, tone remembered per recipient, server status popup with version. Chips are custom menus, because Gmail's compose box stops native dropdowns from opening. Tested on a fake Gmail page that copies Gmail's focus handling, and in real Gmail.
- **v0.6** — Recipient names: the extension (v0.3.0) reads To/Cc/Bcc from the compose box and the server passes them on; new `core/recipients.md` (greet To by first name, "Hi Dana and Sam," / "Hi all,", Cc not greeted, Bcc never named, no names guessed from addresses). 4 new test cases, all passing.
- **v0.6.1** — Sign-off and self-addressed mail: the extension (v0.3.1) sends your name (from the Google Account button) and whether a Gmail signature follows. No signature → ends "Thanks,\nAadesh"; with one → closing word only. Mail to yourself greets you by name ("Hi Aadesh,"), and an email address is never used in place of a name. 3 new test cases.
- **v0.6.2** — Greeting for several To recipients: up to 3 are each named ("Hi Dana, Sam and Priya,"); 4 or more name the first person in To ("Hi Dana and all,"). Status line matches (extension v0.3.2).
- **v0.6.3** — Chips only set a value; only the Rephrase button runs a rewrite (extension v0.3.3).
- **v0.4** — Local server (`server/`) for the Chrome extension, running `claude -p`, with auto-start at login (`scripts/install-autostart.ps1`). The tests now use the server's prompt code. Spec fixes: no added reasons or consequences, even plausible ones; level 3 may reorder sentences within a paragraph, level 4 moves points between paragraphs; problems always go in flags.
- **v0.3** — Test runner (`tests/`) with 14 cases and an automatic judge, using the Claude Code CLI. Fixes from the first runs: tone inference falls back to the register of your own draft when the other person hasn't written yet; flags are limited to problems you should act on before sending; "rewrite this as a [kind of email]" means level 4; dates may be reformatted but never changed. 14 of 14 cases pass.
- **v0.2** — Split tone (how it sounds) from purpose (what it's for). New `purposes.md` (nudge, request, firm-follow-up, apology, decline, thank-you, update) and `settings.md` (minimum-click defaults and inference). `assertive` and `apologetic` moved from tones to purposes. Thread brief can be viewed and corrected on request.
- **v0.1** — Core spec and Claude Skill. README with architecture diagram.

## Roadmap

- [ ] Try the Skill on real threads and tune the tones and levels
- [x] Local server with auto-start at login
- [x] Chrome extension: Rephrase button, setting chips and Undo in the compose window
- [x] Try the extension in real Gmail (bar, rephrase, chips work)
- [x] Rewrite is kept in the saved draft (checked: reopened from Drafts after switching folders)
- [ ] Check thread reading on a long real thread
- [ ] Read the full thread through the Gmail API (the page hides collapsed older messages)
- [ ] `LLM_PROVIDER=anthropic_api` with prompt caching, and cloud deployment
- [ ] Free-text box: when a rewrite isn't right, type exactly what to change ("keep my first line, drop the apology")
