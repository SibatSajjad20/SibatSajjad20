#!/usr/bin/env python3
"""Render assets/guestbook.svg (1200x230) from data/guestbook.json. Pure stdlib."""
import html, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, "data", "guestbook.json")
OUT_PATH = os.path.join(ROOT, "assets", "guestbook.svg")

ROMAN = ["I", "II", "III", "IV", "V"]


def truncate(text, max_len=86):
    text = " ".join(text.split())
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def render_guestbook(entries):
    w, h = 1200, 230
    recent = entries[-5:] if len(entries) > 5 else entries
    # Show newest first while keeping inaugural entry visible
    display = list(reversed(recent))

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
        "<style>",
        ".serif{font-family:Georgia, 'Palatino Linotype', 'Book Antiqua', Palatino, 'Times New Roman', serif}",
        ".mono{font-family:'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace}",
        "</style>",
        f'<rect width="{w}" height="{h}" fill="#131210"/>',
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" fill="none" stroke="#2A2622" stroke-width="1"/>',
        f'<rect x="10" y="10" width="{w-20}" height="{h-20}" fill="none" stroke="#3A332A" stroke-width="0.75"/>',
        '<path d="M6 10H14M10 6V14" stroke="#8F774B" stroke-width="0.75"/>',
        f'<path d="M{w-14} 10H{w-6}M{w-10} 6V14" stroke="#8F774B" stroke-width="0.75"/>',
        f'<path d="M6 {h-10}H14M10 {h-14}V{h-6}" stroke="#8F774B" stroke-width="0.75"/>',
        f'<path d="M{w-14} {h-10}H{w-6}M{w-10} {h-14}V{h-6}" stroke="#8F774B" stroke-width="0.75"/>',
        '<text class="serif" x="52" y="40" font-size="11.5" letter-spacing="3.5" fill="#C8A96E">ARCHIVAL GUESTBOOK</text>',
        f'<text class="mono" x="1148" y="40" font-size="10" letter-spacing="1.5" fill="#635C54" text-anchor="end">VISITOR LEDGER &#183; {len(entries)} ENGRAVED</text>',
        '<line x1="52" y1="53" x2="1148" y2="53" stroke="#2A2622" stroke-width="0.75"/>',
    ]

    row_y0 = 78
    row_step = 30
    for idx in range(5):
        ry = row_y0 + idx * row_step
        line_y = ry + 10
        parts.append(f'<text class="mono" x="52" y="{ry}" font-size="10" letter-spacing="1.4" fill="#8F774B">{ROMAN[idx]}.</text>')
        if idx < len(display):
            e = display[idx]
            handle = "@" + str(e.get("handle", "visitor")).lstrip("@")
            date_str = str(e.get("date", ""))[:10]
            note = truncate(str(e.get("note", "")), 84)
            parts.append(f'<text class="mono" x="88" y="{ry}" font-size="10.5" fill="#C8A96E">{html.escape(handle)}</text>')
            parts.append(f'<text class="serif" x="268" y="{ry}" font-size="13" font-style="italic" fill="#F2EDE4">&#8220;{html.escape(note)}&#8221;</text>')
            parts.append(f'<text class="mono" x="1148" y="{ry}" font-size="9.5" letter-spacing="1.2" fill="#635C54" text-anchor="end">{html.escape(date_str)}</text>')
        else:
            parts.append(f'<text class="serif" x="88" y="{ry}" font-size="12" font-style="italic" fill="#3A332A">Awaiting signature &#8212; click Sign the Ledger below to engrave your note</text>')
            parts.append(f'<text class="mono" x="1148" y="{ry}" font-size="9.5" fill="#2A2622" text-anchor="end">&#8212;&#8212;&#8212;&#8212;-&#8212;&#8212;-&#8212;&#8212;</text>')
        if idx < 4:
            parts.append(f'<line x1="52" y1="{line_y}" x2="1148" y2="{line_y}" stroke="#201D1A" stroke-width="0.75"/>')

    parts.append("</svg>")
    return "".join(parts)


def main():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        entries = json.load(f)
    svg = render_guestbook(entries)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Wrote {OUT_PATH} ({len(svg)} bytes, {len(entries)} entries)")


if __name__ == "__main__":
    main()
