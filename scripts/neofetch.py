"""ASCII neofetch terminal card, dark + light variants."""
import json
import os
from xml.sax.saxutils import escape
from fonts import faces

THEMES = {
    "dark": dict(bg="#0D1117", border="#30363D", art="#C9D1D9", head="#F0F6FC", rule="#8B949E",
                 key="#E89B54", val="#79C0FF", dot="#484F58", green="#3FB950", red="#F85149",
                 label="#8B949E", sep="#484F58"),
    "light": dict(bg="#F6F8FA", border="#D0D7DE", art="#24292F", head="#1F2328", rule="#57606A",
                  key="#BC4C00", val="#0969DA", dot="#AFB8C1", green="#1A7F37", red="#CF222E",
                  label="#57606A", sep="#D0D7DE"),
}

FS = 15
CW = FS * 0.6
LH = 19
WIDTH = 1100


def _t(x, y, text, fill, weight=None, anchor=None):
    extra = f' font-weight="{weight}"' if weight else ""
    if anchor:
        extra += f' text-anchor="{anchor}"'
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}"{extra} xml:space="preserve">{escape(text)}</text>')



def _art_colors(theme, rows):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ascii_pfp_colors.json")
    try:
        with open(path) as fh:
            data = json.load(fh)
    except Exception:
        return None, None
    tiles = (data.get("tile") or {}).get(theme)
    glyphs = (data.get("glyph") or {}).get(theme)
    if not glyphs or len(glyphs) != rows:
        return None, None
    if tiles is not None and len(tiles) != rows:
        tiles = None
    return tiles, glyphs


