# Privacy Policy — FullSnap

**Last updated: 24 August 2026**

FullSnap does not collect, transmit, store, or sell any user data.

## What the extension does with your data

The extension takes screenshots of a webpage you are viewing, stitches them into a
single image, and saves that image to your computer through Chrome's normal download
flow. All of this happens locally, inside your browser.

- **No data is sent to any server.** The extension contains no network code of any
  kind — no analytics, no telemetry, no crash reporting, no remote configuration, and
  no remote code execution.
- **Captured images are never uploaded.** They exist only in your browser's memory
  during a capture and then in your own downloads folder.
- **No browsing history is read or recorded.** The extension can only read a page's
  address at the moment you click its toolbar icon on that tab, and only to build the
  suggested filename and to check whether Chrome permits capture on that page.

## What is stored

Your capture preferences (image format, quality, output scale, timing, and any CSS
selectors you choose to hide) are saved with Chrome's `storage.sync` API. If you are
signed in to Chrome, these preferences sync between your own devices through your
Google account, in the same way as your bookmarks. They contain only the settings you
choose, never page content or addresses. Uninstalling the extension removes them.

## Site access

The extension uses the `activeTab` permission. It has no standing access to any
website. It gains temporary access to a single tab only when you click its toolbar
icon on that tab, and that access ends when the tab navigates or closes. It does not
run in the background, and it does not run on pages you have not explicitly asked it
to capture.

## Permissions and why they exist

| Permission | Why |
|---|---|
| `activeTab` | Read the current tab's pixels and dimensions, for the one tab you clicked on. |
| `scripting` | Inject the capture routine into that tab when you click the icon. |
| `storage` | Remember your format, quality, and timing preferences. |

## Children's privacy

The extension collects no data from anyone, including children under 13.

## Changes

Any change to this policy will be published with a new "Last updated" date, alongside
the version that introduces it.

## Contact

Questions about this policy can be sent to the developer through the extension's
Chrome Web Store support tab.
