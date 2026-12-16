"""Drawing shared by the arcade's theme renderers: a word fitted to a band on one line or two, and an image centered
on a square canvas. Not a renderer: theme_plugin.py skips files that start with "_"."""
from PIL import Image

WR = 4             # work resolution, pixels per final pixel


def word(text, band_w, band_h, draw, px=64 * WR):
    """`draw(text, px)` -> RGBA, fitted to the band: one line, or two at the space nearest the middle when
    two lines come out larger."""
    one = draw(text, px)
    k1 = min(band_w / one.width, band_h / one.height)
    if " " in text and one.height * k1 < band_h * 0.62:
        cut = min((i for i, c in enumerate(text) if c == " "), key=lambda i: abs(i - len(text) / 2))
        lines = [draw(t, px) for t in (text[:cut], text[cut + 1:])]
        W = max(l.width for l in lines)
        gap = int(px * 0.06)
        two = Image.new("RGBA", (W, lines[0].height + gap + lines[1].height), (0, 0, 0, 0))
        two.alpha_composite(lines[0], ((W - lines[0].width) // 2, 0))
        two.alpha_composite(lines[1], ((W - lines[1].width) // 2, lines[0].height + gap))
        if min(band_w / two.width, band_h / two.height) > k1:
            one = two
    k = min(band_w / one.width, band_h / one.height)
    return one.resize((max(1, int(one.width * k)), max(1, int(one.height * k))), Image.LANCZOS)


def centered(img, size):
    """`img` in the middle of a transparent square canvas."""
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.alpha_composite(img, ((size - img.width) // 2, (size - img.height) // 2))
    return canvas
