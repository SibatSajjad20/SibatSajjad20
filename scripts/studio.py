"""Cozy pixel studio scene -> assets/pixel-studio.svg (GitSkins pixel-room style)."""
import math
from xml.sax.saxutils import escape
from pixel_font import F5, F3, text_width
from fonts import faces

W, H = 220, 108
MON = (78, 27, 64, 36)  # monitor bezel x, y, w, h
FLOOR_Y = 88

PAL = {
    "wall_a": "#1E2434", "wall_b": "#1C2130",
    "floor": "#3A2C24", "floor_line": "#33261F", "floor_seam": "#2E221B",
    "frame": "#11151D", "sill": "#6B4A32",
    "desk": "#6B4A32", "desk_top": "#7B5538", "desk_dark": "#563A27", "desk_leg": "#563A27",
    "shelf": "#6B4A32", "shelf_dark": "#563A27",
    "cream": "#F4E9D4", "ink": "#1B1B22",
    "chair": "#343539", "chair_hi": "#4E5053", "chair_dark": "#26272A",
    "bezel": "#3B4252", "screen": "#0D1B35", "screen_hi": "#16243F",
    "lamp": "#F2CC60", "lamp_dark": "#E3B341", "lamp_pole": "#8B909A", "lamp_pole_dark": "#626875",
    "plant": "#2EA043", "plant_hi": "#3FBF57", "plant_dark": "#238636",
    "pot": "#9A5B3A", "pot_dark": "#7B492E", "pot_hi": "#B06B45",
    "cat": "#E8A65D", "cat_dark": "#C47F3A", "cat_light": "#F2BC7E",
    "trophy": "#F2CC60", "trophy_dark": "#C9972E", "trophy_hi": "#FBE39A",
    "mug": "#E6E1D6", "mug_shade": "#BDB6A8",
    "white": "#F5F0D8",
}


