// content.js — headless orchestrator. No on-page UI; triggered by the toolbar icon.
// Scrolls once, capturing each viewport and compositing onto the output canvas.
//
// Injected on demand by background.js under activeTab, so this file only ever runs
// on a tab where the user has just clicked the icon.

(() => {
  'use strict';

  // A previous instance may still be listening — from an earlier click, or orphaned
  // by an extension reload. An orphan's context is dead, so tearing it down throws;
  // swallowing that is what lets a reloaded extension work without a page refresh.
  if (window.__fpcDispose) {
    try { window.__fpcDispose(); } catch { /* stale context */ }
  }

  // User-visible settings live in the options page (chrome.storage.sync); these are
  // the fallbacks when nothing has been saved.
  const DEFAULTS = {
    // ---- output size / quality ----
    format: 'image/webp',   // 'image/webp' | 'image/jpeg' | 'image/png'
    quality: 0.92,
    outputScale: 1,         // 1 = CSS pixels. 'native' = full retina (~4x the bytes)

    // ---- pacing ----
    settleDelay: 90,
    firstSettleDelay: 350,
    imageWaitMax: 600,
    freezeAnimations: true,

    // ---- stitching ----
    overlapGuard: 2,
    maxCanvasEdge: 30000,
    maxCanvasArea: 260e6,
    maxFrames: 400,

    hideSelectors: [],
    debug: false            // logs a per-run summary to the page console
  };

  const STYLE_ID = 'fpc-freeze-style';
  const WEBP_MAX_EDGE = 16383;
  const EXT = { 'image/webp': 'webp', 'image/jpeg': 'jpg', 'image/png': 'png' };

  let CFG = { ...DEFAULTS };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const raf = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  const log = (...a) => { if (CFG.debug) console.log('[FPC]', ...a); };
  let running = false;

  const onMessage = (msg, sender, sendResponse) => {
    if (!msg || msg.type !== 'START_CAPTURE') return;
    if (running) { sendResponse({ ok: true, busy: true }); return; }
    sendResponse({ ok: true, started: true });
    start();
  };
  chrome.runtime.onMessage.addListener(onMessage);
  window.__fpcDispose = () => chrome.runtime.onMessage.removeListener(onMessage);

  // ---------- settings ----------
  const num = (v, fallback, min, max) => {
    const n = Number(v);
    return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : fallback;
  };

  // Saved values come from form fields, so every one of them is re-validated here
  // rather than trusted to be the right type or in range.
  async function loadConfig() {
    let saved = null;
    try {
      const bag = await chrome.storage.sync.get('fpc');
      saved = bag && bag.fpc;
    } catch { /* storage unavailable — defaults are fine */ }
    if (!saved || typeof saved !== 'object') return;

    CFG = { ...DEFAULTS, ...saved };
    CFG.format = EXT[CFG.format] ? CFG.format : DEFAULTS.format;
    CFG.quality = num(CFG.quality, DEFAULTS.quality, 0.3, 1);
    CFG.outputScale = CFG.outputScale === 'native' ? 'native' : num(CFG.outputScale, 1, 0.25, 4);
    CFG.settleDelay = num(CFG.settleDelay, DEFAULTS.settleDelay, 0, 5000);
    CFG.firstSettleDelay = num(CFG.firstSettleDelay, DEFAULTS.firstSettleDelay, 0, 10000);
    CFG.imageWaitMax = num(CFG.imageWaitMax, DEFAULTS.imageWaitMax, 0, 10000);
    CFG.maxFrames = num(CFG.maxFrames, DEFAULTS.maxFrames, 1, 2000);
    CFG.hideSelectors = Array.isArray(CFG.hideSelectors) ? CFG.hideSelectors : [];
    CFG.freezeAnimations = CFG.freezeAnimations !== false;
    CFG.debug = CFG.debug === true;
  }

  // ---------- messaging ----------
  function send(message) {
    return new Promise((resolve, reject) => {
      chrome.runtime.sendMessage(message, (res) => {
        if (chrome.runtime.lastError) return reject(new Error(chrome.runtime.lastError.message));
        if (!res || !res.ok) return reject(new Error(res ? res.error : 'no response'));
        resolve(res);
      });
    });
  }
  const badge = (text, tone) => send({ type: 'PROGRESS', text, tone }).catch(() => {});

  // ---------- scroller ----------
  // Most pages scroll the document. Some app shells pin html/body at 100% and scroll
  // an inner div instead — in that case the document reports no scrollable height,
  // which is one way a run can end up capturing a single screen.
  function getScroller() {
    const se = document.scrollingElement || document.documentElement;
    if (se.scrollHeight > se.clientHeight + 4) return { mode: 'window', el: se };

    let best = null;
    let bestArea = 0;
    for (const el of (document.body || se).querySelectorAll('*')) {
      const s = getComputedStyle(el);
      if (!/(auto|scroll|overlay)/.test(s.overflowY)) continue;
      if (el.scrollHeight <= el.clientHeight + 4) continue;
      const r = el.getBoundingClientRect();
      const area = r.width * r.height;
      if (area > bestArea) { bestArea = area; best = el; }
    }
    if (best) return { mode: 'element', el: best };
    return { mode: 'window', el: se };
  }

  function makeScrollApi(S) {
    if (S.mode === 'window') {
      return {
        get: () => window.scrollY,
        // 'instant' overrides CSS scroll-behavior: smooth, which would otherwise
        // leave the page mid-animation when the frame is captured.
        set: (y) => window.scrollTo({ left: 0, top: y, behavior: 'instant' }),
        viewH: () => window.innerHeight,
        viewW: () => document.documentElement.clientWidth,
        contentH: () => {
          const d = document.documentElement;
          const b = document.body;
          return Math.max(d.scrollHeight, d.offsetHeight, b ? b.scrollHeight : 0, b ? b.offsetHeight : 0);
        },
        // Source rect inside the captured frame, in CSS px.
        crop: () => ({ x: 0, y: 0, w: document.documentElement.clientWidth, h: window.innerHeight })
      };
    }
    const el = S.el;
    return {
      get: () => el.scrollTop,
      set: (y) => el.scrollTo({ top: y, behavior: 'instant' }),
      viewH: () => el.clientHeight,
      viewW: () => el.clientWidth,
      contentH: () => el.scrollHeight,
      crop: () => {
        const r = el.getBoundingClientRect();
        return { x: Math.max(0, r.left), y: Math.max(0, r.top), w: el.clientWidth, h: el.clientHeight };
      }
    };
  }

  // ---------- helpers ----------
  async function decodeFrame(dataUrl) {
    const binary = atob(dataUrl.slice(dataUrl.indexOf(',') + 1));
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    return createImageBitmap(new Blob([bytes], { type: 'image/png' }));
  }

  async function waitForViewportImages() {
    const vh = window.innerHeight;
    const pending = [];
    for (const img of document.images) {
      const r = img.getBoundingClientRect();
      if (r.bottom < -50 || r.top > vh + 50) continue;
      if (img.complete && img.naturalWidth > 0) continue;
      pending.push(new Promise((res) => {
        img.addEventListener('load', res, { once: true });
        img.addEventListener('error', res, { once: true });
      }));
    }
    if (!pending.length) return;
    await Promise.race([Promise.all(pending), sleep(CFG.imageWaitMax)]);
  }

  function freeze(on) {
    const existing = document.getElementById(STYLE_ID);
    if (!on) { if (existing) existing.remove(); return; }
    if (existing) return;
    const style = document.createElement('style');
    style.id = STYLE_ID;
    style.textContent =
      '*,*::before,*::after{animation-play-state:paused !important;transition:none !important}' +
      'html{scroll-behavior:auto !important}';
    document.documentElement.appendChild(style);
  }

  function findStickyElements() {
    const out = [];
    const root = document.body || document.documentElement;
    for (const el of root.querySelectorAll('*')) {
      const pos = getComputedStyle(el).position;
      if (pos !== 'fixed' && pos !== 'sticky') continue;
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) out.push(el);
    }
    return out;
  }

  function fileName(type) {
    const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
    const slug = (location.hostname + location.pathname)
      .replace(/[^a-z0-9]+/gi, '-').replace(/^-|-$/g, '').slice(0, 80);
    return `${slug}_${stamp}.${EXT[type] || 'png'}`;
  }

  function growCanvas(canvas, newHeight, bg) {
    const next = document.createElement('canvas');
    next.width = canvas.width;
    next.height = newHeight;
    const nctx = next.getContext('2d');
    nctx.fillStyle = bg;
    nctx.fillRect(0, 0, next.width, next.height);
    nctx.drawImage(canvas, 0, 0);
    return next;
  }

  // ---------- main ----------
  async function start() {
    running = true;

    let S, api, restore;
    const hiddenEls = [];
    const hiddenSet = new Set();
    // Each element is recorded once, so its original visibility is what gets restored
    // even when it matches a hide selector and is also sticky.
    const hide = (el) => {
      if (hiddenSet.has(el)) return;
      hiddenSet.add(el);
      hiddenEls.push([el, el.style.visibility]);
      el.style.visibility = 'hidden';
    };
    let bitmap = null;

    try {
      await badge('...', 'busy');
      await loadConfig();

      S = getScroller();
      api = makeScrollApi(S);
      restore = { y: api.get(), winY: window.scrollY, winX: window.scrollX };

      if (CFG.freezeAnimations) freeze(true);
      for (const sel of CFG.hideSelectors) {
        // A hand-typed selector can be invalid; skip it rather than fail the run.
        try { document.querySelectorAll(sel).forEach(hide); } catch { log('bad selector:', sel); }
      }

      const dpr = window.devicePixelRatio || 1;
      const outScale = CFG.outputScale === 'native' ? dpr : CFG.outputScale;

      api.set(0);
      await raf();
      await sleep(CFG.firstSettleDelay);
      await waitForViewportImages();

      const viewH = api.viewH();
      const viewW = api.viewW();
      let contentH = Math.max(api.contentH(), viewH);

      log('scroller:', S.mode, S.mode === 'element' ? S.el : '(document)',
          { viewW, viewH, contentH, dpr, outScale });

      // Width is the visible width only — we never scroll horizontally, so a
      // horizontally-scrolling page is captured at its visible width rather than
      // stretched to fit its full scrollWidth.
      const outW = Math.round(viewW * outScale);
      let outH = Math.round(contentH * outScale);

      if (outW > CFG.maxCanvasEdge || outH > CFG.maxCanvasEdge || outW * outH > CFG.maxCanvasArea) {
        throw new Error(
          `Page too large for one image: ${viewW}×${Math.round(contentH)} CSS px at ` +
          `${outScale}x. Lower the output scale in the extension's options.`
        );
      }

      const bg = getComputedStyle(document.body || document.documentElement).backgroundColor || '#ffffff';
      let canvas = document.createElement('canvas');
      canvas.width = outW;
      canvas.height = outH;
      let ctx = canvas.getContext('2d');
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = 'high';
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, outW, outH);

      let frame = 0;
      let lastY = -1;
      let targetY = 0;

      while (frame < CFG.maxFrames) {
        if (frame > 0) {
          api.set(targetY);
          await raf();
          await sleep(CFG.settleDelay);
          await waitForViewportImages();
        }

        const actualY = api.get();

        // Termination is driven by whether scrolling actually advanced, never by a
        // height measured before the page had a chance to grow. If we didn't move,
        // this frame would duplicate the previous one, so stop without capturing it.
        if (frame > 0 && actualY <= lastY + 1) {
          log('reached bottom at', actualY, 'after', frame, 'frames');
          break;
        }

        // Fixed/sticky elements stay in frame 0 and are hidden after that so they
        // don't repeat. Re-scanned every frame, because many headers only turn fixed
        // once the page has been scrolled.
        if (frame > 0) {
          const before = hiddenEls.length;
          findStickyElements().forEach(hide);
          if (hiddenEls.length > before) await raf();
        }

        const measured = Math.max(api.contentH(), viewH);
        await badge(`${Math.min(99, Math.round(((actualY + viewH) / measured) * 100))}%`, 'busy');

        const { dataUrl } = await send({ type: 'CAPTURE_VIEWPORT' });
        bitmap = await decodeFrame(dataUrl);

        // Lazy content may have grown the page while we scrolled into it.
        const nowH = Math.max(api.contentH(), viewH);
        if (nowH > contentH) {
          contentH = nowH;
          const newOutH = Math.round(contentH * outScale);
          if (newOutH <= CFG.maxCanvasEdge && outW * newOutH <= CFG.maxCanvasArea) {
            canvas = growCanvas(canvas, newOutH, bg);
            ctx = canvas.getContext('2d');
            ctx.imageSmoothingEnabled = true;
            ctx.imageSmoothingQuality = 'high';
            outH = newOutH;
            log('page grew to', contentH);
          }
        }

        // Crop the captured frame down to the scrolling region, in device pixels.
        const c = api.crop();
        const sx = Math.round(c.x * dpr);
        const sy = Math.round(c.y * dpr) + (frame === 0 ? 0 : Math.round(CFG.overlapGuard * dpr));
        const sw = Math.round(c.w * dpr);
        const trimDest = frame === 0 ? 0 : Math.round(CFG.overlapGuard * outScale);
        const destY = Math.round(actualY * outScale) + trimDest;

        let destH = Math.round((c.h - (frame === 0 ? 0 : CFG.overlapGuard)) * outScale);
        destH = Math.min(destH, outH - destY);
        const sh = Math.min(Math.round(destH * (dpr / outScale)), bitmap.height - sy);

        if (destH > 0 && sh > 0) {
          ctx.drawImage(bitmap, sx, sy, sw, sh, 0, destY, outW, destH);
        }
        bitmap.close();
        bitmap = null;

        lastY = actualY;
        targetY = actualY + viewH;
        frame++;
      }

      await badge('sav', 'busy');
      log('done:', frame + 1, 'frames ->', outW + 'x' + outH);

      // Chrome's WebP encoder silently crops anything past 16383 px on either edge,
      // so a long page saved as WebP would lose its bottom. JPEG goes to 65535.
      let format = CFG.format;
      if (format === 'image/webp' && (outW > WEBP_MAX_EDGE || outH > WEBP_MAX_EDGE)) {
        format = 'image/jpeg';
        log('too tall for WebP (' + outW + 'x' + outH + '), saving as JPEG');
      }

      const blob = await new Promise((res, rej) =>
        canvas.toBlob((b) => (b ? res(b) : rej(new Error('encode failed'))), format, CFG.quality)
      );

      // Saved through a blob URL rather than chrome.downloads, so the extension
      // never needs the "downloads" permission.
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = fileName(blob.type);
      document.documentElement.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 20000);

      await badge(`${(blob.size / 1048576).toFixed(1)}M`, 'ok');
      setTimeout(() => badge('', null), 3000);
    } catch (err) {
      console.error('[FPC]', err);
      await badge('ERR', 'error');
      setTimeout(() => badge('', null), 4000);
      alert('Capture failed: ' + (err && err.message ? err.message : err));
    } finally {
      if (bitmap) bitmap.close();
      hiddenEls.forEach(([el, v]) => (el.style.visibility = v));
      freeze(false);
      if (api && restore) {
        api.set(restore.y);
        window.scrollTo({ left: restore.winX, top: restore.winY, behavior: 'instant' });
      }
      running = false;
    }
  }
})();
