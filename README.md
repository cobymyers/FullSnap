# FullSnap (v1.4.2)

Chrome extension (MV3). Captures a whole page as one image using **real browser
pixels** — it scrolls once, screenshotting each viewport via `chrome.tabs.captureVisibleTab`,
compositing frames onto a single canvas as it goes.

No data leaves the browser. There is no network code in this extension.

## Install

**From the Chrome Web Store:** install, then pin the extension so the icon is always
visible.

**From source (development):** open `chrome://extensions`, turn on Developer mode,
click **Load unpacked**, and select this folder. After editing files, click the
**reload** icon on the extension card — no tab reload needed.

## Use

Click the toolbar icon. That's the only trigger — there is no on-page button.

Feedback appears on the toolbar badge, since anything drawn on the page would end up
inside the screenshot:

| Badge | Meaning |
|---|---|
| `...` blue | starting |
| `45%` blue | capture progress |
| `sav` blue | encoding and saving |
| `1.2M` green | done, with the file size |
| `ERR` red | failed; details in the page console and an alert |
| `n/a` red | this page can't be captured (see limitations) |

## Settings

Right-click the toolbar icon → **Options**, or open the extension's card on
`chrome://extensions` → **Extension options**. Settings are stored with
`chrome.storage.sync` and apply to the next capture.

### Size and quality

| Setting | Default | Notes |
|---|---|---|
| Image format | WebP | JPEG for max compatibility, PNG only if lossless matters. Captures taller than 16,383 px are saved as JPEG instead, since WebP cannot hold them. |
| Quality | `0.92` | 0.80–0.85 is usually indistinguishable and much smaller. Ignored for PNG. |
| Output scale | `1×` | `1×` = CSS pixels. Native = full retina, ~4× the bytes. |

Rough sizes for one long ecommerce page:

| Settings | Size |
|---|---|
| PNG @ native | ~31 MB |
| PNG @ 1× | ~8 MB |
| JPEG 0.92 @ 1× | ~1.5 MB |
| **WebP 0.92 @ 1× (default)** | **~0.9 MB** |
| WebP 0.85 @ 1× | ~0.6 MB |

### Pacing

| Setting | Default | Notes |
|---|---|---|
| Settle delay | `90` | ms after each scroll. Raise on animation-heavy pages. |
| First-frame delay | `350` | Extra time before frame 1. |
| Image wait cap | `600` | Ceiling on waiting for in-view images to load. |
| Freeze animations | on | Pauses CSS animations/transitions during the run. |

### Advanced

| Setting | Notes |
|---|---|
| Max frames | Hard stop for infinite-scroll pages. Default 400. |
| Hide before capture | One CSS selector per line, e.g. `#onetrust-banner-sdk`, `.chat-widget`. |
| Console logging | Logs a per-run summary to the page console (F12). Off by default. |

Stitching constants that are not user-facing (`overlapGuard`, `maxCanvasEdge`,
`maxCanvasArea`) live in `DEFAULTS` at the top of `content.js`.

## Permissions

| Permission | Why |
|---|---|
| `activeTab` | Capture the pixels of the one tab you clicked on. No standing access to any site. |
| `scripting` | Inject the capture routine into that tab, on click. |
| `storage` | Remember your settings. |

There are no host permissions. Nothing is injected into any page until you click the
icon on it, and the grant expires when that tab navigates away.

## Troubleshooting a short capture

Turn on **Console logging** in Options, open DevTools (F12) on the page, and run a
capture. The console prints the detected scroller and dimensions, then one line per
notable event:

```
[FPC] scroller: window (document) {viewW: 1512, viewH: 830, contentH: 9420, dpr: 2, outScale: 1}
[FPC] page grew to 11380
[FPC] reached bottom at 10550 after 13 frames
[FPC] done: 14 frames -> 1512x11380
```

If `contentH` is close to `viewH`, the page isn't scrolling the document — the
extension falls back to the largest scrollable element, which shows as
`scroller: element` followed by the node.

## Known limitations

- **Horizontal scroll.** Captured at visible width; pages wider than the viewport
  are not scrolled sideways.
- **Sticky headers.** Kept in frame 1, hidden after. Transform-based headers may repeat.
- **Capture throttle.** Chrome caps `captureVisibleTab` near 2 calls/sec, so ~2.5s per
  10 viewports is the floor regardless of tuning.
- **Tab must stay visible.** Switching tabs or minimizing mid-run aborts the capture
  with an error rather than writing a corrupted image.
- **Restricted pages** (badge shows `n/a`): `chrome://`, `edge://`, the Web Store, the
  built-in PDF viewer, other extensions' pages. Chrome blocks all scripting there.
  Local `file://` pages need "Allow access to file URLs" enabled on the extension's card.
- **Infinite scroll** stops at the max-frames limit.

## Publishing

`STORE_LISTING.md` holds the Chrome Web Store submission answers — single purpose,
permission justifications, data disclosures — and the asset checklist.
`PRIVACY.md` is the privacy policy; it must be hosted at a public URL for the listing.

Build the upload zip with:

```bash
./package.sh
```
