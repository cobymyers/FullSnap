"""FullSnap icon — a long page and a downward capture arrow.

Every size is rendered from the same unit-square geometry at 16x supersample
rather than downscaled from one bitmap. The 16px build drops the interior
content lines, which turn to mush at that size, and widens the page so the
arrow still reads.

    python3 store/make_icon.py                     # current palette into icons/ and store/
    python3 store/make_icon.py --palette signal --glyph scan --out /some/dir
"""
from PIL import Image, ImageDraw
import argparse, os

# bg_top/bg_bot: tile gradient. rim: faint inner edge so a black tile still shows
# on Chrome's dark toolbar. outline: draw the page as a line drawing, not a sheet.
PALETTES = {
    "blue": dict(bg_top=(76, 147, 255), bg_bot=(18, 87, 201), page=(255, 255, 255),
                 tint=(198, 217, 245), tint2=(223, 233, 248), arrow=(21, 96, 219)),
    "onyx": dict(bg_top=(62, 62, 68), bg_bot=(12, 12, 14), page=(255, 255, 255),
                 tint=(206, 206, 212), tint2=(228, 228, 232), arrow=(12, 12, 14),
                 rim=(255, 255, 255, 46)),
    "signal": dict(bg_top=(52, 52, 58), bg_bot=(10, 10, 12), page=(255, 255, 255),
                   tint=(206, 206, 212), tint2=(228, 228, 232), arrow=(255, 90, 31),
                   rim=(255, 255, 255, 46)),
    "ink": dict(bg_top=(18, 18, 20), bg_bot=(18, 18, 20), page=(255, 255, 255),
                tint=(116, 116, 124), tint2=(80, 80, 88), arrow=(255, 255, 255),
                rim=(255, 255, 255, 56), outline=True),
}
CURRENT = "signal"
CURRENT_GLYPH = "camera"

SS = 16


GLYPHS = ("page", "viewfinder", "lens", "instant", "camera", "stitch", "scan")


def brackets(d, u, A, small):
    """Orange camera-viewfinder corners framing the whole tile."""
    x0, y0, x1, y1 = 0.17, 0.11, 0.83, 0.89
    L, t = (0.17, 0.06) if not small else (0.2, 0.1)
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.rounded_rectangle([u(min(cx, cx + sx * L)), u(min(cy, cy + sy * t)),
                             u(max(cx, cx + sx * L)), u(max(cy, cy + sy * t))],
                            radius=u(t / 2), fill=A)
        d.rounded_rectangle([u(min(cx, cx + sx * t)), u(min(cy, cy + sy * L)),
                             u(max(cx, cx + sx * t)), u(max(cy, cy + sy * L))],
                            radius=u(t / 2), fill=A)


def lens(d, u, cx, cy, r, dark, accent, small):
    """A camera lens: dark barrel, accent glass, and a glint (dropped when tiny)."""
    d.ellipse([u(cx - r), u(cy - r), u(cx + r), u(cy + r)], fill=dark)
    g = r * 0.52
    d.ellipse([u(cx - g), u(cy - g), u(cx + g), u(cy + g)], fill=accent)
    if not small:
        h = r * 0.17
        hx, hy = cx - r * 0.2, cy - r * 0.2
        d.ellipse([u(hx - h), u(hy - h), u(hx + h), u(hy + h)], fill=(255, 255, 255))


