"""Chrome Web Store small promo tile, 440x280 — the image shown on FullSnap's card
in search results and category pages. Without one the store shows the 128px icon
floating on a white card.

Drawn at 2x and downsampled. The right half is a real FullSnap capture, tilted and
running off the bottom edge to read as "a page longer than the screen", with a
scan line partway down marking the capture in progress.

    python3 store/make_promo.py                       # current palette into store/
    python3 store/make_promo.py --palette signal --glyph scan --out /some/dir
"""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_icon import PALETTES, CURRENT, CURRENT_GLYPH, GLYPHS, draw_icon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, X = 440, 280, 2          # output size and supersample factor
HELV = "/System/Library/Fonts/HelveticaNeue.ttc"

# Per-palette tile styling. glow sits behind the page; scan is the capture line.
# Wording options for the tile bullets. The longer the lines, the further the page
# card slides off the right edge to make room.
BULLET_SETS = {
    "final":   ("One click, full-page screenshot.", "No sign-up, no tracking, no paywall.",
                "PNG, JPG or WebP."),
    "limits":  ("One click, full-page screenshot.", "No sign-up, no tracking, no limits.",
                "PNG, JPG or WebP."),
    "plain":   ("Full page, one click", "Looks just like the site",
                "PNG, JPG or WebP", "Private. No tracking."),
    "benefit": ("Screenshot entire pages", "Pixel-perfect every time",
                "PNG, JPG or WebP", "No sign-up, no tracking"),
    "punchy":  ("One click. Whole page.", "Exactly what you see",
                "PNG, JPG or WebP", "Private by design"),
}
CURRENT_BULLETS = "final"

TILES = {
    "blue":   dict(top=(28, 92, 214), bot=(10, 44, 120), glow=(140, 190, 255, 70),
                   scan=(255, 255, 255), title=(255, 255, 255), sub=(200, 220, 255)),
    "onyx":   dict(top=(30, 30, 34), bot=(6, 6, 7), glow=(255, 255, 255, 26),
                   scan=(255, 255, 255), title=(255, 255, 255), sub=(150, 150, 158)),
    "signal": dict(top=(28, 28, 32), bot=(6, 6, 7), glow=(255, 90, 31, 60),
                   scan=(255, 90, 31), title=(255, 255, 255), sub=(214, 214, 220)),
    "ink":    dict(top=(14, 14, 16), bot=(14, 14, 16), glow=(255, 255, 255, 14),
                   scan=(255, 255, 255), title=(255, 255, 255), sub=(140, 140, 148)),
}


def gradient(w, h, top, bot):
    g = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / (h - 1)
        g.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bot)))
    return g.resize((w, h), Image.BICUBIC).convert("RGBA")


def page_card(cap, width, T):
    """The capture as a rounded card with capture brackets and a scan line, unrotated."""
    page = cap.resize((width, round(cap.height * width / cap.width)), Image.LANCZOS)
    pw, ph = page.size
    m = 26 * X                                   # room for the brackets
    layer = Image.new("RGBA", (pw + 2 * m, ph + 2 * m), (0, 0, 0, 0))

    mask = Image.new("L", page.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=7 * X, fill=255)
    card = page.convert("RGBA")

    # Below the scan line the page is still to come: dim it.
    scan_y = round(ph * 0.36)
    shade = Image.new("RGBA", (pw, ph - scan_y), (0, 0, 0, 120))
    card.alpha_composite(shade, (0, scan_y))
    card.putalpha(mask)

    shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([m, m + 10 * X, m + pw, m + ph + 10 * X],
                                             radius=7 * X, fill=(0, 0, 0, 190))
    layer.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14 * X)))
    layer.alpha_composite(card, (m, m))

    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([m, m, m + pw - 1, m + ph - 1], radius=7 * X,
                        outline=(255, 255, 255, 80), width=X)

    # Scan line with a soft bloom.
    glow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rectangle([m - 10 * X, m + scan_y - 4 * X, m + pw + 10 * X,
                                    m + scan_y + 4 * X], fill=T["scan"] + (150,))
    layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(6 * X)))
    d.rectangle([m - 10 * X, m + scan_y - X, m + pw + 10 * X, m + scan_y + X],
                fill=T["scan"] + (255,))

    # Corner brackets around the captured region (top of page to the scan line).
    L, t, c = 22 * X, 3 * X, T["scan"] + (255,)
    x0, y0, x1, y1 = m - 12 * X, m - 12 * X, m + pw + 12 * X, m + scan_y
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1)):
        d.rectangle([min(cx, cx + sx * L), cy, max(cx, cx + sx * L), cy + t], fill=c)
        d.rectangle([min(cx, cx + sx * t), cy, max(cx, cx + sx * t), cy + sy * L], fill=c)
    return layer


