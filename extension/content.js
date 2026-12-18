// Gmail Rephrase: adds a Rephrase bar to every Gmail compose / reply box.
//
//   click Rephrase  -> your own text (not the signature or quoted email) + the thread on the page
//                      go to the local server; the rewrite replaces your text in place.
//   chips           -> Tone / Level / Purpose. Changing one re-runs from your ORIGINAL text with
//                      that setting fixed; untouched settings stay automatic.
//   Undo            -> puts your original text back.
//
// Gmail's markup isn't a public API: the selectors below are the ones most likely to break.
(() => {
  'use strict';

  // ---- Gmail selectors -------------------------------------------------------------------
  const SEL = {
    body: 'div[contenteditable="true"][g_editable="true"]',           // compose / reply body
    composeRoot: 'div[role="dialog"], .M9, .ip',                       // compose form around the body
    preserve: '.gmail_quote, .gmail_signature, .gmail_signature_prefix, [data-smartmail="gmail_signature"], .gmail_extra',
    expanded: '.adn',                                                  // an opened message in a thread
    collapsed: '.kv',                                                  // a collapsed message header
    sender: '.gD, .zF',                                                // has attribute email="…"
    date: '.g3',                                                       // title="Tue, Dec 15, 2026, 3:02 PM"
    to: '.g2',                                                         // recipients of a message
    msgBody: '.a3s',                                                   // message body
    msgQuoted: '.gmail_quote, .yj6qo, .adm, blockquote',               // quoted / trimmed parts of a message
    snippet: '.iA, .y2',                                               // preview of a collapsed message
  };

  const TONES = ['professional', 'casual', 'friendly', 'concise', 'formal'];
  const PURPOSES = ['general', 'nudge', 'request', 'firm-follow-up', 'apology', 'decline', 'thank-you', 'update'];
  const LEVELS = { 1: '1 · polish', 2: '2 · refine', 3: '3 · rewrite', 4: '4 · restructure', 5: '5 · fresh draft' };
  const MAX_MSG_CHARS = 6000;

  const attached = new WeakSet();

  // ---- small helpers ---------------------------------------------------------------------
  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function escapeHtml(s) {
    return s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  }

  /** Text of DOM nodes with line breaks for <br> and block elements (works on detached nodes). */
  function nodesToText(nodes) {
    let out = '';
    const walk = (n) => {
      if (n.nodeType === Node.TEXT_NODE) { out += n.nodeValue; return; }
      if (n.nodeType !== Node.ELEMENT_NODE) return;
      const tag = n.tagName;
      if (tag === 'BR') { out += '\n'; return; }
      if (tag === 'STYLE' || tag === 'SCRIPT') return;
      const block = /^(DIV|P|LI|UL|OL|BLOCKQUOTE|H[1-6]|TABLE|TR)$/.test(tag);
      if (block && out && !out.endsWith('\n')) out += '\n';
      if (tag === 'LI') out += '- ';
      n.childNodes.forEach(walk);
      if (block && !out.endsWith('\n')) out += '\n';
    };
    nodes.forEach(walk);
    return out.replace(/ /g, ' ').replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  }

  /** Plain text -> nodes in Gmail's own format: one <div> per line, <div><br></div> for blank lines. */
  function textToNodes(text) {
    const tpl = document.createElement('template');
    tpl.innerHTML = text.split('\n')
      .map((line) => (line.trim() ? `<div>${escapeHtml(line)}</div>` : '<div><br></div>'))
      .join('');
    return [...tpl.content.childNodes];
  }

  // ---- the draft -------------------------------------------------------------------------
  /** Split the body into the user's own text (before) and what to keep (signature, quote). */
  function splitBody(body) {
    const kids = [...body.childNodes];
    const isKept = (n) => n.nodeType === Node.ELEMENT_NODE && (n.matches(SEL.preserve) || n.querySelector(SEL.preserve));
    let cut = kids.findIndex(isKept);
    if (cut === -1) cut = kids.length;
    // blank lines just before the signature belong to the signature block
    while (cut > 0 && isBlank(kids[cut - 1]) && cut < kids.length) cut--;
    return { own: kids.slice(0, cut), anchor: kids[cut] || null };
  }

  function isBlank(n) {
    if (n.nodeType === Node.TEXT_NODE) return !n.nodeValue.trim();
    if (n.nodeType !== Node.ELEMENT_NODE) return true;
    return n.tagName === 'BR' || (!n.textContent.trim() && !n.querySelector('img'));
  }

  function readDraft(body) {
    return nodesToText(splitBody(body).own);
  }

  /** Replace the user's own text with new nodes; returns clones of what was there. */
  function replaceOwn(body, newNodes) {
    const { own, anchor } = splitBody(body);
    const before = own.map((n) => n.cloneNode(true));
    own.forEach((n) => n.remove());
    newNodes.forEach((n) => body.insertBefore(n, anchor));
    // Keep one blank line before the signature / quote, without adding another on every re-run.
    if (anchor && newNodes.length && !isBlank(anchor)) body.insertBefore(textToNodes('')[0], anchor);
    // Tell Gmail the draft changed, so it autosaves.
    body.dispatchEvent(new InputEvent('input', { bubbles: true, inputType: 'insertReplacementText' }));
    return before;
  }

  // ---- the thread ------------------------------------------------------------------------
  function myEmail() {
    const m = document.title.match(/[\w.+-]+@[\w-]+(\.[\w-]+)+/);
    return m ? m[0].toLowerCase() : '';
  }

  /** The user's name, from Gmail's account button: aria-label "Google Account: Ann Lee (ann@…)". */
  function myName() {
    const a = document.querySelector('[aria-label^="Google Account:"]');
    const m = (a?.getAttribute('aria-label') || '').match(/^Google Account:\s*([^(\n]+?)\s*(\(|$)/);
    const name = m ? m[1].trim() : '';
    return name.includes('@') ? '' : name;
  }

  function hasGmailSignature(body) {
    return !!body.querySelector('.gmail_signature, [data-smartmail="gmail_signature"]');
  }

  function personOf(node) {
    if (!node) return '';
    const email = (node.getAttribute('email') || '').toLowerCase();
    if (email && email === myEmail()) return 'me';
    const name = (node.getAttribute('name') || node.textContent || '').trim();
    return email && name && name.toLowerCase() !== email ? `${name} <${email}>` : (name || email);
  }

  /** Messages of the open thread, oldest first. Empty for a new email or a pop-out compose. */
  function readThread(body) {
    if (body.closest('div[role="dialog"]')) return { thread: [], partial: false };
    const main = body.closest('[role="main"]');
    if (!main) return { thread: [], partial: false };

    const thread = [];
    let partial = false;
    main.querySelectorAll(`${SEL.expanded}, ${SEL.collapsed}`).forEach((m) => {
      if (m.contains(body)) return;
      const isExpanded = m.matches(SEL.expanded);
      if (!isExpanded && m.closest(SEL.expanded)) return; // header inside an opened message
      const dateEl = m.querySelector(SEL.date);
      const msg = {
        from: personOf(m.querySelector(SEL.sender)),
        to: [...m.querySelectorAll(SEL.to)].map(personOf).filter(Boolean).join(', '),
        date: dateEl ? (dateEl.getAttribute('title') || dateEl.textContent).trim() : '',
        body: '',
      };
      if (isExpanded) {
        const b = m.querySelector(SEL.msgBody);
        if (b) {
          const clone = b.cloneNode(true);
          clone.querySelectorAll(SEL.msgQuoted).forEach((q) => q.remove());
          msg.body = nodesToText([...clone.childNodes]);
        }
      } else {
        partial = true;
        const s = m.querySelector(SEL.snippet);
        msg.body = `[collapsed in Gmail; only a preview is visible] ${s ? s.textContent.trim() : ''}`;
      }
      if (msg.body.length > MAX_MSG_CHARS) msg.body = msg.body.slice(0, MAX_MSG_CHARS) + ' […]';
      if (msg.from || msg.body) thread.push(msg);
    });
    return { thread, partial };
  }

  // ---- recipients of the draft (core/recipients.md) --------------------------------------
  // Gmail's markup for recipient chips has changed over the years, so several forms are read:
  //   <div data-hovercard-id="a@b.com" data-name="Ann Lee">   (current chips)
  //   <span email="a@b.com" name="Ann Lee">Ann Lee</span>     (older chips, collapsed summary)
  //   <input name="to" value="Ann Lee <a@b.com>, …">          (older hidden fields)
  // The field (To/Cc/Bcc) comes from the nearest ancestor labelled "To"/"Cc"/"Bcc"
  // (aria-label) or holding exactly one to/cc/bcc input. Unknown field → To.
  const FIELDS = ['to', 'cc', 'bcc'];
  const EMAIL_RE = /[^\s<>,;"]+@[^\s<>,;"]+\.[^\s<>,;"]+/;

  function fieldOf(node, root) {
    for (let a = node.parentElement; a && a !== root.parentElement; a = a.parentElement) {
      const label = (a.getAttribute('aria-label') || '').trim().toLowerCase();
      const m = label.match(/^(to|cc|bcc)\b/);
      if (m) return m[1];
      const inputs = new Set([...a.querySelectorAll('input[name], textarea[name]')]
        .map((i) => i.name.toLowerCase()).filter((n) => FIELDS.includes(n)));
      if (inputs.size === 1) return [...inputs][0];
      if (inputs.size > 1) return 'to';
    }
    return 'to';
  }

  function readRecipients(body) {
    const root = body.closest(SEL.composeRoot);
    if (!root) return null;
    const me = myEmail();
    const out = { to: new Map(), cc: new Map(), bcc: new Map() };
    const add = (field, email, name) => {
      email = (email || '').trim().toLowerCase();
      if (!EMAIL_RE.test(email)) return;
      name = (name || '').trim().replace(/^["']|["']$/g, '');
      if (name.toLowerCase() === email || name.includes('@')) name = '';
      if (email === me) name = `me, the user${myName() ? ` (${myName()})` : ''}`;
      const prev = out[field].get(email);
      if (!prev || (!prev.name && name)) out[field].set(email, { email, name });
    };

    root.querySelectorAll('[data-hovercard-id*="@"], [email]').forEach((n) => {
      if (body.contains(n)) return;
      const msg = n.closest(SEL.expanded);
      if (msg && root.contains(msg)) return;         // a quoted message's header, not a recipient
      const email = n.getAttribute('data-hovercard-id') || n.getAttribute('email');
      const name = n.getAttribute('data-name') || n.getAttribute('name') || n.textContent;
      add(fieldOf(n, root), email, name);
    });
    root.querySelectorAll('input[name], textarea[name]').forEach((i) => {
      const field = i.name.toLowerCase();
      if (!FIELDS.includes(field) || !i.value) return;
      i.value.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).forEach((part) => {
        const email = (part.match(EMAIL_RE) || [''])[0];
        add(field, email, part.replace(/<[^>]*>/, '').replace(email, ''));
      });
    });

    // A person shown in To and Cc (summary + chips) counts once, in the first field.
    const seen = new Set();
    const result = {};
    FIELDS.forEach((f) => {
      result[f] = [...out[f].values()].filter((r) => !seen.has(r.email) && seen.add(r.email))
        .map((r) => (r.name ? `${r.name} <${r.email}>` : r.email));
    });
    return FIELDS.some((f) => result[f].length) ? result : null;  // null: not found → use the thread
  }

  /** Addresses only, for the remembered tone. */
  function recipientsOf(body) {
    const r = readRecipients(body);
    if (!r) return [];
    return [...r.to, ...r.cc].map((s) => (s.match(EMAIL_RE) || [''])[0])
      .filter((e) => e && e !== myEmail());
  }

  /** For the status line, like the greeting: "Armin Gupta", "Dana and Sam",
   *  "Dana, Sam and Priya", "Dana and 4 others". */
  function whoLabel(r) {
    const names = (r?.to || []).map((s) => s.replace(/\s*<[^>]*>$/, ''))
      .map((n) => (n.startsWith('me, the user') ? 'yourself' : n));
    if (!names.length) return '';
    if (names.length === 1) return names[0];
    const first = names.map((n) => (n.includes('@') ? n : n.split(/\s+/)[0]));
    if (names.length <= 3) return `${first.slice(0, -1).join(', ')} and ${first.at(-1)}`;
    return `${first[0]} and ${names.length - 1} others`;
  }

  // ---- remembered tone per recipient (core/settings.md, "Remembering choices") -----------
  async function rememberedTone(recipients) {
    if (!recipients.length || !chrome?.storage?.local) return null;
    const { toneByRecipient = {} } = await chrome.storage.local.get('toneByRecipient');
    for (const r of recipients) if (toneByRecipient[r]) return toneByRecipient[r];
    return null;
  }

  async function rememberTone(recipients, tone) {
    if (!recipients.length || !chrome?.storage?.local) return;
    const { toneByRecipient = {} } = await chrome.storage.local.get('toneByRecipient');
    for (const r of recipients) {
      if (tone) toneByRecipient[r] = tone; else delete toneByRecipient[r];
    }
    await chrome.storage.local.set({ toneByRecipient });
  }

  // ---- chip menus ------------------------------------------------------------------------
  // Not <select>: Gmail's compose box intercepts mouse presses, so a native dropdown never
  // opens there. These are plain buttons; the menu is attached to <body> with fixed position,
  // so Gmail's handlers can't swallow its clicks and the compose box can't clip it.
  const openMenus = new Map(); // menu element -> function that re-positions it

  function closeMenus() {
    openMenus.forEach((_, m) => { m.hidden = true; });
    openMenus.clear();
  }
  document.addEventListener('pointerdown', (e) => {
    if (!e.target.closest?.('.cr-chip, .cr-menu')) closeMenus();
  }, true);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeMenus(); }, true);
  // Gmail scrolls the compose box when it moves focus around; follow the chip instead of closing.
  const followChips = () => openMenus.forEach((place) => place());
  window.addEventListener('resize', followChips);
  document.addEventListener('scroll', followChips, true);

  /** A chip that opens a menu. options: [[value, label]], '' = automatic. */
  function chipMenu(name, title, options) {
    const btn = el('button', 'cr-chip');
    btn.type = 'button';
    btn.title = title;
    btn.setAttribute('aria-haspopup', 'listbox');
    const menu = el('div', 'cr-menu');
    menu.setAttribute('role', 'listbox');
    menu.hidden = true;
    document.body.appendChild(menu);

    const chip = {
      el: btn,
      value: '',
      autoLabel: `${name}: auto`,
      onChange: null,
      set disabled(v) { btn.disabled = v; if (v) { menu.hidden = true; openMenus.delete(menu); } },
      set(value) { chip.value = value; render(); },
      setAuto(used) { chip.autoLabel = used ? `${name}: ${used} (auto)` : `${name}: auto`; render(); },
      remove() { menu.remove(); },
    };

    options.forEach(([value, label]) => {
      const opt = el('button', 'cr-opt', label);
      opt.type = 'button';
      opt.dataset.value = value;
      opt.setAttribute('role', 'option');
      opt.addEventListener('click', (e) => {
        e.stopPropagation();
        closeMenus();
        if (value === chip.value) return;
        chip.set(value);
        chip.onChange?.(value);
      });
      menu.appendChild(opt);
    });

    function render() {
      const label = options.find(([v]) => v === chip.value)?.[1];
      btn.textContent = `${chip.value ? `${name}: ${label}` : chip.autoLabel} ▾`;
      menu.querySelectorAll('.cr-opt').forEach((o) => {
        const on = o.dataset.value === chip.value;
        o.classList.toggle('cr-selected', on);
        o.setAttribute('aria-selected', String(on));
      });
    }

    function place() {
      const r = btn.getBoundingClientRect();
      menu.style.left = `${Math.round(r.left)}px`;
      menu.style.top = `${Math.round(r.bottom + 4)}px`;
      const m = menu.getBoundingClientRect(); // keep it on screen
      if (m.bottom > window.innerHeight - 8) menu.style.top = `${Math.round(r.top - m.height - 4)}px`;
      if (m.right > window.innerWidth - 8) menu.style.left = `${Math.round(window.innerWidth - m.width - 8)}px`;
    }

    function toggle() {
      if (btn.disabled) return;
      const wasOpen = !menu.hidden;
      closeMenus();
      if (wasOpen) return;
      menu.hidden = false;
      place();
      openMenus.set(menu, place);
    }

    // Open on press, not on click: Gmail handles the release of a press inside the compose box
    // (moving focus back to the editor), so waiting for the click is unreliable there.
    btn.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      e.preventDefault();      // keep focus where it is
      e.stopPropagation();
      toggle();
    });
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      if (e.detail === 0) toggle(); // keyboard (Enter / Space); mouse already handled on press
    });
    menu.addEventListener('pointerdown', (e) => { e.preventDefault(); e.stopPropagation(); });

    render();
    return chip;
  }

  // ---- the bar ---------------------------------------------------------------------------

  function attach(body) {
    if (attached.has(body)) return;
    attached.add(body);

    const wrapper = body.parentElement;            // Gmail wraps the editable in a div
    if (!wrapper?.parentElement) return;

    const bar = el('div', 'cr-bar');
    const btn = el('button', 'cr-btn', '✨ Rephrase');
    btn.type = 'button';
    const version = chrome?.runtime?.getManifest?.().version;
    btn.title = 'Rephrase your draft with Claude. Tone, level and purpose are chosen automatically.' +
      (version ? ` (Gmail Rephrase v${version})` : '');

    const chips = el('span', 'cr-chips');
    const tone = chipMenu('Tone', 'Tone: how it sounds', [['', 'auto'], ...TONES.map((t) => [t, t])]);
    const level = chipMenu('Level', 'Level: how much may change', [['', 'auto'], ...Object.entries(LEVELS)]);
    const purpose = chipMenu('Purpose', 'Purpose: what the email is for', [['', 'auto'], ...PURPOSES.map((p) => [p, p])]);
    const undo = el('button', 'cr-undo', 'Undo');
    undo.type = 'button';
    undo.title = 'Put your original text back';
    undo.hidden = true;     // only once there is something to undo
    chips.append(tone.el, level.el, purpose.el, undo);

    const status = el('span', 'cr-status');
    const flags = el('ul', 'cr-flags');
    flags.hidden = true;

    bar.append(btn, chips, status, flags);
    wrapper.parentElement.insertBefore(bar, wrapper);
    // Keep Gmail's compose handlers from reacting to presses and keys inside the bar.
    ['mousedown', 'pointerdown', 'keydown', 'keyup', 'keypress'].forEach((type) =>
      bar.addEventListener(type, (e) => e.stopPropagation()));

    // Remove this bar's menus when Gmail closes the compose box.
    const gone = new MutationObserver(() => {
      if (!body.isConnected) { [tone, level, purpose].forEach((c) => c.remove()); gone.disconnect(); }
    });
    gone.observe(document.body, { childList: true, subtree: true });

    const state = {
      original: null,      // clones of the user's own nodes before the first rewrite
      originalText: '',
      lastWritten: '',     // text we last wrote, to notice the user's own edits
      pinned: {},          // settings the user picked on a chip: {tone, level, purpose}
      busy: false,
    };

    async function run() {
      if (state.busy) return;
      const current = readDraft(body);
      // If the user edited after our rewrite (or nothing was rewritten yet), the current text
      // is the new original.
      if (!state.original || current !== state.lastWritten) {
        if (!current) return setStatus('Write a draft first, then click Rephrase.', 'error');
        state.original = splitBody(body).own.map((n) => n.cloneNode(true));
        state.originalText = current;
      }

      const recipients = recipientsOf(body);
      const people = readRecipients(body);
      const { thread, partial } = readThread(body);
      const payload = { draft: state.originalText, thread, ...state.pinned };
      if (people) payload.recipients = people;
      payload.sender = { name: myName(), has_signature: hasGmailSignature(body) };
      const notes = [];
      if (!state.pinned.tone) {
        const remembered = await rememberedTone(recipients);
        if (remembered) notes.push(`Last tone I picked for this recipient: ${remembered}.`);
      }
      if (partial) notes.push('Some older messages are collapsed in Gmail, so the thread is partial.');
      if (notes.length) payload.request = `Rephrase my draft. ${notes.join(' ')}`;

      setBusy(true);
      const who = whoLabel(people);
      const context = thread.length ? `with ${thread.length} message${thread.length > 1 ? 's' : ''} of context` : '';
      setStatus(['Rephrasing', who && `for ${who}`, context].filter(Boolean).join(' ') + '…');
      let reply;
      try {
        reply = await chrome.runtime.sendMessage({ type: 'rephrase', payload });
      } catch (e) {
        reply = { error: /context invalidated/i.test(String(e)) ? 'The extension was updated. Reload this Gmail tab.' : String(e) };
      }
      setBusy(false);

      if (!reply || reply.error) return setStatus(reply?.error || 'Something went wrong. Try again.', 'error');
      const r = reply.result;
      replaceOwn(body, textToNodes(r.body));
      state.lastWritten = readDraft(body);
      showResult(r);
    }

    function showResult(r) {
      undo.hidden = false;
      // Pinned chips show the value picked; automatic ones show what was chosen, marked "(auto)".
      tone.setAuto(r.tone);
      tone.set(state.pinned.tone || '');
      level.setAuto(String(r.level));
      level.set(state.pinned.level ? String(state.pinned.level) : '');
      purpose.setAuto(r.purpose);
      purpose.set(state.pinned.purpose || '');
      const items = (r.flags || []).map((f) => el('li', null, f));
      if (r.note_to_user) items.push(el('li', 'cr-note', r.note_to_user));
      flags.replaceChildren(...items);
      flags.hidden = !items.length;
      setStatus(r.changes ? `Done. ${r.changes}` : 'Done.', 'ok');
    }

    function setBusy(busy) {
      state.busy = busy;
      btn.disabled = busy;
      [tone, level, purpose, undo].forEach((c) => { c.disabled = busy; });
      btn.textContent = busy ? 'Rephrasing…' : '✨ Rephrase';
      bar.classList.toggle('cr-busy', busy);
    }

    function setStatus(text, kind) {
      status.textContent = text || '';
      status.className = `cr-status${kind ? ` cr-${kind}` : ''}`;
    }

    function onChip(key, chip, parse = (v) => v) {
      chip.onChange = (v) => {
        if (v) state.pinned[key] = parse(v); else delete state.pinned[key];
        if (key === 'tone') rememberTone(recipientsOf(body), v || null);
        // Only the Rephrase button runs a rewrite; a chip just sets what the next one uses.
        setStatus(`${key[0].toUpperCase()}${key.slice(1)} set to ${v || 'auto'}. Click Rephrase to apply.`);
      };
    }
    onChip('tone', tone);
    onChip('level', level, Number);
    onChip('purpose', purpose);

    btn.addEventListener('click', run);
    undo.addEventListener('click', () => {
      if (!state.original) return;
      replaceOwn(body, state.original.map((n) => n.cloneNode(true)));
      state.lastWritten = '';
      state.original = null;
      undo.hidden = true;
      flags.hidden = true;
      // Chips keep the settings you picked; automatic ones go back to plain "auto".
      [tone, level, purpose].forEach((c) => c.setAuto(''));
      setStatus('Original restored.', 'ok');
    });
  }

  // ---- find compose boxes as Gmail opens them --------------------------------------------
  function scan() {
    document.querySelectorAll(SEL.body).forEach(attach);
  }

  let pending = false;
  new MutationObserver(() => {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => { pending = false; scan(); });
  }).observe(document.body, { childList: true, subtree: true });
  scan();
})();
