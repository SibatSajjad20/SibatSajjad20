"""Terminal project section for Sibat Sajjad's profile README.

Draws, in the neofetch card's palette and embedded JetBrains Mono:
  assets/projects-head-{dark,light}.svg     typed prompt: sibat@reamarc:~$ ls -l ~/projects
  assets/project-<slug>-{dark,light}.svg    one terminal-window card per project
  recent commits appended to the neofetch card (no second prompt)

Pure stdlib. Animations are CSS inside the SVG, and every animated element
has its final visible state as its base value, so nothing stays hidden if
animation does not run.
"""
from xml.sax.saxutils import escape

from fonts import faces

THEMES = {
    "dark": dict(bg="#0D1117", panel="#0D1117", bar="#161B22", border="#30363D", head="#F0F6FC",
                 key="#E89B54", val="#79C0FF", dot="#484F58", green="#3FB950", red="#F85149",
                 text="#C9D1D9", muted="#8B949E", rule="#8B949E", chip="#161B22"),
    "light": dict(bg="#F6F8FA", panel="#FFFFFF", bar="#EFF2F5", border="#D0D7DE", head="#1F2328",
                  key="#BC4C00", val="#0969DA", dot="#AFB8C1", green="#1A7F37", red="#CF222E",
                  text="#24292F", muted="#57606A", rule="#57606A", chip="#F6F8FA"),
}

FS = 15
CW = FS * 0.6

PROJECTS = [
    dict(slug="oneworklane", idx="01", name="OneWorklane", repo="reamarc-app", path="~/reamarc-app",
         desc=["Ops workspace with voice-to-task extraction,", "attendance, CRM and evaluations"],
         stack=["React", "FastAPI", "MongoDB", "Expo"],
         url="https://oneworklane.com"),
    dict(slug="orion", idx="02", name="Orion One", repo="OrionOne", path="~/OrionOne",
         desc=["Scroll-driven cinematic site for a luxury", "lakefront development, with 3D scenes"],
         stack=["Next.js", "GSAP", "Lenis", "Three.js"],
         url="https://github.com/SibatSajjad20/OrionOne"),
    dict(slug="propertyerp", idx="03", name="Property ERP", repo="propertyERP", path="~/propertyERP",
         desc=["Property and inventory ledger: bookings,", "sales, installments, billing and reports"],
         stack=["Next.js", "Postgres", "Drizzle"],
         url="https://property-erp-zeta.vercel.app"),
    dict(slug="leadai", idx="04", name="LeadAI", repo="LeadAI-AI-Qualified-LeadGen-Mini-App", path="~/LeadAI",
         desc=["Lead qualification: dedupe, enrich and", "score leads, then draft AI outreach"],
         stack=["Next.js", "FastAPI", "Supabase"],
         url="https://github.com/SibatSajjad20/LeadAI-AI-Qualified-LeadGen-Mini-App"),
]

REPO_DOT = {
    "reamarc-app": "key",
    "OrionOne": "val",
    "propertyERP": "green",
    "LeadAI-AI-Qualified-LeadGen-Mini-App": "muted",
}


def style():
    return (
        "<style>" + faces("jbmono") +
        "text{font-family:'NeoMono','JetBrains Mono',ui-monospace,monospace;font-size:15px;"
        "font-variant-ligatures:none;font-feature-settings:'liga' 0,'calt' 0}"
        "</style>"
    )


def t(x, y, text, fill, weight=None, anchor=None, size=None, extra=""):
    a = f' font-weight="{weight}"' if weight else ""
    if anchor:
        a += f' text-anchor="{anchor}"'
    if size:
        a += f' style="font-size:{size}px"'
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}"{a}{extra} '
            f'xml:space="preserve">{escape(text)}</text>')


def blink(x, y, th, w=9, h=17):
    return (
        f'<rect class="cursor" x="{x:.1f}" y="{y - FS + 2:.1f}" width="{w}" height="{h}" fill="{th["key"]}"/>'
    )


CURSOR_CSS = (
    "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
    ".cursor{animation:blink 1.06s steps(1,end) infinite}"
)