class Grid:
    def __init__(self, w, h, fill):
        self.w, self.h = w, h
        self.px = [[fill] * w for _ in range(h)]

    def set(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h and c:
            self.px[y][x] = c

    def rect(self, x, y, w, h, c):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.set(xx, yy, c)

    def hline(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def frame(self, x, y, w, h, c, t=1):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)

    def text(self, x, y, s, font, c, gap=1, scale=1):
        gw = 3 if font is F3 else 5
        cx = x
        for ch in s.upper() if font is F3 else s:
            glyph = font.get(ch) or font.get(ch.upper()) or font[" "]
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        self.rect(cx + gx * scale, y + gy * scale, scale, scale, c)
            cx += (gw + gap) * scale
        return cx

    def runs(self):
        out = []
        for y in range(self.h):
            x = 0
            row = self.px[y]
            while x < self.w:
                c = row[x]
                x2 = x + 1
                while x2 < self.w and row[x2] == c:
                    x2 += 1
                out.append((x, y, x2 - x, c))
                x = x2
        return out


def _disk(g, cx, cy, r, c, inside=None):
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d <= r and (inside is None or inside(x, y)):
                g.set(x, y, c)


def draw_clock(g, cx, cy, hour, minute):
    _disk(g, cx, cy, 8.2, PAL["cream"])
    # subtle rim shading
    for y in range(cy - 9, cy + 10):
        for x in range(cx - 9, cx + 10):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if 7.3 < d <= 8.2 and (x + y) % 2 == 0 and y > cy:
                g.set(x, y, "#E2D5BB")
    # tick marks
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        g.set(round(cx - 0.5 + 6.2 * math.sin(a)), round(cy - 0.5 - 6.2 * math.cos(a)), "#9A8F7A")

    def hand(angle_deg, length, c, thick=False):
        a = math.radians(angle_deg)
        steps = int(length * 3)
        for i in range(steps + 1):
            t = length * i / steps
            x = cx + t * math.sin(a)
            y = cy - t * math.cos(a)
            g.set(math.floor(x - 0.0), math.floor(y), c)
            if thick:
                g.set(math.floor(x) + (1 if abs(math.sin(a)) < 0.5 else 0), math.floor(y) + (1 if abs(math.sin(a)) >= 0.5 else 0), c)

    ha = (hour % 12) * 30 + minute * 0.5
    ma = minute * 6
    hand(ha, 3.8, PAL["ink"], thick=True)
    hand(ma, 5.8, "#3A3A44")
    g.set(cx - 1, cy - 1, PAL["ink"])
    g.set(cx, cy - 1, PAL["ink"])
    g.set(cx - 1, cy, PAL["ink"])
    g.set(cx, cy, PAL["ink"])


def sky_palette(scene):
    return {
        "night": ("#0B1A3A", "#0D1B35"),
        "dawn": ("#3B3A6B", "#E58A6A"),
        "day": ("#3E8ED0", "#79C2EE"),
        "dusk": ("#3A2F63", "#F08A4B"),
        "rain_day": ("#4C5E73", "#6B7F95"),
        "rain_night": ("#0A1428", "#101C33"),
    }[scene]


def draw_window(g, scene, raining):
    x0, y0, w, h = 12, 14, 50, 44
    g.rect(x0 - 2, y0 - 2, w + 4, h + 4, PAL["frame"])
    top, bot = sky_palette(scene)
    for y in range(y0, y0 + h):
        t = (y - y0) / (h - 1)
        # banded gradient for pixel feel
        band = int(t * 4) / 4
        c = _mix(top, bot, band)
        g.hline(x0, y, w, c)
    # mullions
    mx = x0 + w // 2 - 1
    my = y0 + h // 2 - 1
    g.rect(mx, y0, 2, h, PAL["frame"])
    g.rect(x0, my, w, 2, PAL["frame"])
    panes = [(x0, y0, mx, my), (mx + 2, y0, x0 + w, my), (x0, my + 2, mx, y0 + h), (mx + 2, my + 2, x0 + w, y0 + h)]
    nightish = scene in ("night", "rain_night")
    if nightish:
        stars = [(17, 20), (27, 31), (33, 18), (45, 25), (52, 19), (20, 40), (30, 47), (55, 36), (41, 50), (48, 44)]
        for i, (sx, sy) in enumerate(stars):
            g.set(sx, sy, "#E8EEF8" if i % 3 else "#FFFFFF")
        # crescent moon in upper right pane
        mcx, mcy = 47.5, 24.5
        _disk(g, mcx, mcy, 4.6, "#F5F0D8")
        _disk(g, mcx + 2.2, mcy - 1.6, 4.0, _mix(top, bot, 0.25))
    elif scene in ("day", "rain_day"):
        if scene == "day":
            _disk(g, 47, 23, 4.2, "#FFE58A")
            for (cx, cy) in ((19, 24), (40, 40)):
                g.rect(cx, cy, 8, 2, "#F4FAFF")
                g.rect(cx + 2, cy - 2, 4, 2, "#F4FAFF")
                g.rect(cx + 1, cy + 2, 6, 1, "#DCEEFF")
    else:  # dawn / dusk
        sun_y = 40 if scene == "dusk" else 41
        _disk(g, 36.5, sun_y, 5.0, "#FFD27A" if scene == "dusk" else "#FFC58A", inside=lambda x, y: y < y0 + h)
        g.hline(x0, sun_y + 3, w, _mix(bot, "#FFD27A", 0.35))
        # distant hills
        for x in range(x0, x0 + w):
            hh = 3 + int(2.2 * math.sin(x * 0.23) + 1.5 * math.sin(x * 0.51 + 1))
            g.rect(x, y0 + h - hh, 1, hh, "#2A2140" if scene == "dusk" else "#3A3358")
        g.rect(mx, y0, 2, h, PAL["frame"])
        g.rect(x0, my, w, 2, PAL["frame"])
    # sill
    g.rect(x0 - 4, y0 + h + 2, w + 8, 3, PAL["sill"])
    g.rect(x0 - 4, y0 + h + 5, w + 8, 1, PAL["desk_dark"])
    return panes


def _mix(a, b, t):
    a = a.lstrip("#"); b = b.lstrip("#")
    out = []
    for i in range(3):
        va = int(a[i * 2:i * 2 + 2], 16); vb = int(b[i * 2:i * 2 + 2], 16)
        out.append(round(va + (vb - va) * t))
    return "#%02X%02X%02X" % tuple(out)


def draw_plant(g):
    # pot
    g.rect(35, 78, 13, 2, PAL["pot_hi"])
    g.rect(36, 80, 11, 8, PAL["pot"])
    g.rect(44, 80, 3, 8, PAL["pot_dark"])
    g.rect(37, 87, 9, 1, PAL["pot_dark"])
    # stem
    g.rect(40, 64, 2, 14, PAL["plant_dark"])
    # leaves (blocky, like the reference)
    g.rect(40, 60, 3, 5, PAL["plant"])
    g.rect(41, 60, 1, 4, PAL["plant_hi"])
    g.rect(34, 66, 6, 3, PAL["plant"])
    g.rect(34, 66, 4, 1, PAL["plant_hi"])
    g.rect(42, 68, 7, 3, PAL["plant"])
    g.rect(43, 68, 5, 1, PAL["plant_hi"])
    g.rect(36, 72, 4, 3, PAL["plant_dark"])
    g.rect(42, 73, 5, 3, PAL["plant"])


def draw_lamp(g, lamp_on):
    shade = PAL["lamp"] if lamp_on else "#C9B27A"
    # shade
    g.rect(71, 39, 9, 4, shade)
    g.rect(71, 42, 9, 1, PAL["lamp_dark"] if lamp_on else "#A89462")
    # pole
    g.rect(75, 43, 2, 22, PAL["lamp_pole"])
    g.vline(76, 43, 22, PAL["lamp_pole_dark"])
    # base
    g.rect(72, 64, 8, 2, PAL["lamp_pole_dark"])


def draw_chair(g):
    # backrest peeking above desk on the right of the monitor
    # seat
    g.rect(118, 72, 16, 3, PAL["chair"])
    g.hline(118, 72, 16, PAL["chair_hi"])
    # post + base
    g.rect(124, 75, 3, 9, PAL["chair_dark"])
    g.rect(119, 84, 13, 2, PAL["chair_dark"])
    g.rect(118, 86, 3, 2, PAL["chair"])
    g.rect(131, 86, 3, 2, PAL["chair"])


def draw_desk(g):
    g.rect(66, 66, 88, 4, PAL["desk"])
    g.hline(66, 66, 88, PAL["desk_top"])
    g.hline(66, 69, 88, PAL["desk_dark"])
    g.rect(70, 70, 4, 18, PAL["desk_leg"])
    g.rect(146, 70, 4, 18, PAL["desk_leg"])
    g.vline(73, 70, 18, PAL["desk_dark"])
    g.vline(149, 70, 18, PAL["desk_dark"])


def draw_monitor(g, lines):
    # lines: list of (text, color) already truncated
    bx, by, bw, bh = MON
    g.rect(bx, by, bw, bh, PAL["bezel"])
    g.rect(bx + 2, by + 2, bw - 4, bh - 4, PAL["screen"])
    g.hline(bx + 2, by + 2, bw - 4, PAL["screen_hi"])
    # stand
    cx = bx + bw // 2
    g.rect(cx - 3, by + bh, 6, 66 - (by + bh), PAL["bezel"])
    g.rect(cx - 7, 65, 14, 1, "#2F3644")
    return []


MUG = (144, 60)


def draw_mug(g):
    x, y = MUG
    g.rect(x, y, 6, 6, PAL["mug"])
    g.rect(x + 6, y + 1, 2, 4, PAL["mug"])  # handle
    g.set(x + 7, y + 2, PAL["screen"])
    g.set(x + 7, y + 3, PAL["screen"])
    g.vline(x, y, 6, "#F4F1EA")
    g.hline(x + 1, y, 4, "#6B4A32")  # coffee surface
    g.rect(x + 1, y + 5, 4, 1, PAL["mug_shade"])


def draw_shelves(g, books):
    # top shelf
    g.rect(170, 40, 38, 3, PAL["shelf"])
    g.hline(170, 42, 38, PAL["shelf_dark"])
    x = 173
    for b in books:
        h = b["h"]
        w = b["w"]
        top = 40 - h
        g.rect(x, top, w, h, b["color"])
        g.hline(x, top, w, _mix(b["color"], "#FFFFFF", 0.25))
        g.vline(x + w - 1, top, h, _mix(b["color"], "#000000", 0.25))
        if h >= 9:
            g.hline(x + 1, top + 3, w - 2, _mix(b["color"], "#000000", 0.35))
        x += w + 1
    # lower shelf
    g.rect(170, 64, 38, 3, PAL["shelf"])
    g.hline(170, 66, 38, PAL["shelf_dark"])
    for tx in (174, 183, 192):
        draw_trophy(g, tx, 64)


def draw_trophy(g, x, base_y):
    # cup
    g.rect(x, base_y - 7, 6, 3, PAL["trophy"])
    g.rect(x + 1, base_y - 4, 4, 1, PAL["trophy"])
    g.set(x - 1, base_y - 7, PAL["trophy_dark"]); g.set(x - 1, base_y - 6, PAL["trophy_dark"])
    g.set(x + 6, base_y - 7, PAL["trophy_dark"]); g.set(x + 6, base_y - 6, PAL["trophy_dark"])
    g.rect(x + 2, base_y - 3, 2, 2, PAL["trophy_dark"])
    g.rect(x + 1, base_y - 1, 4, 1, PAL["trophy_dark"])
    g.set(x + 1, base_y - 7, PAL["trophy_hi"])


def draw_cat(g):
    y = FLOOR_Y
    body = PAL["cat"]
    # tail
    g.rect(160, y - 3, 8, 2, PAL["cat_dark"])
    g.rect(158, y - 4, 3, 2, PAL["cat_dark"])
    # body lying down
    g.rect(166, y - 5, 18, 5, body)
    g.hline(167, y - 5, 16, PAL["cat_light"])
    # haunch
    g.rect(168, y - 7, 7, 3, body)
    # head
    g.rect(183, y - 8, 8, 8, body)
    g.rect(183, y - 10, 2, 2, body)  # ear
    g.rect(189, y - 10, 2, 2, body)
    g.set(184, y - 9, "#F4B8A0"); g.set(189, y - 9, "#F4B8A0")
    # closed eyes
    g.hline(185, y - 5, 2, "#5A3A22")
    g.hline(189, y - 5, 2, "#5A3A22")
    # paws
    g.rect(180, y - 2, 4, 2, PAL["cat_light"])
    # stripes
    g.vline(172, y - 6, 2, PAL["cat_dark"])
    g.vline(176, y - 6, 2, PAL["cat_dark"])
    g.hline(166, y - 1, 18, PAL["cat_dark"])


def draw_nameplate(g, name="SIBAT SAJJAD"):
    tw = text_width(name, F5, gap=1)
    pw = tw + 8
    px = 110 - pw // 2
    py = 8
    g.rect(px + 1, py + 1, pw, 13, "#0F1320")  # drop shadow
    g.rect(px, py, pw, 13, PAL["cream"])
    g.frame(px, py, pw, 13, "#D9CCB0")
    g.text(px + 4, py + 3, name, F5, PAL["ink"], gap=1)
    return px, py, pw


def build_studio(data):
    """data: dict with scene, raining, hour, minute, commits(list of strings), books(list)."""
    g = Grid(W, H, PAL["wall_a"])
    # striped wall
    for x in range(W):
        if (x // 8) % 2 == 1:
            g.vline(x, 0, FLOOR_Y, PAL["wall_b"])
    # floor
    g.rect(0, FLOOR_Y, W, H - FLOOR_Y, PAL["floor"])
    g.hline(0, FLOOR_Y, W, "#4A3829")
    for i, yy in enumerate((93, 98, 103)):
        g.hline(0, yy, W, PAL["floor_line"])
    # plank seams
    for yy, off in ((FLOOR_Y, 0), (93, 14), (98, 5), (103, 20)):
        y2 = {FLOOR_Y: 93, 93: 98, 98: 103, 103: H}[yy]
        for x in range(off, W, 30):
            g.vline(x, yy + 1, y2 - yy - 1, PAL["floor_seam"])

    panes = draw_window(g, data["scene"], data["raining"])
    draw_chair(g)
    draw_plant(g)
    draw_lamp(g, data["lamp_on"])
    draw_desk(g)
    lines = data["monitor_lines"]
    positions = draw_monitor(g, lines)
    draw_mug(g)
    draw_shelves(g, data["books"])
    draw_clock(g, 190, 20, data["hour"], data["minute"])
    draw_cat(g)
    draw_nameplate(g)

    return g, panes, positions


def studio_svg(data):
    g, panes, positions = build_studio(data)
    S = 5  # pixel scale -> 1100 x 540
    parts = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*S}" height="{H*S}" viewBox="0 0 {W*S} {H*S}" '
        f'shape-rendering="crispEdges" role="img" aria-label="{escape(data["aria"])}">'
    )
    parts.append("<title>Sibat Sajjad's pixel studio</title>")
    parts.append("<style>" + faces("vt323"))
    parts.append(".blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}")
    parts.append(".steam{animation:steam 3.2s ease-in infinite;opacity:0}@keyframes steam{0%{opacity:0;transform:translateY(0)}30%{opacity:.85}100%{opacity:0;transform:translateY(-14px)}}")
    parts.append(".z{animation:zz 3.6s ease-in infinite;opacity:0}@keyframes zz{0%{opacity:0;transform:translate(0,4px)}30%{opacity:1}100%{opacity:0;transform:translate(6px,-10px)}}")
    parts.append(".tw{animation:tw 2.8s ease-in-out infinite}@keyframes tw{50%{opacity:.25}}")
    parts.append(".rain{animation:rain 0.9s linear infinite}@keyframes rain{from{transform:translateY(-30px)}to{transform:translateY(60px)}}")
    parts.append("@media (prefers-reduced-motion: reduce){.blink,.steam,.z,.tw,.rain{animation:none}.steam,.z{opacity:.8}}")
    parts.append("</style>")
    parts.append(f'<defs><clipPath id="scene"><rect width="{W*S}" height="{H*S}" rx="28"/></clipPath>')
    # window clip
    parts.append(f'<clipPath id="win"><rect x="{12*S}" y="{14*S}" width="{50*S}" height="{44*S}"/></clipPath>')
    parts.append("</defs>")
    parts.append('<g clip-path="url(#scene)">')
    for x, y, w, c in g.runs():
        parts.append(f'<rect x="{x*S}" y="{y*S}" width="{w*S}" height="{S}" fill="{c}"/>')

    # twinkling stars overlay (night)
    if data["scene"] in ("night", "rain_night"):
        for i, (sx, sy) in enumerate([(27, 31), (45, 25), (20, 40), (55, 36)]):
            parts.append(f'<rect class="tw" style="animation-delay:{i*0.7:.1f}s" x="{sx*S}" y="{sy*S}" width="{S}" height="{S}" fill="#FFFFFF"/>')

    # rain
    if data["raining"]:
        parts.append('<g clip-path="url(#win)">')
        drops = [(15, 16), (22, 26), (28, 14), (34, 30), (40, 20), (47, 28), (52, 15), (57, 34), (19, 40), (31, 44), (44, 42), (50, 48)]
        for i, (dx, dy) in enumerate(drops):
            parts.append(f'<rect class="rain" style="animation-delay:-{i*0.13:.2f}s" x="{dx*S}" y="{dy*S}" width="{S}" height="{3*S}" fill="#9CC7F0" opacity="0.85"/>')
        parts.append("</g>")

    # lamp light cone
    if data["lamp_on"]:
        pts = [(72, 43), (79, 43), (92, 66), (60, 66)]
        p = " ".join(f"{x*S},{y*S}" for x, y in pts)
        parts.append(f'<polygon points="{p}" fill="#F2CC60" opacity="0.13"/>')
        pts2 = [(73, 43), (78, 43), (86, 66), (66, 66)]
        p2 = " ".join(f"{x*S},{y*S}" for x, y in pts2)
        parts.append(f'<polygon points="{p2}" fill="#F2CC60" opacity="0.10"/>')

    # monitor terminal text (VT323 pixel terminal font), clipped to the screen
    bx, by, bw, bh = MON
    sx0, sy0 = (bx + 2) * S, (by + 2) * S
    sw, sh = (bw - 4) * S, (bh - 4) * S
    parts.append(f'<clipPath id="screen"><rect x="{sx0}" y="{sy0}" width="{sw}" height="{sh}"/></clipPath>')
    lines = data["monitor_lines"]
    FS = 20
    LH = 22
    tx = sx0 + 10
    top = sy0 + 6
    n = len(lines)
    visible_h = sh - 8
    scroll = n * LH > visible_h
    def render_lines(offset_y, start_index=0):
        out = []
        for i, spans in enumerate(lines):
            y = offset_y + i * LH + FS * 0.78
            tspans = "".join(
                f'<tspan fill="{col}">{escape(t)}</tspan>' for t, col in spans
            )
            out.append(
                f'<text x="{tx}" y="{y:.1f}" font-family="StudioTerm, VT323, monospace" font-size="{FS}" xml:space="preserve">{tspans}</text>'
            )
        return "".join(out)
    parts.append('<g clip-path="url(#screen)">')
    if scroll:
        total = n * LH
        dur = max(12, n * 2.2)
        parts.append(
            f'<g><animateTransform attributeName="transform" type="translate" from="0 0" to="0 -{total}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
            + render_lines(top) + render_lines(top + total) + "</g>"
        )
    else:
        parts.append(render_lines(top))
        # blinking block cursor after the last line
        last = lines[-1]
        last_text = "".join(t for t, _ in last)
        cw = FS * 0.4
        cx = tx + len(last_text) * cw + 3
        cy = top + (n - 1) * LH + 2
        parts.append(f'<rect class="blink" x="{cx:.1f}" y="{cy:.1f}" width="{cw:.1f}" height="{FS*0.72:.1f}" fill="#C9D1D9"/>')
    parts.append('</g>')

    # steam
    for i, sx in enumerate((MUG[0] + 1, MUG[0] + 3)):
        parts.append(f'<g class="steam" style="animation-delay:{-0.8-i*1.4:.1f}s"><rect x="{sx*S}" y="{56*S}" width="{S}" height="{2*S}" fill="#E6EDF3"/><rect x="{(sx+1)*S}" y="{54*S}" width="{S}" height="{2*S}" fill="#E6EDF3"/></g>')

    # cat Zs
    for i, (zx, zy, sz) in enumerate([(190, 72, 1), (194, 68, 1)]):
        glyph = F3["Z"]
        cells = []
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    cells.append(f'<rect x="{(zx+gx*sz)*S}" y="{(zy+gy*sz)*S}" width="{sz*S}" height="{sz*S}" fill="#AEB6C2"/>')
        parts.append(f'<g class="z" style="animation-delay:{-0.9-i*1.6:.1f}s">{"".join(cells)}</g>')

    parts.append("</g>")
    parts.append(f'<rect x="2" y="2" width="{W*S-4}" height="{H*S-4}" rx="26" fill="none" stroke="#0B0E14" stroke-width="4"/>')
    parts.append("</svg>")
    return "\n".join(parts)
