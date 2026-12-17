// The only part of the extension that talks to the local server.
// Gmail's page (and so the content script) can't call localhost; the service worker can,
// thanks to host_permissions in manifest.json. The server sees Origin chrome-extension://<id>.

const SERVER = 'http://127.0.0.1:8787';
const NOT_RUNNING =
  "Can't reach the rephrase server. Start it with scripts\\install-autostart.ps1 " +
  '(or python server/app.py), then try again.';

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg?.type === 'rephrase') {
    rephrase(msg.payload).then(sendResponse);
    return true; // keep the channel open for the async reply
  }
  if (msg?.type === 'health') {
    health().then(sendResponse);
    return true;
  }
  return false;
});

async function health() {
  try {
    const r = await fetch(`${SERVER}/health`, { signal: AbortSignal.timeout(3000) });
    return { ok: r.ok, ...(await r.json()) };
  } catch {
    return { ok: false, error: NOT_RUNNING };
  }
}

async function rephrase(payload) {
  try {
    const r = await fetch(`${SERVER}/rephrase`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(200_000),
    });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) {
      return { error: data.error || `The server answered with an error (${r.status}).`, limitReached: !!data.limit_reached };
    }
    return { result: data };
  } catch (e) {
    if (e?.name === 'TimeoutError') return { error: 'The rephrase took too long. Try again.' };
    return { error: NOT_RUNNING, offline: true };
  }
}