def header_svg(theme, count=4):
    th = THEMES[theme]
    W, H = 1100, 64
    y = 40
    cmd = "ls -l ~/projects"
    cmd_x = 30 + (len("sibat@reamarc") + len(":~$ ")) * CW
    cmd_w = len(cmd) * CW
    full = cmd_w + 4
    steps = len(cmd)
    css = (
        CURSOR_CSS +
        f"@keyframes type{{from{{width:0px}}to{{width:{full:.1f}px}}}}"
        f"#typecmd{{width:{full:.1f}px;animation:type 1.1s steps({steps},end) 0.25s both}}"
        # cursor follows the typing edge, then stays at the end and blinks
        f"@keyframes follow{{from{{transform:translateX({-full:.1f}px)}}to{{transform:translateX(0px)}}}}"
        f".cursor{{animation:follow 1.1s steps({steps},end) 0.25s both,blink 1.06s steps(1,end) 1.35s infinite}}"
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="sibat@reamarc:~$ {escape(cmd)}">',
        "<title>sibat@reamarc:~$ " + escape(cmd) + "</title>",
        "<style>" + faces("jbmono") +
        "text{font-family:'NeoMono','JetBrains Mono',ui-monospace,monospace;font-size:15px;"
        "font-variant-ligatures:none}" + css + "</style>",
        f'<clipPath id="typeclip"><rect id="typecmd" x="{cmd_x:.1f}" y="{y - FS:.1f}" width="{full:.1f}" height="{FS * 1.6:.1f}"/></clipPath>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{th["bg"]}" stroke="{th["border"]}" stroke-width="2"/>',
        t(30, y, "sibat@reamarc", th["green"], "700"),
        t(30 + len("sibat@reamarc") * CW, y, ":~$ ", th["muted"]),
        f'<g clip-path="url(#typeclip)">{t(cmd_x, y, cmd, th["head"], "600")}</g>',
        blink(cmd_x + cmd_w + 3, y, th),
        t(W - 30, y, f"{count} projects", th["muted"], anchor="end"),
        "</svg>",
    ]
    return "\n".join(parts)


CARD_W, CARD_H = 542, 276
# Transparent padding on the inner sides so two 50% images meet with no HTML gap,
# while the card drawings stay 542 wide. Half of the 1100-wide header is 550,
# so 8 units of inner padding gives a 16-unit gap between neighbouring cards.
PAD_X = 8
PAD_Y = 4
LEFT_SLUGS = {"oneworklane", "propertyerp"}
TOP_SLUGS = {"oneworklane", "orion"}


def _sparkline(th, weeks, idx):
    parts = []
    label = "16 wk"
    parts.append(t(24, 256, label, th["muted"], size=12))
    # breathing room between the label and the first bar
    bx0 = 24 + len(label) * 12 * 0.6 + 26
    bx1 = CARD_W - 24
    n = len(weeks)
    gap = 4
    bw = (bx1 - bx0 - gap * (n - 1)) / n
    mx = max(weeks) or 1
    base = 258
    maxh = 30
    delay = 0.35 + 0.12 * idx
    css = []
    for i, v in enumerate(weeks):
        x = bx0 + i * (bw + gap)
        h = 3 if v == 0 else max(5, maxh * v / mx)
        col = th["dot"] if v == 0 else th["val"]
        op = "" if v == 0 else f' fill-opacity="{0.45 + 0.55 * v / mx:.2f}"'
        cls = f"b{i}"
        css.append(
            f"@keyframes g{i}{{from{{transform:scaleY({3 / h:.3f})}}to{{transform:scaleY(1)}}}}"
            f".{cls}{{transform-box:fill-box;transform-origin:center bottom;"
            f"animation:g{i} 0.55s cubic-bezier(.2,.8,.2,1) {delay + i * 0.035:.2f}s both}}"
        )
        parts.append(
            f'<rect class="{cls}" x="{x:.1f}" y="{base - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="1.5" fill="{col}"{op}/>'
        )
    return parts, "".join(css)


