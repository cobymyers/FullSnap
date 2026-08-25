// background.js — service worker.
// Toolbar icon is the only trigger. Owns tabs.captureVisibleTab, on-demand injection,
// and the badge (badge pixels live in browser chrome, so they never land in the shot).
//
// Site access is activeTab only: nothing is injected and no page is read or touched
// until the user clicks the icon on that specific tab, and the grant expires when
// that tab navigates away.

const CAPTURE_MIN_INTERVAL = 320; // Chrome throttles captureVisibleTab to ~2/sec
const TONES = { busy: '#1a73e8', ok: '#188038', error: '#c5221f' };
let lastCaptureAt = 0;

// Pages Chrome refuses to script. Checked up front so the badge can say so right
// away instead of after a failed injection.
const BLOCKED_SCHEME = /^(chrome|edge|brave|opera|vivaldi|about|devtools|view-source|filesystem|chrome-untrusted|chrome-extension|moz-extension|chrome-search|chrome-native):/i;
const BLOCKED_HOST = /^https?:\/\/(chromewebstore\.google\.com|chrome\.google\.com\/webstore)/i;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function captureViewport(windowId) {
  for (let attempt = 0; attempt < 5; attempt++) {
    const wait = CAPTURE_MIN_INTERVAL - (Date.now() - lastCaptureAt);
    if (wait > 0) await sleep(wait);
    try {
      const dataUrl = await chrome.tabs.captureVisibleTab(windowId, { format: 'png' });
      lastCaptureAt = Date.now();
      if (!dataUrl) throw new Error('captureVisibleTab returned empty');
      return dataUrl;
    } catch (err) {
      lastCaptureAt = Date.now();
      const msg = String(err && err.message ? err.message : err);
      if (attempt < 4 && /quota|exceeded|throttl/i.test(msg)) {
        await sleep(400 * (attempt + 1));
        continue;
      }
      throw err;
    }
  }
  throw new Error('capture failed after retries');
}

async function setBadge(tabId, text, tone) {
  const opts = tabId ? { tabId } : {};
  try {
    await chrome.action.setBadgeText({ ...opts, text: text || '' });
    if (text) {
      await chrome.action.setBadgeBackgroundColor({ ...opts, color: TONES[tone] || TONES.busy });
    }
  } catch {
    // Tab closed mid-run.
  }
}

// captureVisibleTab always grabs whatever is on screen, so a run whose tab has been
// backgrounded would stitch another tab's pixels into the image. Fail loudly instead.
async function assertVisible(tab) {
  const [active] = await chrome.tabs.query({ active: true, windowId: tab.windowId });
  if (!active || active.id !== tab.id) {
    throw new Error('tab was hidden mid-capture — keep it in the foreground');
  }
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  // Only this extension's own content scripts may drive a capture. Returning
  // synchronously closes the channel on anything else.
  if (sender.id !== chrome.runtime.id || !sender.tab || !msg) return;

  (async () => {
    const tabId = sender.tab.id;
    try {
      if (msg.type === 'CAPTURE_VIEWPORT') {
        await assertVisible(sender.tab);
        sendResponse({ ok: true, dataUrl: await captureViewport(sender.tab.windowId) });
      } else if (msg.type === 'PROGRESS') {
        await setBadge(tabId, msg.text, msg.tone);
        sendResponse({ ok: true });
      } else {
        sendResponse({ ok: false, error: 'unknown message type' });
      }
    } catch (err) {
      await setBadge(tabId, '', null);
      sendResponse({ ok: false, error: String(err && err.message ? err.message : err) });
    }
  })();
  return true; // async response
});

// Ask the tab to capture. If no content script is there yet — which is the normal
// case now that nothing is injected until the icon is clicked — inject it and retry.
async function trigger(tabId) {
  try {
    await chrome.tabs.sendMessage(tabId, { type: 'START_CAPTURE' });
    return;
  } catch {
    // Not injected yet, or a stale instance left behind by an extension reload.
  }
  await chrome.scripting.executeScript({ target: { tabId }, files: ['content.js'] });
  await chrome.tabs.sendMessage(tabId, { type: 'START_CAPTURE' });
}

chrome.action.onClicked.addListener(async (tab) => {
  if (!tab || !tab.id) return;

  // activeTab makes tab.url readable here once the user has clicked.
  const url = tab.url || '';
  if (BLOCKED_SCHEME.test(url) || BLOCKED_HOST.test(url)) {
    await setBadge(tab.id, 'n/a', 'error');
    setTimeout(() => setBadge(tab.id, '', null), 2500);
    return;
  }

  try {
    await trigger(tab.id);
  } catch (err) {
    // Other pages Chrome protects: the built-in PDF viewer, other extensions'
    // pages, and (without the opt-in) local files.
    console.warn('[FullSnap] cannot run here:', err);
    await setBadge(tab.id, 'n/a', 'error');
    setTimeout(() => setBadge(tab.id, '', null), 2500);
  }
});
