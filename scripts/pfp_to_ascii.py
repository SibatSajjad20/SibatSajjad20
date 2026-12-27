#!/usr/bin/env python3
"""Turn Sibat's pixel-art PFP into a colored ASCII portrait.

The previous portrait inverted luminance (black hair became bright '@') and
cropped the right shoulder. This version:

1. Flood-fills the flat purple backdrop from the border, then also drops
   enclosed purple pockets (inside the glasses arm) and purple edge fringe,
   without eating black hair or the black hoodie.
2. Keeps the full frame from just above the hair to the bottom edge, so both
   shoulders and the whole head stay in.
3. Samples a 50 x 37 grid. Monospace cells are about 9 x 19 px (ratio ~2.1),
   so 37 rows preserves the portrait aspect ratio. Fewer rows would squash him.
4. Colors each cell with the median foreground color of the PFP. Near-black
   hair and hoodie are lifted slightly on the dark theme so they stay visible
   on #0D1117, while remaining darker than the skin. A classic ASCII glyph
   (# % : * @) is drawn on each cell so the portrait still reads as terminal
   ASCII, and the cell fill keeps the shapes solid enough to recognize.

Writes scripts/ascii_pfp.txt and scripts/ascii_pfp_colors.json.
The profile updater only reads those files.

Usage: python3 scripts/pfp_to_ascii.py [pfp.jpg]
"""
import json
import os
import sys
from collections import deque

COLS, ROWS = 50, 37
BG = (108, 67, 111)


def background_mask(im):
    import numpy as np

    h, w, _ = im.shape
    similar = np.abs(im.astype(int) - np.array(BG)).sum(2) < 85
    bg = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if similar[y, x] and not bg[y, x]:
                bg[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if similar[y, x] and not bg[y, x]:
                bg[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and similar[ny, nx] and not bg[ny, nx]:
                bg[ny, nx] = True
                q.append((ny, nx))
    r = im[:, :, 0].astype(int)
    g = im[:, :, 1].astype(int)
    b = im[:, :, 2].astype(int)
    # Purple fringe and purple trapped inside the glasses arm. Hair highlights
    # are neutral gray, and skin is warm (r well above b), so neither matches.
    purple = (b > g + 12) & (b > r - 20) & (r > 40) & (g < 130) & (b > 50)
    return bg | purple


def _hex(rgb):
    return "#%02X%02X%02X" % tuple(int(max(0, min(255, v))) for v in rgb)


def _lift(rgb, theme):
    import numpy as np

    r, g, b = [float(x) for x in rgb]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if theme == "dark" and lum < 48:
        t = (48 - lum) / 48
        target = np.array([70.0, 80.0, 96.0])
        base = np.array([r, g, b])
        out = base * (1 - 0.55 * t) + target * (0.55 * t)
        out = out * 0.85 + base * 0.15
        return tuple(int(max(0, min(255, v))) for v in out)
    return (int(r), int(g), int(b))


def _glyph(lum, std):
    if lum > 170:
        return "@"
    if lum > 115:
        return "#"
    if std > 14:
        return "%"
    if lum > 60:
        return ":"
    return "*"


def generate(path):
    from PIL import Image
    import numpy as np

    im = np.asarray(Image.open(path).convert("RGB")).astype(np.int16)
    bg = background_mask(im)
    ys = np.where((~bg).any(1))[0]
    y0 = max(0, int(ys[0]) - 6)
    crop = im[y0:]
    bgc = bg[y0:]
    ch, cw = crop.shape[:2]

    chars = []
    tiles = {"dark": [], "light": []}
    glyphs = {"dark": [], "light": []}
    for j in range(ROWS):
        ya = int(j * ch / ROWS)
        yb = max(ya + 1, int((j + 1) * ch / ROWS))
        line = []
        trow = {"dark": [], "light": []}
        grow = {"dark": [], "light": []}
        for i in range(COLS):
            xa = int(i * cw / COLS)
            xb = max(xa + 1, int((i + 1) * cw / COLS))
            m = bgc[ya:yb, xa:xb]
            fg = ~m
            if float(m.mean()) > 0.55 or not fg.any():
                line.append(" ")
                for theme in ("dark", "light"):
                    trow[theme].append(None)
                    grow[theme].append(None)
                continue
            pix = crop[ya:yb, xa:xb][fg].astype(float)
            col = np.median(pix, axis=0)
            lumv = 0.299 * pix[:, 0] + 0.587 * pix[:, 1] + 0.114 * pix[:, 2]
            lum = float(np.median(lumv))
            std = float(lumv.std())
            line.append(_glyph(lum, std))
            for theme in ("dark", "light"):
                tile = _lift(col, theme)
                tlum = 0.299 * tile[0] + 0.587 * tile[1] + 0.114 * tile[2]
                if tlum > 105:
                    gc = (int(tile[0] * 0.50), int(tile[1] * 0.48), int(tile[2] * 0.46))
                else:
                    gc = (min(255, int(tile[0] + 48)), min(255, int(tile[1] + 50)), min(255, int(tile[2] + 56)))
                trow[theme].append(_hex(tile))
                grow[theme].append(_hex(gc))
        chars.append("".join(line))
        for theme in ("dark", "light"):
            tiles[theme].append(trow[theme])
            glyphs[theme].append(grow[theme])
    return chars, {"tile": tiles, "glyph": glyphs}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "src", "pfp.jpg")
    chars, colors = generate(src)
    with open(os.path.join(here, "ascii_pfp.txt"), "w") as fh:
        fh.write("\n".join(chars) + "\n")
    with open(os.path.join(here, "ascii_pfp_colors.json"), "w") as fh:
        json.dump(colors, fh)
        fh.write("\n")
    sys.stdout.write("\n".join(chars) + "\n")


if __name__ == "__main__":
    main()