def _language_bar(th, langs):
    """Honest replacement for an empty sparkline: language split from repo bytes.
    Legend is a readable row of its own, left aligned, clear of the last-commit line."""
    parts = []
    items = [(k, float(v)) for k, v in langs if float(v) > 0]
    total = sum(v for _, v in items) or 1
    items.sort(key=lambda kv: -kv[1])
    shown = [kv for kv in items if 100 * kv[1] / total >= 1]
    if not shown:
        shown = items[:2]
    colors = [th["val"], th["key"], th["green"], th["dot"]]
    segs_meta = []
    for i, (name, val) in enumerate(shown):
        segs_meta.append((name, 100 * val / total, colors[i % len(colors)]))

    # legend row
    lx = 24
    legend_y = 238
    legend_bits = []
    for name, pct, col in segs_meta[:3]:
        parts.append(f'<rect x="{lx:.1f}" y="{legend_y - 9:.1f}" width="9" height="9" rx="2" fill="{col}"/>')
        label = f"{name} {pct:.0f}%"
        parts.append(t(lx + 14, legend_y, label, th["text"], size=13))
        lx += 14 + len(label) * 13 * 0.6 + 18
        legend_bits.append(label)
    legend = "  ".join(legend_bits)

    label = "languages"
    parts.append(t(24, 262, label, th["muted"], size=12))
    bx0 = 24 + len(label) * 12 * 0.6 + 26
    bx1 = CARD_W - 24
    bar_y = 254
    bar_h = 10
    css = (
        "@keyframes fillbar{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
        ".langbar{transform-box:fill-box;transform-origin:left center;animation:fillbar 0.8s cubic-bezier(.2,.8,.2,1) 0.6s both}"
    )
    x = bx0
    width = bx1 - bx0
    parts.append('<g class="langbar">')
    parts.append(f'<clipPath id="langclip"><rect x="{bx0:.1f}" y="{bar_y}" width="{width:.1f}" height="{bar_h}" rx="5"/></clipPath>')
    parts.append('<g clip-path="url(#langclip)">')
    for name, pct, col in segs_meta:
        w = width * pct / 100
        parts.append(f'<rect x="{x:.1f}" y="{bar_y}" width="{max(w, 0):.1f}" height="{bar_h}" fill="{col}"/>')
        x += w
    parts.append("</g></g>")
    return parts, css, legend


def card_svg(theme, p, data):
    """data: langs [(name, pct)], last (display date), weeks [16 ints]."""
    th = THEMES[theme]
    W, H = CARD_W, CARD_H
    weeks = list(data.get("weeks") or [0] * 16)
    langs = data.get("langs") or []
    last = data.get("last") or ""
    lang_names = [n for n, pct in langs if float(pct) >= 5][:2]
    if not lang_names and langs:
        lang_names = [langs[0][0]]
    lang = " \u00b7 ".join(lang_names)

    body = []
    anim_css = ""
    if sum(weeks) > 0:
        spark, anim_css = _sparkline(th, weeks, int(p["idx"]))
        body.extend(spark)
        chart_note = "weekly commits over the last 16 weeks"
    else:
        lang_parts, anim_css, legend = _language_bar(th, langs)
        body.extend(lang_parts)
        chart_note = "language split: " + legend

    pad_l = 0 if p["slug"] in LEFT_SLUGS else PAD_X
    pad_r = PAD_X if p["slug"] in LEFT_SLUGS else 0
    pad_t = 0 if p["slug"] in TOP_SLUGS else PAD_Y
    pad_b = PAD_Y if p["slug"] in TOP_SLUGS else 0
    SW, SH = W + pad_l + pad_r, H + pad_t + pad_b
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SW}" height="{SH}" viewBox="0 0 {SW} {SH}" role="img" '
        f'aria-label="{escape(p["name"])}: {escape(" ".join(p["desc"]))}. Last commit {escape(last)}. {escape(chart_note)}.">',
        "<title>" + escape(p["name"]) + "</title>",
        "<style>" + faces("jbmono") +
        "text{font-family:'NeoMono','JetBrains Mono',ui-monospace,monospace;font-size:15px;"
        "font-variant-ligatures:none}" + anim_css + "</style>",
        f'<g transform="translate({pad_l} {pad_t})">',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{th["panel"]}" stroke="{th["border"]}" stroke-width="2"/>',
        f'<path d="M1 13 a12 12 0 0 1 12 -12 h{W - 26} a12 12 0 0 1 12 12 v23 h-{W - 2} z" fill="{th["bar"]}"/>',
        f'<line x1="1" y1="36" x2="{W - 1}" y2="36" stroke="{th["border"]}" stroke-width="1"/>',
    ]
    for i, col in enumerate((th["red"], th["key"], th["green"])):
        parts.append(f'<circle cx="{22 + i * 18}" cy="18.5" r="5.5" fill="{col}"/>')
    parts.append(t(W / 2, 23.5, p["path"], th["muted"], anchor="middle", size=13))

    parts.append(t(24, 76, p["idx"], th["key"], "700", size=14))
    parts.append(t(24 + 3 * CW + 12, 78, p["name"], th["head"], "700", size=22))
    parts.append(t(W - 24, 76, "open \u2197", th["val"], "600", anchor="end", size=14))

    parts.append(t(24, 110, p["desc"][0], th["text"], size=14.5))
    parts.append(t(24, 132, p["desc"][1], th["text"], size=14.5))

    cx = 24
    for s in p["stack"]:
        w = len(s) * 13 * 0.6 + 18
        parts.append(f'<rect x="{cx:.1f}" y="150" width="{w:.1f}" height="24" rx="6" fill="{th["chip"]}" stroke="{th["border"]}"/>')
        parts.append(t(cx + 9, 166.5, s, th["val"], size=13))
        cx += w + 8

    parts.append(f'<line x1="24" y1="192" x2="{W - 24}" y2="192" stroke="{th["border"]}" stroke-width="1"/>')

    parts.append(f'<circle cx="29" cy="214" r="5" fill="{th["key"]}"/>')
    parts.append(t(41, 219, lang, th["text"], size=13.5))
    if last:
        parts.append(t(W - 24, 219, "last commit " + last, th["muted"], anchor="end", size=13.5))

    parts.extend(body)
    parts.append("</g>")
    parts.append("</svg>")
    return "\n".join(parts)


