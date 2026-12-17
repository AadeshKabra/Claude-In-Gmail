document.getElementById('version').textContent = `v${chrome.runtime.getManifest().version}`;

chrome.runtime.sendMessage({ type: 'health' }).then((h) => {
  const row = document.getElementById('status');
  const text = document.getElementById('text');
  if (h?.ok) {
    row.className = 'row ok';
    text.textContent = `Server running (${h.provider}).`;
  } else {
    row.className = 'row down';
    text.textContent = 'Server not running.';
    document.getElementById('help').hidden = false;
  }
});