def draw_glyph(icon, d, u, P, glyph, small):
    """The newer, simpler marks. Each one says "the whole tall page, captured"."""
    W, A, K = P["page"], P["arrow"], P["bg_bot"]
    line = P.get("tint", (206, 206, 212))
    if glyph == "viewfinder":
        # A tall sheet inside camera-style corner brackets.
        px0, px1, py0, py1 = (0.36, 0.64, 0.20, 0.80) if not small else (0.34, 0.66, 0.24, 0.76)
        d.rounded_rectangle([u(px0), u(py0), u(px1), u(py1)], radius=u(0.05), fill=W)
        brackets(d, u, A, small)
    elif glyph == "lens":
        # Viewfinder, with a lens set into the page: "photograph this page".
        px0, px1, py0, py1 = (0.355, 0.645, 0.20, 0.80) if not small else (0.33, 0.67, 0.24, 0.76)
        d.rounded_rectangle([u(px0), u(py0), u(px1), u(py1)], radius=u(0.05), fill=W)
        lens(d, u, 0.5, 0.5, 0.105 if not small else 0.13, K, A, small)
        brackets(d, u, A, small)
    elif glyph == "instant":
        # An instant camera feeding out one long print.
        if not small:
            d.rounded_rectangle([u(0.36), u(0.46), u(0.64), u(0.86)], radius=u(0.035), fill=W)
            for y in (0.58, 0.65, 0.72):
                d.rounded_rectangle([u(0.41), u(y), u(0.59), u(y + 0.03)],
                                    radius=u(0.015), fill=line)
            d.rounded_rectangle([u(0.37), u(0.16), u(0.49), u(0.25)], radius=u(0.03), fill=W)
            d.rounded_rectangle([u(0.25), u(0.21), u(0.75), u(0.47)], radius=u(0.07), fill=W)
            d.rectangle([u(0.34), u(0.43), u(0.66), u(0.45)], fill=K)       # print slot
            lens(d, u, 0.5, 0.33, 0.085, K, A, small)
        else:
            d.rounded_rectangle([u(0.34), u(0.44), u(0.66), u(0.90)], radius=u(0.04), fill=W)
            d.rounded_rectangle([u(0.18), u(0.14), u(0.82), u(0.48)], radius=u(0.08), fill=W)
            lens(d, u, 0.5, 0.31, 0.12, K, A, small)
        if not small:
            brackets(d, u, A, small)
    elif glyph == "camera":
        # A plain camera in the viewfinder: the most literal "screenshot" mark.
        if not small:
            d.rounded_rectangle([u(0.37), u(0.27), u(0.52), u(0.37)], radius=u(0.03), fill=W)
            d.rounded_rectangle([u(0.26), u(0.33), u(0.74), u(0.69)], radius=u(0.075), fill=W)
            lens(d, u, 0.5, 0.51, 0.125, K, A, small)
            brackets(d, u, A, small)
        else:
            d.rounded_rectangle([u(0.32), u(0.17), u(0.54), u(0.32)], radius=u(0.05), fill=W)
            d.rounded_rectangle([u(0.12), u(0.26), u(0.88), u(0.82)], radius=u(0.1), fill=W)
            lens(d, u, 0.5, 0.54, 0.2, K, A, small)
    elif glyph == "stitch":
        # One tall sheet cut into three screenfuls; the last one, still to come, in accent.
        x0, x1 = (0.30, 0.70) if not small else (0.24, 0.76)
        frames = ((0.12, 0.36), (0.40, 0.62), (0.66, 0.88)) if not small else \
                 ((0.10, 0.34), (0.40, 0.60), (0.66, 0.90))
        for i, (a, b) in enumerate(frames):
            d.rounded_rectangle([u(x0), u(a), u(x1), u(b)], radius=u(0.045),
                                fill=A if i == 2 else W)
    elif glyph == "scan":
        # A tall sheet: captured above the line, still to come (faded) below it.
        x0, x1, y0, y1, sy = (0.32, 0.68, 0.12, 0.88, 0.54) if not small else \
                             (0.27, 0.73, 0.10, 0.90, 0.54)
        mask = Image.new("L", icon.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([u(x0), u(y0), u(x1), u(y1)],
                                               radius=u(0.05), fill=255)
        box = (0, u(sy), icon.size[0], icon.size[1])
        mask.paste(mask.crop(box).point(lambda v: v * 95 // 255), box[:2])
        sheet = Image.new("RGBA", icon.size, W + (255,))
        sheet.putalpha(mask)
        icon.alpha_composite(sheet)
        t = 0.06 if not small else 0.1
        d.rounded_rectangle([u(0.17), u(sy - t / 2), u(0.83), u(sy + t / 2)],
                            radius=u(t / 2), fill=A)


def draw_icon(size, P, simplified=False, glyph="page"):
    S = size * SS
    u = lambda v: round(v * S)

    # Gradient covers the whole square; the rounded shape is carried by ALPHA only.
    # Compositing onto transparent black instead would leave a dark fringe on the
    # antialiased corners, which shows as a halo on a light toolbar.
    grad = Image.new("RGB", (1, S))
    for y in range(S):
        t = y / (S - 1)
        grad.putpixel((0, y), tuple(round(a + (b - a) * t)
                                    for a, b in zip(P["bg_top"], P["bg_bot"])))
    icon = grad.resize((S, S), Image.BICUBIC).convert("RGBA")
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1],
                                           radius=u(0.225), fill=255)
    icon.putalpha(mask)

    if P.get("rim"):
        layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        w = max(SS, u(0.022 if size > 16 else 0.05))
        ImageDraw.Draw(layer).rounded_rectangle([0, 0, S - 1, S - 1], radius=u(0.225),
                                                outline=P["rim"], width=w)
        icon = Image.alpha_composite(icon, layer)
    d = ImageDraw.Draw(icon)

    def arrow(sy0, sy1, hy, hw, w, col):
        d.rounded_rectangle([u(0.5) - w // 2, sy0, u(0.5) + w // 2, sy1],
                            radius=w // 3, fill=col)
        d.polygon([(u(0.5) - hw, sy1 - u(0.004)), (u(0.5) + hw, sy1 - u(0.004)),
                   (u(0.5), hy)], fill=col)

    if glyph != "page":
        draw_glyph(icon, d, u, P, glyph, small=simplified)
        return icon.resize((size, size), Image.LANCZOS)

    outline = P.get("outline") and not simplified
    if simplified:
        # Wider sheet, fatter arrow: at 16px the page is only ~9 device pixels across.
        # An outlined page is unreadable at 16px, so every palette uses a solid sheet
        # here, and a light arrow is swapped for the tile colour so it shows on it.
        arrow_col = P["bg_bot"] if P.get("outline") else P["arrow"]
        d.rounded_rectangle([u(0.22), u(0.115), u(0.78), u(0.885)],
                            radius=u(0.06), fill=P["page"])
        arrow(u(0.36), u(0.62), u(0.83), u(0.21), u(0.11), arrow_col)
    else:
        box = [u(0.285), u(0.125), u(0.715), u(0.875)]
        if outline:
            d.rounded_rectangle(box, radius=u(0.05), outline=P["page"], width=u(0.04))
        else:
            d.rounded_rectangle(box, radius=u(0.05), fill=P["page"])
        ix0, ix1 = u(0.355), u(0.645)
        d.rounded_rectangle([ix0, u(0.195), ix1, u(0.315)],
                            radius=u(0.018), fill=P["tint"])
        for ty in (0.360, 0.425):
            d.rounded_rectangle([ix0, u(ty), ix1, u(ty + 0.038)],
                                radius=u(0.019), fill=P["tint2"])
        arrow(u(0.505), u(0.695), u(0.845), u(0.135), u(0.068), P["arrow"])

    return icon.resize((size, size), Image.LANCZOS)


def build(palette, icons_dir, store_dir, glyph=CURRENT_GLYPH):
    P = PALETTES[palette]
    os.makedirs(icons_dir, exist_ok=True)
    os.makedirs(store_dir, exist_ok=True)
    for s in (16, 48, 128):
        im = draw_icon(s, P, simplified=(s <= 16), glyph=glyph)
        im.save(f"{icons_dir}/icon{s}.png")
        print(f"  {icons_dir}/icon{s}.png   {im.size[0]}x{im.size[1]} {im.mode}")

    # Store listing icon: Google asks for the art inset in a 96px box on a 128 canvas.
    store = Image.new("RGBA", (128, 128), (255, 255, 255, 0))
    art = draw_icon(96, P, glyph=glyph)
    store.paste(art, (16, 16), art)
    store.save(f"{store_dir}/store-icon-128.png")
    print(f"  {store_dir}/store-icon-128.png   128x128 (96px art + 16px padding)")


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser()
    ap.add_argument("--palette", default=CURRENT, choices=sorted(PALETTES))
    ap.add_argument("--glyph", default=CURRENT_GLYPH, choices=GLYPHS)
    ap.add_argument("--out", help="write everything into this folder instead of the repo")
    a = ap.parse_args()
    if a.out:
        build(a.palette, a.out, a.out, a.glyph)
    else:
        build(a.palette, f"{root}/icons", f"{root}/store", a.glyph)