def fit_subject(msg, max_chars):
    """One line. If it does not fit, cut at a word boundary and add an ellipsis."""
    msg = " ".join((msg or "").split())
    if len(msg) <= max_chars:
        return msg
    limit = max(1, max_chars - 3)
    cut = msg[:limit]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    cut = cut.rstrip(" ,:-.;/")
    if not cut:
        cut = msg[:limit].rstrip()
    return cut + "..."


def recent_commits_markup(theme, commits):
    """One line per commit in the lower-right of the neofetch card. No prompt.
    Size is close to the 15px stats text. Long subjects are truncated at a word
    boundary, and a clip keeps any unexpected length inside the column."""
    th = THEMES[theme]
    x = 514.0
    size = 14.5
    cw = size * 0.6
    right = 1064.0
    rows = []
    y = 438.0
    rows.append(t(x, y, "\u2500 ", th["rule"]))
    rows.append(t(x + 2 * CW, y, "Recent Commits", th["head"], "700"))
    label_end = x + (2 + len("Recent Commits") + 1) * CW
    dash_n = max(3, int((1070 - label_end) / CW))
    rows.append(t(label_end, y, "\u2500" * dash_n, th["rule"]))

    shown = list(commits or [])[:6]
    n = len(shown)
    first = 474.0
    # Last baseline stays at or above the portrait's last baseline (726).
    last_target = 714.0
    if n <= 1:
        step = 0
    else:
        step = (last_target - first) / (n - 1)
        # keep spacing comfortable rather than stretching a short list
        step = min(step, 48.0)
        step = max(step, 30.0)

    c0 = x + 16
    repo_x = c0 + 8.4 * cw
    msg_x = c0 + 21.0 * cw
    max_chars = max(8, int((right - msg_x) / cw))
    clip_id = "recentclip"
    rows.append(
        f'<clipPath id="{clip_id}"><rect x="{x:.1f}" y="{y + 8:.1f}" width="{right - x + 6:.1f}" height="{740 - (y + 8):.1f}"/></clipPath>'
    )
    rows.append(f'<g clip-path="url(#{clip_id})">')
    for i, c in enumerate(shown):
        yy = first + i * step
        repo = c.get("repo") or ""
        col = th[REPO_DOT.get(repo, "muted")]
        rows.append(f'<circle cx="{x + 5:.1f}" cy="{yy - 4.6:.1f}" r="3.6" fill="{col}"/>')
        rows.append(t(c0, yy, c.get("sha") or "", th["key"], size=size))
        repo_chars = max(1, int((msg_x - repo_x) / cw) - 1)
        repo_txt = repo if len(repo) <= repo_chars else repo[: max(1, repo_chars - 3)] + "..."
        rows.append(t(repo_x, yy, repo_txt, th["val"], size=size))
        rows.append(t(msg_x, yy, fit_subject(c.get("msg") or "", max_chars), th["text"], size=size))
    rows.append("</g>")
    return "\n".join(rows), max_chars


def attach_recent(neofetch_svg, theme, commits):
    markup, _ = recent_commits_markup(theme, commits)
    src = neofetch_svg.rstrip()
    if not src.endswith("</svg>"):
        raise RuntimeError("neofetch svg missing closing tag")
    return src[: -len("</svg>")] + "\n" + markup + "\n</svg>\n"
