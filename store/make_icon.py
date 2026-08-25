"""FullSnap icon — a long page and a downward capture arrow.

Every size is rendered from the same unit-square geometry at 16x supersample
rather than downscaled from one bitmap. The 16px build drops the interior
content lines, which turn to mush at that size, and widens the page so the
arrow still reads.
"""
from PIL import Image, ImageDraw
import os

BLUE_TOP    = (76, 147, 255)
BLUE_BOT    = (18, 87, 201)
PAGE        = (255, 255, 255)
PAGE_TINT   = (198, 217, 245)
PAGE_TINT_2 = (223, 233, 248)
ARROW       = (21, 96, 219)

SS = 16


def draw_icon(size, simplified=False):
    S = size * SS
    u = lambda v: round(v * S)

    # Gradient covers the whole square; the rounded shape is carried by ALPHA only.
    # Compositing onto transparent black instead would leave a dark fringe on the
    # antialiased corners, which shows as a halo on a light toolbar.
    grad = Image.new("RGB", (1, S))
    for y in range(S):
        t = y / (S - 1)
        grad.putpixel((0, y), tuple(round(a + (b - a) * t)
                                    for a, b in zip(BLUE_TOP, BLUE_BOT)))
    icon = grad.resize((S, S), Image.BICUBIC).convert("RGBA")
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1],
                                           radius=u(0.225), fill=255)
    icon.putalpha(mask)
    d = ImageDraw.Draw(icon)

    def arrow(sy0, sy1, hy, hw, w, col):
        d.rounded_rectangle([u(0.5) - w // 2, sy0, u(0.5) + w // 2, sy1],
                            radius=w // 3, fill=col)
        d.polygon([(u(0.5) - hw, sy1 - u(0.004)), (u(0.5) + hw, sy1 - u(0.004)),
                   (u(0.5), hy)], fill=col)

    if simplified:
        # Wider sheet, fatter arrow: at 16px the page is only ~9 device pixels across.
        d.rounded_rectangle([u(0.22), u(0.115), u(0.78), u(0.885)],
                            radius=u(0.06), fill=PAGE)
        arrow(u(0.36), u(0.62), u(0.83), u(0.21), u(0.11), ARROW)
    else:
        d.rounded_rectangle([u(0.285), u(0.125), u(0.715), u(0.875)],
                            radius=u(0.05), fill=PAGE)
        ix0, ix1 = u(0.355), u(0.645)
        d.rounded_rectangle([ix0, u(0.195), ix1, u(0.315)],
                            radius=u(0.018), fill=PAGE_TINT)
        for ty in (0.360, 0.425):
            d.rounded_rectangle([ix0, u(ty), ix1, u(ty + 0.038)],
                                radius=u(0.019), fill=PAGE_TINT_2)
        arrow(u(0.505), u(0.695), u(0.845), u(0.135), u(0.068), ARROW)

    return icon.resize((size, size), Image.LANCZOS)


root = "/Users/cobymyers/projects/full-page-capture"
for s in (16, 48, 128):
    im = draw_icon(s, simplified=(s <= 16))
    im.save(f"{root}/icons/icon{s}.png")
    print(f"  icons/icon{s}.png   {im.size[0]}x{im.size[1]} {im.mode}")

# Store listing icon: Google asks for the art inset in a 96px box on a 128 canvas.
store = Image.new("RGBA", (128, 128), (255, 255, 255, 0))
art = draw_icon(96)
store.paste(art, (16, 16), art)
store.save(f"{root}/store/store-icon-128.png")
print("  store/store-icon-128.png   128x128 (96px art + 16px padding)")