def neofetch_svg(theme, art_lines, stats):
    t = THEMES[theme]
    art_cols = max(len(l) for l in art_lines)
    rows = len(art_lines)

    info = []  # list of rows; each row is list of (text, color) pieces or None for blank
    def kv(key, value, key_color=None):
        return ("kv", key, value, key_color or t["key"])

    info.append(("head",))
    info.append(kv("Role", "AI Team Lead @ Reamarc.io"))
    info.append(kv("Focus", "Voice AI Agents, Autonomous Systems, Full-Stack"))
    info.append(kv("Education", "BS Computer Science @ FUSST (2025\u201329)"))
    info.append(kv("Location", "Islamabad, Pakistan (UTC+5)"))
    info.append(kv("IDE", "Cursor, Antigravity"))
    info.append(None)
    info.append(kv("Languages.Core", "TypeScript, Python, Java, JS"))
    info.append(kv("Stack.Systems", "Next.js, FastAPI, PostgreSQL, MongoDB"))
    info.append(kv("Languages.Human", "English, Urdu"))
    info.append(None)
    info.append(("section", "Contact"))
    info.append(kv("Portfolio", "sibat-portfolio.vercel.app"))
    info.append(kv("LinkedIn", "in/sibatsajjad"))
    info.append(kv("GitHub", "SibatSajjad20"))
    info.append(None)
    info.append(("section", "GitHub Stats"))
    info.append(("stats", 0))
    info.append(("stats", 1))
    info.append(("stats", 2))

    n_rows = max(rows, len(info))
    top = 30
    height = int(top + n_rows * LH + 18)

    art_x = 30
    info_x = art_x + art_cols * CW + 34
    right = WIDTH - 30
    info_cols = int(round((right - info_x) / CW))

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" '
        f'aria-label="sibat@reamarc neofetch: ASCII portrait of Sibat Sajjad beside role, focus, education, contact and GitHub stats">',
        "<title>sibat@reamarc</title>",
        f"<style>{faces('jbmono')}text{{font-family:'NeoMono', ui-monospace, 'JetBrains Mono', 'DejaVu Sans Mono', monospace;font-size:{FS}px}}</style>",
        f'<rect x="1" y="1" width="{WIDTH-2}" height="{height-2}" rx="14" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="2"/>',
    ]

    # vertically center art against info block
    art_off = (len(info) - rows) / 2 if len(info) > rows else 0
    tiles, glyphs = _art_colors(theme, rows)
    if tiles is not None:
        for i, line in enumerate(art_lines):
            row_top = top + (i + art_off) * LH
            k = 0
            n = max(len(line), len(tiles[i]))
            while k < n:
                col = tiles[i][k] if k < len(tiles[i]) else None
                m = k
                while m < n and (tiles[i][m] if m < len(tiles[i]) else None) == col:
                    m += 1
                if col:
                    parts.append(
                        f'<rect x="{art_x + k * CW:.1f}" y="{row_top:.1f}" '
                        f'width="{(m - k) * CW + 0.2:.2f}" height="{LH + 0.2:.2f}" fill="{col}"/>'
                    )
                k = m
    for i, line in enumerate(art_lines):
        y = top + (i + art_off) * LH + FS * 0.8
        if glyphs is None:
            parts.append(_t(art_x, y, line, t["art"]))
            continue
        row_colors = glyphs[i]
        k = 0
        n = len(line)
        while k < n:
            col = row_colors[k] if k < len(row_colors) else None
            m = k
            while m < n and (row_colors[m] if m < len(row_colors) else None) == col:
                m += 1
            chunk = line[k:m]
            if col and chunk.strip():
                parts.append(_t(art_x + k * CW, y, chunk, col))
            k = m

    for i, row in enumerate(info):
        y = top + i * LH + FS * 0.8
        if row is None:
            continue
        kind = row[0]
        if kind == "head":
            name = "sibat@reamarc"
            dash = "\u2500" * max(3, info_cols - len(name) - 1)
            parts.append(_t(info_x, y, name, t["head"], "700"))
            parts.append(_t(info_x + (len(name) + 1) * CW, y, dash, t["rule"]))
        elif kind == "section":
            label = row[1]
            prefix = "\u2500 "
            used = len(prefix) + len(label) + 1
            dash = "\u2500" * max(3, info_cols - used)
            parts.append(_t(info_x, y, prefix, t["rule"]))
            parts.append(_t(info_x + len(prefix) * CW, y, label, t["head"], "700"))
            parts.append(_t(info_x + (len(prefix) + len(label) + 1) * CW, y, dash, t["rule"]))
        elif kind == "kv":
            _, key, value, kc = row
            left = ". " + key + ":"
            # dots between left and value, value right aligned
            gap = info_cols - len(left) - len(value)
            dots = " " + "." * max(1, gap - 2) + " "
            parts.append(_t(info_x, y, left, kc, "600"))
            parts.append(_t(info_x + len(left) * CW, y, dots, t["dot"]))
            parts.append(_t(right, y, value, t["val"], anchor="end"))
        elif kind == "stats":
            if row[1] != 0:
                continue
            # three lines
            lines = [
                [("Repos:", "kv"), (f" {stats['repos']} Public", "val"), (" | ", "sep"), (f"Peak Day: {stats['peak']} commits", "val")],
                [("Commits (12m):", "kv"), (f" {stats['commits']:,}", "val"), (" | ", "sep"), ("Streak: ", "val"),
                 (f"{stats['streak']}d", "green"), (f" (Longest: {stats['longest']}d)", "val")],
                [("Top Split:", "kv"), (f" TypeScript {stats['ts']:.1f}%", "val"), (" \u00b7 ", "sep"), (f"Python {stats['py']:.1f}%", "val")],
            ]
            colors = {"kv": t["key"], "val": t["val"], "sep": t["sep"], "green": t["green"]}
            for j, pieces in enumerate(lines):
                yy = y + j * LH
                plain = "".join(p for p, _ in pieces)
                left = ". " + pieces[0][0]
                # label
                parts.append(_t(info_x, yy, left, t["key"], "600"))
                rest = plain[len(pieces[0][0]):]
                gap = info_cols - len(left) - len(rest)
                dots = " " + "." * max(1, gap - 2) + " "
                parts.append(_t(info_x + len(left) * CW, yy, dots, t["dot"]))
                # right aligned rest, piecewise colored, using end anchor on a single text with tspans
                spans = []
                first = True
                for p, c in pieces[1:]:
                    spans.append(f'<tspan fill="{colors[c]}"{" font-weight=\"600\"" if c == "kv" else ""}>{escape(p)}</tspan>')
                parts.append(f'<text x="{right:.1f}" y="{yy:.1f}" text-anchor="end" xml:space="preserve">{"".join(spans)}</text>')
    parts.append("</svg>")
    return "\n".join(parts), height
