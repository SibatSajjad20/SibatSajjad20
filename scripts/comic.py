"""GitSkins comic-issue style cover + project panels."""
import base64
import math
import os
from xml.sax.saxutils import escape
from fonts import faces

HERE = os.path.dirname(os.path.abspath(__file__))
INK = "#14110F"
YELLOW = "#FFD23F"
CREAM = "#FFF7E6"
PINK = "#FF4F79"
BLUE = "#2EC4F1"


def pfp_data_uri():
    with open(os.path.join(HERE, "pfp_comic.png"), "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode("ascii")


def star_points(cx, cy, r_out, r_in, n=14, rot=-90, jitter=None):
    pts = []
    for i in range(n * 2):
        ang = math.radians(rot + i * 180 / n)
        r = r_out if i % 2 == 0 else r_in
        if jitter and i % 2 == 0:
            r *= jitter[i // 2 % len(jitter)]
        pts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
    return " ".join(pts)


def sunburst(cx, cy, radius, rays, color):
    out = []
    step = 360 / rays
    for i in range(0, rays, 2):
        a0 = math.radians(i * step)
        a1 = math.radians((i + 1) * step)
        x0, y0 = cx + radius * math.cos(a0), cy + radius * math.sin(a0)
        x1, y1 = cx + radius * math.cos(a1), cy + radius * math.sin(a1)
        out.append(f'<path d="M{cx:.1f},{cy:.1f} L{x0:.1f},{y0:.1f} A{radius},{radius} 0 0 1 {x1:.1f},{y1:.1f} Z" fill="{color}"/>')
    return "".join(out)


def cover_svg(commits):
    W, H = 1000, 420
    n = f"{commits:,}"
    p = []
    p.append(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Comic cover: @sibatsajjad20 presents Sibat Sajjad, Issue #01, 2026 edition. Building AI systems that survive production, not just demos. {n} contributions in the last year.">')
    p.append("<title>Sibat Sajjad \u2014 Issue #01</title>")
    p.append(f"<style>{faces('bangers', 'archivo')}</style>")
    p.append("<defs>")
    p.append(f'<pattern id="ht" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="2.2" cy="2.2" r="1.35" fill="#E9C9A0"/><circle cx="6.7" cy="6.7" r="1.35" fill="#E9C9A0"/></pattern>')
    p.append(f'<pattern id="htd" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.1" fill="#14110F" opacity="0.28"/></pattern>')
    p.append('<clipPath id="card"><rect x="10" y="10" width="980" height="400" rx="16"/></clipPath>')
    p.append('<clipPath id="portrait"><rect x="676" y="172" width="236" height="226"/></clipPath>')
    p.append('<clipPath id="frame"><rect x="652" y="150" width="284" height="248"/></clipPath>')
    p.append("</defs>")
    # outer ink
    p.append(f'<rect width="{W}" height="{H}" rx="22" fill="{INK}"/>')
    p.append('<g clip-path="url(#card)">')
    # body
    p.append(f'<rect x="10" y="128" width="980" height="282" fill="{CREAM}"/>')
    p.append('<rect x="10" y="128" width="980" height="282" fill="url(#ht)"/>')
    # header
    p.append(f'<rect x="10" y="10" width="980" height="118" fill="{YELLOW}"/>')
    p.append(f'<rect x="10" y="124" width="980" height="6" fill="{INK}"/>')
    p.append("</g>")

    # header text
    p.append(f'<text x="46" y="40" font-family="ComicLabel, Archivo Black, sans-serif" font-size="19" letter-spacing="2.5" fill="{INK}">@SIBATSAJJAD20 PRESENTS</text>')
    title = "SIBAT SAJJAD"
    p.append('<g transform="translate(44 0) skewX(-8)">')
    p.append(f'<text x="7" y="121" font-family="ComicDisplay, Bangers, Impact, sans-serif" font-size="84" letter-spacing="3" fill="{INK}">{title}</text>')
    p.append(f'<text x="0" y="114" font-family="ComicDisplay, Bangers, Impact, sans-serif" font-size="84" letter-spacing="3" fill="#FFFFFF" stroke="{INK}" stroke-width="4" paint-order="stroke" stroke-linejoin="round">{title}</text>')
    p.append("</g>")

    # issue badge
    p.append(f'<rect x="846" y="30" width="124" height="82" fill="{INK}"/>')
    p.append(f'<rect x="840" y="24" width="124" height="82" fill="#FFFFFF" stroke="{INK}" stroke-width="4"/>')
    p.append(f'<text x="902" y="50" text-anchor="middle" font-family="ComicLabel, Archivo Black, sans-serif" font-size="17" letter-spacing="3" fill="{INK}">ISSUE</text>')
    p.append(f'<text x="902" y="84" text-anchor="middle" font-family="ComicDisplay, Bangers, Impact, sans-serif" font-size="40" fill="{PINK}" stroke="{INK}" stroke-width="1.5" paint-order="stroke">#01</text>')
    p.append(f'<text x="902" y="100" text-anchor="middle" font-family="ComicLabel, Archivo Black, sans-serif" font-size="10" letter-spacing="1.5" fill="{INK}">2026 EDITION</text>')

    # portrait frame with sunburst
    fx, fy, fw, fh = 652, 150, 284, 248
    p.append(f'<rect x="{fx+8}" y="{fy+8}" width="{fw}" height="{fh}" fill="{INK}"/>')
    p.append(f'<g clip-path="url(#frame)"><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" fill="#FFFFFF"/>')
    p.append(sunburst(fx + fw / 2, fy + fh / 2 + 10, 420, 36, BLUE))
    p.append("</g>")
    p.append(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" fill="none" stroke="{INK}" stroke-width="5"/>')
    # inner portrait
    p.append(f'<g clip-path="url(#portrait)"><image xlink:href="{pfp_data_uri()}" href="{pfp_data_uri()}" x="684" y="170" width="220" height="277" preserveAspectRatio="xMidYMin slice" style="image-rendering:pixelated"/></g>')
    p.append('<rect x="676" y="172" width="236" height="226" fill="url(#htd)"/>')
    p.append(f'<rect x="676" y="172" width="236" height="226" fill="none" stroke="{INK}" stroke-width="5"/>')

    # speech bubble
    bx, by, bw, bh = 44, 156, 540, 122
    tail = f"M{bx+bw-150},{by+bh-30} L{bx+bw+34},{by+bh-8} L{bx+bw-150},{by+bh-4} Z"
    p.append(f'<path d="{tail}" fill="{INK}" transform="translate(5 6)"/>')
    p.append(f'<rect x="{bx+6}" y="{by+7}" width="{bw}" height="{bh}" rx="{bh/2}" fill="{INK}"/>')
    p.append(f'<path d="{tail}" fill="#FFFFFF" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    p.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="{bh/2}" fill="#FFFFFF" stroke="{INK}" stroke-width="5"/>')
    # cover tail base seam
    p.append(f'<path d="M{bx+bw-146},{by+bh-26} L{bx+bw-146},{by+bh-8}" stroke="#FFFFFF" stroke-width="8"/>')
    p.append(f'<text x="{bx+bw/2}" y="{by+50}" text-anchor="middle" font-family="ComicLabel, Archivo Black, sans-serif" font-size="21" fill="{INK}">BUILDING AI SYSTEMS THAT SURVIVE</text>')
    p.append(f'<text x="{bx+bw/2}" y="{by+84}" text-anchor="middle" font-family="ComicLabel, Archivo Black, sans-serif" font-size="21" fill="{INK}">PRODUCTION \u2014 NOT JUST DEMOS.</text>')

    # starburst
    sx, sy = 128, 346
    pts = star_points(sx, sy, 66, 49, n=12, jitter=[1.0, 0.92, 1.05, 0.95, 1.0, 0.9, 1.04])
    p.append(f'<polygon points="{pts}" fill="{INK}" transform="translate(6 7)"/>')
    p.append(f'<polygon points="{pts}" fill="{PINK}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    p.append(f'<text x="{sx}" y="{sy-2}" text-anchor="middle" font-family="ComicDisplay, Bangers, Impact, sans-serif" font-size="34" fill="#FFFFFF" stroke="{INK}" stroke-width="2" paint-order="stroke">\u2605 {n}+</text>')
    p.append(f'<text x="{sx}" y="{sy+30}" text-anchor="middle" font-family="ComicDisplay, Bangers, Impact, sans-serif" font-size="30" fill="{YELLOW}" stroke="{INK}" stroke-width="2" paint-order="stroke">COMMITS!</text>')

    # small stamp
    p.append(f'<g transform="rotate(-7 440 352)">')
    p.append(f'<rect x="346" y="330" width="184" height="44" fill="{INK}" transform="translate(5 5)"/>')
    p.append(f'<rect x="346" y="330" width="184" height="44" fill="{YELLOW}" stroke="{INK}" stroke-width="4"/>')
    p.append(f'<text x="438" y="360" text-anchor="middle" font-family="ComicLabel, Archivo Black, sans-serif" font-size="18" letter-spacing="1" fill="{INK}">AI TEAM LEAD</text>')
    p.append("</g>")

    # card border
    p.append(f'<rect x="10" y="10" width="980" height="400" rx="16" fill="none" stroke="{INK}" stroke-width="6"/>')
    p.append("</svg>")
    return "\n".join(p)


PANELS = [
    dict(file="panel-oneworklane.svg", num="01", title="ONEWORKLANE", hook="Voice AI ops &amp; real-time extraction", sub="Reamarc.io \u00b7 production voice agents", accent=PINK, bg="#FFF7E6"),
    dict(file="panel-orion.svg", num="02", title="ORION ONE", hook="Multi-agent orchestration &amp; AI workspace", sub="Cinematic scroll engine \u00b7 agent workflows", accent=BLUE, bg="#FFF7E6"),
    dict(file="panel-propertyerp.svg", num="03", title="PROPERTY ERP", hook="Full-stack property &amp; ledger suite", sub="Bookings \u00b7 imports \u00b7 approvals \u00b7 billing", accent="#FFD23F", bg="#FFF7E6"),
    dict(file="panel-leadai.svg", num="04", title="LEADAI", hook="4-stage autonomous lead qualification", sub="Python \u00b7 scoring \u00b7 enrichment \u00b7 routing", accent="#7BE08A", bg="#FFF7E6"),
]


def panel_svg(pn):
    W, H = 490, 210
    p = []
    p.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Chapter {pn["num"]}: {pn["title"]}. {pn["hook"].replace("&amp;", "and")}">')
    p.append(f"<style>{faces('bangers', 'archivo')}</style>")
    p.append(f'<defs><pattern id="ht" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="2.2" cy="2.2" r="1.3" fill="#E9C9A0"/><circle cx="6.7" cy="6.7" r="1.3" fill="#E9C9A0"/></pattern>')
    p.append(f'<clipPath id="c"><rect x="8" y="8" width="{W-22}" height="{H-22}"/></clipPath></defs>')
    p.append(f'<rect x="16" y="16" width="{W-22}" height="{H-22}" fill="{INK}"/>')
    p.append('<g clip-path="url(#c)">')
    p.append(f'<rect x="8" y="8" width="{W-22}" height="{H-22}" fill="{CREAM}"/>')
    p.append(f'<rect x="8" y="8" width="{W-22}" height="{H-22}" fill="url(#ht)"/>')
    # accent corner burst
    p.append(f'<g clip-path="url(#c)">{sunburst(W-30, 16, 150, 24, pn["accent"])}</g>')
    p.append(f'<rect x="8" y="8" width="14" height="{H-22}" fill="{pn["accent"]}"/>')
    p.append(f'<rect x="22" y="8" width="4" height="{H-22}" fill="{INK}"/>')
    p.append("</g>")
    p.append(f'<rect x="8" y="8" width="{W-22}" height="{H-22}" fill="none" stroke="{INK}" stroke-width="5"/>')
    # chapter tag
    p.append(f'<rect x="40" y="26" width="128" height="30" fill="{INK}"/>')
    p.append(f'<text x="104" y="48" text-anchor="middle" font-family="ComicLabel, Archivo Black, sans-serif" font-size="15" letter-spacing="1.5" fill="#FFFFFF">CHAPTER {pn["num"]}</text>')
    # title
    p.append(f'<text x="44" y="114" font-family="ComicDisplay, Bangers, Impact, sans-serif" font-size="52" letter-spacing="2" fill="{INK}">{pn["title"]}</text>')
    p.append(f'<text x="40" y="110" font-family="ComicDisplay, Bangers, Impact, sans-serif" font-size="52" letter-spacing="2" fill="#FFFFFF" stroke="{INK}" stroke-width="3" paint-order="stroke" stroke-linejoin="round">{pn["title"]}</text>')
    # hook
    p.append(f'<text x="42" y="146" font-family="ComicLabel, Archivo Black, sans-serif" font-size="15" fill="#3A2E2A">{pn["hook"]}</text>')
    p.append(f'<text x="42" y="170" font-family="ComicLabel, Archivo Black, sans-serif" font-size="12" fill="#7A6258">{pn["sub"]}</text>')
    # open tag
    # top-right, clear of the hook and subtitle lines
    p.append(f'<rect x="{W-128}" y="30" width="92" height="34" fill="{INK}" transform="translate(4 4)"/>')
    p.append(f'<rect x="{W-132}" y="26" width="92" height="34" fill="{YELLOW}" stroke="{INK}" stroke-width="4"/>')
    p.append(f'<text x="{W-86}" y="49" text-anchor="middle" font-family="ComicLabel, Archivo Black, sans-serif" font-size="16" fill="{INK}">OPEN \u2197</text>')
    p.append("</svg>")
    return "\n".join(p)
