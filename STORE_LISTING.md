# Chrome Web Store submission notes

Copy-paste answers for the Developer Dashboard, plus the checklist of assets you still
need to produce. Nothing in this file ships in the extension package.

---

## 1. Store listing tab

**Name** (max 45 chars)

```
FullSnap
```

**Short description** (max 132 chars — must match `manifest.json`'s `description`)

```
Save an entire webpage as one image in a single click. No uploads, no tracking.
```

**Category:** Workflow & Planning (alternative: Developer Tools)

**Detailed description** — suggested copy:

```
FullSnap saves an entire webpage as one image — not just the part you can see.

Click the toolbar icon. The extension scrolls the page once, screenshots each screenful
using Chrome's own capture API, and stitches the frames into a single image that
downloads when it's done. Because it uses real browser pixels rather than re-rendering
the page, what you get is exactly what the page looked like: web fonts, canvas, video
posters, CSS effects and all.

FEATURES
• One click, no on-page buttons or overlays to get in the shot
• Progress shown on the toolbar badge, so it never appears in the image
• Handles app shells that scroll an inner panel instead of the document
• Sticky headers kept in the first frame, then hidden so they don't repeat
• Grows the canvas when lazy-loaded content extends the page mid-capture
• WebP, JPEG or PNG output, at CSS resolution or full retina
• Optionally hide cookie banners and chat widgets by CSS selector

PRIVACY
No data collection of any kind. There is no network code in this extension — nothing is
uploaded, no analytics, no tracking. Captures are saved straight to your downloads
folder. The extension has no standing access to any website: it uses activeTab, so it
can only touch a tab at the moment you click its icon on that tab.

LIMITATIONS
• The tab must stay in the foreground during a capture
• Pages wider than the window are captured at the visible width
• Chrome blocks all extensions on chrome:// pages, the Web Store, and the built-in PDF
  viewer
```

---

## 2. Privacy practices tab

**Single purpose** (one sentence, this is scored strictly):

```
FullSnap captures the currently open webpage as a single stitched image file and saves it to the user's computer.
```

**Permission justifications** — one field per permission:

| Field | Text to paste |
|---|---|
| `activeTab` | The extension screenshots the tab the user clicked on. activeTab is what grants tabs.captureVisibleTab access to that one tab, and only from the moment of the click. It is used in place of host permissions so the extension has no standing access to any site. |
| `scripting` | The capture routine (scroll, measure, stitch onto a canvas, save) must run in the page. It is injected with scripting.executeScript when the user clicks the toolbar icon. There is no statically declared content script, so no code runs on any page until the user asks for a capture. |
| `storage` | Stores the user's capture preferences — image format, quality, output scale, timing delays, and any CSS selectors to hide. Settings only; no page content or browsing data is stored. |
| Host permissions | None requested. |
| Remote code | **No, I am not using remote code.** All logic ships in the package; there are no external scripts, no eval, and no fetched configuration. |

**Data usage** — check **nothing** in the collection grid, then certify all three boxes:

- Not being sold to third parties, outside of approved use cases ✔
- Not being used or transferred for purposes unrelated to the item's single purpose ✔
- Not being used or transferred to determine creditworthiness or for lending ✔

**Privacy policy URL:** ✅ live and verified public —

```
https://github.com/cobymyers/FullSnap/blob/main/PRIVACY.md
```

Do not rename the branch, move the file, or make the repo private after submitting;
a dead privacy-policy link gets a published listing flagged.

---

## 3. Assets you still need to create

| Asset | Spec | Status |
|---|---|---|
| Store icon | 128×128 PNG | ✅ `store/store-icon-128.png` |
| Screenshots | 1280×800 or 640×400 PNG/JPEG, 1–5 of them | ✅ 3 ready in `store/` |
| Small promo tile | 440×280 PNG/JPEG | ✅ `store/promo-small-440x280.png` (shown on the search-results card) |
| Marquee promo tile | 1400×560 | ⬜ optional |

Ready in `store/`, upload in this order:

1. `screenshot-1-before-after.png` — viewport vs. full stitched capture
2. `screenshot-2-full-capture.png` — the capture, with what the run does
3. `screenshot-3-options.png` — the settings dialog

Rebuild any of them with `python3 store/make_screenshots.py`; raw sources live in
`store/source/`. Icons are regenerated with `python3 store/make_icon.py`, and the
promo tile with `python3 store/make_promo.py`. The look (black tile, orange camera mark)
and the tile bullets are set by `CURRENT`, `CURRENT_GLYPH` and `CURRENT_BULLETS` at the
top of those scripts.

---

## 4. Account prerequisites

- One-time $5 developer registration fee.
- Developer identity verification (a contact email must be verified on the account).
- Publishing as a new item takes days to a few weeks for first review; expect the
  longest queues if you ever add broad host permissions back.

---

## 5. Packaging

```bash
./package.sh
```

Produces `fullsnap-<version>.zip` containing only the runtime files —
manifest, the two scripts, the options page, and the icons. Upload that zip.

Do **not** zip the whole folder: `README.md`, `STORE_LISTING.md`, `PRIVACY.md`,
`package.sh` and `.git` must stay out of the package.
