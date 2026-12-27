"""Embedded webfonts (subset, base64) so SVGs render identically everywhere, including GitHub's image proxy."""
import base64
import os

HERE = os.path.dirname(os.path.abspath(__file__))

FAMILY = {
    "vt323": "StudioTerm",
    "bangers": "ComicDisplay",
    "archivo": "ComicLabel",
    "jbmono": "NeoMono",
}


def font_face(name):
    path = os.path.join(HERE, "fonts", f"{name}.woff")
    with open(path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode("ascii")
    return (
        f"@font-face{{font-family:'{FAMILY[name]}';"
        f"src:url(data:font/woff;base64,{b64}) format('woff');}}"
    )


def faces(*names):
    return "".join(font_face(n) for n in names)
