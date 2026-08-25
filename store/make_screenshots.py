"""Build the Chrome Web Store screenshots: exactly 1280x800, 24-bit PNG, no alpha.

Sources are the raw macOS screenshots and a real FullSnap capture, all taken in
the same session so the page content matches across panels.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import glob, os

ROOT = "/Users/cobymyers/projects/full-page-capture"
OUT  = f"{ROOT}/store"
W, H = 1280, 800
BG_TOP, BG_BOT = (247, 248, 250), (232, 234, 239)
INK, MUTED, DOT = (24, 26, 31), (110, 116, 128), (90, 128, 240)
MARGIN = 56

HELV = "/System/Library/Fonts/HelveticaNeue.ttc"
font = lambda sz, idx: ImageFont.truetype(HELV, sz, index=idx)
F_LABEL, F_SUB  = font(24, 10), font(15, 0)
F_POINT, F_BODY = font(17, 10), font(15, 0)
F_CAP = font(15, 0)


def backdrop():
    g = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / (H - 1)
        g.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOT)))
    return g.resize((W, H), Image.BICUBIC).convert("RGBA")


def paste_card(canvas, im, xy, radius=10, blur=16, spread=7, opacity=58):
    """Rounded, drop-shadowed panel. The rounding also masks any residual
    window-corner bleed left in the source crop."""
    x, y = xy
    w, h = im.size
    sh = Image.new("RGBA", (w + blur * 4, h + blur * 4), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        [blur * 2, blur * 2 + spread, blur * 2 + w, blur * 2 + h + spread],
        radius=radius, fill=(15, 20, 32, opacity))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)), (x - blur * 2, y - blur * 2))
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    card = im.convert("RGBA"); card.putalpha(m)
    canvas.alpha_composite(card, (x, y))
    ImageDraw.Draw(canvas).rounded_rectangle([x, y, x + w - 1, y + h - 1],
                                             radius=radius, outline=(0, 0, 0, 38), width=1)


fit_w = lambda im, w: im.resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS)
fit_h = lambda im, h: im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = word
    if cur: lines.append(cur)
    return lines


def bullets(d, x, y_center, points, maxw=470, step=118):
    y = y_center - ((len(points) - 1) * step + 52) // 2
    for title, body in points:
        d.ellipse([x, y + 7, x + 7, y + 14], fill=DOT)
        d.text((x + 22, y), title, font=F_POINT, fill=INK)
        for i, line in enumerate(wrap(d, body, F_BODY, maxw)):
            d.text((x + 22, y + 27 + i * 21), line, font=F_BODY, fill=MUTED)
        y += step


def header(d, title, sub):
    d.text((MARGIN, 58), title, font=F_LABEL, fill=INK)
    d.text((MARGIN, 90), sub, font=F_SUB, fill=MUTED)


def finish(canvas, name):
    out = Image.new("RGB", (W, H), (255, 255, 255))
    out.paste(canvas.convert("RGB"), (0, 0))
    p = f"{OUT}/{name}"
    out.save(p, "PNG", optimize=True)
    im = Image.open(p)
    assert im.size == (1280, 800) and im.mode == "RGB", (im.size, im.mode)
    print(f"  {name}  {im.size[0]}x{im.size[1]} {im.mode} {os.path.getsize(p)//1024}KB")


# ---- sources -------------------------------------------------------------
SRC  = f"{OUT}/source"
pick = lambda pat: glob.glob(os.path.join(SRC, pat))[0]
raw_br = Image.open(pick("Screenshot*9.11.30*.png")).convert("RGB")
raw_op = Image.open(pick("Screenshot*9.12.00*.png")).convert("RGB")
cap    = Image.open(f"{SRC}/scenemap-co_2026-08-25T04-11-39.webp").convert("RGB")

bw, bh = raw_br.size
browser = raw_br.crop((4, 4, bw - 4, bh - 2))          # trim the window border highlight
ow, oh = raw_op.size
options = raw_op.crop((10, 8, ow - 6, oh))             # trim the page showing behind the dialog

# ---- 1. before / after ---------------------------------------------------
c = backdrop(); d = ImageDraw.Draw(c)
GAP, TOP = 44, 132
cap_r = fit_h(cap, H - TOP - 62)
br_r  = fit_w(browser, W - MARGIN * 2 - GAP - cap_r.width)
d.text((MARGIN, 58), "What you see", font=F_LABEL, fill=INK)
d.text((MARGIN, 90), "One screen of a page that keeps going", font=F_SUB, fill=MUTED)
cx = MARGIN + br_r.width + GAP
d.text((cx, 58), "What FullSnap saves", font=F_LABEL, fill=INK)
d.text((cx, 90), "The whole page, stitched into one image", font=F_SUB, fill=MUTED)
paste_card(c, br_r, (MARGIN, TOP))
paste_card(c, cap_r, (cx, TOP))
finish(c, "screenshot-1-before-after.png")

# ---- 2. the capture ------------------------------------------------------
c = backdrop(); d = ImageDraw.Draw(c)
big, px, py = fit_h(cap, 604), 96, 138
header(d, "Real browser pixels, top to bottom",
       "Web fonts, canvas, maps and CSS effects exactly as they rendered")
paste_card(c, big, (px, py))
txt = f"{cap.width} x {cap.height} px  ·  one file"
d.text((px + (big.width - d.textlength(txt, font=F_CAP)) / 2, py + big.height + 20),
       txt, font=F_CAP, fill=MUTED)
bullets(d, px + big.width + 84, py + big.height // 2, [
    ("Scrolls once", "Screenshots each viewport and composites the frames as it goes."),
    ("Keeps up with the page", "Grows the canvas when lazy-loaded content extends it mid-run."),
    ("Saves how you want", "WebP, JPEG or PNG, at CSS resolution or full retina."),
])
finish(c, "screenshot-2-full-capture.png")

# ---- 3. options ----------------------------------------------------------
c = backdrop(); d = ImageDraw.Draw(c)
dlg, px, py = fit_h(options, 604), 104, 138
header(d, "Set it up once, then forget it",
       "Format, quality and pacing are remembered for every capture")
paste_card(c, dlg, (px, py))
bullets(d, px + dlg.width + 90, py + dlg.height // 2, [
    ("Pick your output", "WebP, JPEG or PNG, at CSS resolution or full retina."),
    ("Hide the clutter", "Drop in CSS selectors for cookie banners or chat widgets."),
    ("Stays on your machine", "No account, no uploads, no analytics of any kind."),
])
finish(c, "screenshot-3-options.png")