def build(palette, out_dir, glyph=CURRENT_GLYPH, bullets=CURRENT_BULLETS):
    BULLETS = BULLET_SETS[bullets]
    P, T = PALETTES[palette], TILES[palette]
    w, h = W * X, H * X
    tile = gradient(w, h, T["top"], T["bot"])

    # Left: icon and name on one line, then the feature bullets. The store shows this
    # tile at about half size in search results, so the text stays big.
    f_title = ImageFont.truetype(HELV, 38 * X, index=1)
    f_item = ImageFont.truetype(HELV, 19 * X, index=10)
    x0 = 24 * X
    text_end = x0 + 18 * X + max(f_item.getlength(t) for t in BULLETS)

    # The page card sits just right of the text and runs off the tile's right edge
    # when the lines are long. CARD_INSET is how far the visible page starts inside
    # the rotated layer (bracket margin plus the tilt).
    cap = Image.open(f"{ROOT}/store/source/scenemap-co_2026-08-25T04-11-39.webp").convert("RGB")
    card = page_card(cap, 120 * X, T).rotate(-7, resample=Image.BICUBIC, expand=True)
    CARD_INSET = 40 * X
    card_x = max(w - card.width + 6 * X, round(text_end + 14 * X - CARD_INSET))

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gx = card_x + CARD_INSET
    ImageDraw.Draw(glow).ellipse([gx - 40 * X, h * 0.05, gx + 230 * X, h * 0.95], fill=T["glow"])
    tile.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60 * X)))
    tile.alpha_composite(card, (card_x, 14 * X))

    d = ImageDraw.Draw(tile)
    icon = draw_icon(40 * X, P, glyph=glyph)
    row, gap = 30 * X, 14 * X
    block = 40 * X + gap + len(BULLETS) * row - (row - 19 * X)
    x, y = x0, (h - block) // 2
    tile.alpha_composite(icon, (x, y))
    d.text((x + 50 * X, y + 40 * X // 2), "FullSnap", font=f_title, fill=T["title"], anchor="lm")
    y += 40 * X + gap
    for text in BULLETS:
        cy = y + 19 * X // 2 + X
        d.ellipse([x + 3 * X, cy - 3 * X, x + 9 * X, cy + 3 * X], fill=T["scan"])
        d.text((x + 18 * X, cy), text, font=f_item, fill=T["sub"], anchor="lm")
        y += row
    print(f"  text ends at {text_end / X:.0f}px; page card shows from {gx / X:.0f}px")

    out = tile.convert("RGB").resize((W, H), Image.LANCZOS)
    os.makedirs(out_dir, exist_ok=True)
    p = f"{out_dir}/promo-small-440x280.png"
    out.save(p, "PNG", optimize=True)
    im = Image.open(p)
    assert im.size == (W, H) and im.mode == "RGB", (im.size, im.mode)
    print(f"  {p}  {im.size[0]}x{im.size[1]} {im.mode}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--palette", default=CURRENT, choices=sorted(TILES))
    ap.add_argument("--glyph", default=CURRENT_GLYPH, choices=GLYPHS)
    ap.add_argument("--bullets", default=CURRENT_BULLETS, choices=sorted(BULLET_SETS))
    ap.add_argument("--out", default=f"{ROOT}/store")
    a = ap.parse_args()
    build(a.palette, a.out, a.glyph, a.bullets)
