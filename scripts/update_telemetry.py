#!/usr/bin/env python3
"""
Fetch live GitHub telemetry for SibatSajjad20 and render:
  - assets/telemetry.svg  (1200x240 engraved archival telemetry plate)
  - assets/skyline.svg    (1200x330 3D isometric brass architectural commit skyline)

Pure Python stdlib only — zero third-party dependencies required.
Uses GitHub GraphQL API when GITHUB_TOKEN is set; falls back cleanly to
unauthenticated GitHub contributions/repositories endpoints otherwise.
"""

import datetime
import html
import json
import math
import os
import re
import urllib.error
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "SibatSajjad20")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(ROOT, "assets")


def http_get(url, headers=None, data=None, timeout=20):
    req_headers = {"User-Agent": f"{USERNAME}-Horological-Monograph/1.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_via_graphql(username, token):
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
        allPublicRepos: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) {
          totalCount
        }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, orderBy: {field: UPDATED_AT, direction: DESC}) {
          nodes {
            stargazerCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name }
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    raw = http_get(
        "https://api.github.com/graphql",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
        },
        data=payload,
    )
    body = json.loads(raw)
    if "errors" in body:
        raise RuntimeError(f"GraphQL error: {body['errors']}")
    user = body["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = []
    for w in cal["weeks"]:
        for d in w["contributionDays"]:
            days.append((d["date"], int(d["contributionCount"])))
    days.sort(key=lambda x: x[0])

    public_repos = int(user["allPublicRepos"]["totalCount"])
    total_stars = 0
    lang_bytes = {}
    for repo in user["repositories"]["nodes"]:
        total_stars += int(repo.get("stargazerCount") or 0)
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            lang_bytes[name] = lang_bytes.get(name, 0) + int(edge["size"])

    return {
        "total_contributions": int(cal["totalContributions"]),
        "days": days,
        "public_repos": public_repos,
        "total_stars": total_stars,
        "lang_weights": lang_bytes,
        "source": "graphql",
    }


def fetch_contributions_html(username):
    body = http_get(
        f"https://github.com/users/{username}/contributions",
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    # Map component id -> date
    id_to_date = {}
    for m in re.finditer(r'<td[^>]*?data-date="(\d{4}-\d{2}-\d{2})"[^>]*?id="([^"]+)"', body):
        id_to_date[m.group(2)] = m.group(1)
    # Also handle reversed attribute order
    for m in re.finditer(r'<td[^>]*?id="([^"]+)"[^>]*?data-date="(\d{4}-\d{2}-\d{2})"', body):
        id_to_date.setdefault(m.group(1), m.group(2))

    # Map component id -> count from <tool-tip for="...">
    date_counts = {dt: 0 for dt in id_to_date.values()}
    for m in re.finditer(r'<tool-tip[^>]*?for="([^"]+)"[^>]*>([^<]+)</tool-tip>', body):
        cid, text = m.group(1), m.group(2).strip()
        if cid in id_to_date:
            cm = re.match(r"(\d+)\s+contribution", text)
            date_counts[id_to_date[cid]] = int(cm.group(1)) if cm else 0

    days = sorted(date_counts.items(), key=lambda x: x[0])
    total = sum(c for _, c in days)
    h2 = re.search(r"<h2[^>]*>\s*([\d,]+)\s+contributions?", body, re.I)
    if h2:
        h2_total = int(h2.group(1).replace(",", ""))
        if total == 0:
            total = h2_total
    return total, days


def fetch_repos_fallback(username):
    # Try unauthenticated REST API first; fall back to profile repositories HTML on 403
    try:
        raw = http_get(
            f"https://api.github.com/users/{username}/repos?per_page=100&type=owner",
            headers={"Accept": "application/vnd.github+json"},
        )
        repos = json.loads(raw)
        if isinstance(repos, list):
            public_repos = len(repos)
            total_stars = sum(int(r.get("stargazers_count") or 0) for r in repos)
            lang_weights = {}
            # Fetch actual code bytes per repo when quota allows; otherwise count original repos
            non_forks = [r for r in repos if not r.get("fork")]
            got_bytes = False
            for r in non_forks[:20]:
                lurl = r.get("languages_url")
                if not lurl:
                    continue
                try:
                    lraw = http_get(lurl, headers={"Accept": "application/vnd.github+json"}, timeout=10)
                    ldata = json.loads(lraw)
                    if isinstance(ldata, dict) and ldata:
                        for lname, lbytes in ldata.items():
                            lang_weights[lname] = lang_weights.get(lname, 0) + int(lbytes)
                        got_bytes = True
                except Exception:
                    break
            if not got_bytes:
                lang_weights = {}
                for r in non_forks:
                    if r.get("language"):
                        lang = r["language"]
                        lang_weights[lang] = lang_weights.get(lang, 0) + 1
            return public_repos, total_stars, lang_weights
    except Exception:
        pass

    # HTML fallback (paginated up to 3 pages)
    public_repos = 0
    total_stars = 0
    lang_weights = {}
    for page in range(1, 4):
        url = f"https://github.com/{username}?tab=repositories" + (f"&page={page}" if page > 1 else "")
        body = http_get(url)
        items = re.findall(r'<li[^>]*itemprop="owns"[\s\S]*?</li>', body)
        if not items:
            break
        public_repos += len(items)
        for li in items:
            is_fork = bool(re.search(r"Forked from", li, re.I))
            sm = re.search(r'href="/[^"]+/stargazers"[^>]*>[\s\S]*?</svg>\s*([\d,]+)', li)
            if sm:
                total_stars += int(sm.group(1).replace(",", ""))
            lm = re.search(r'itemprop="programmingLanguage">([^<]+)<', li)
            if lm and not is_fork:
                lang = html.unescape(lm.group(1).strip())
                lang_weights[lang] = lang_weights.get(lang, 0) + 1
        if f"page={page + 1}" not in body:
            break
    return public_repos, total_stars, lang_weights


def fetch_data():
    if GITHUB_TOKEN:
        try:
            return fetch_via_graphql(USERNAME, GITHUB_TOKEN)
        except Exception as exc:
            print(f"[warn] GraphQL failed ({exc}); falling back to public endpoints.")

    total_contribs, days = fetch_contributions_html(USERNAME)
    public_repos, total_stars, lang_weights = fetch_repos_fallback(USERNAME)
    return {
        "total_contributions": total_contribs,
        "days": days,
        "public_repos": public_repos,
        "total_stars": total_stars,
        "lang_weights": lang_weights,
        "source": "public",
    }


def compute_streaks(days):
    if not days:
        return 0, 0
    longest = 0
    run = 0
    for _, count in days:
        if count > 0:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0

    # Current streak: allow today to be 0 if yesterday was active
    idx = len(days) - 1
    if idx >= 0 and days[idx][1] == 0:
        idx -= 1
    current = 0
    while idx >= 0 and days[idx][1] > 0:
        current += 1
        idx -= 1
    return current, longest


def compute_top_languages(lang_weights, limit=5):
    if not lang_weights:
        return []
    ordered = sorted(lang_weights.items(), key=lambda x: (-x[1], x[0]))[:limit]
    total = sum(v for _, v in ordered)
    if total <= 0:
        return []
    filtered = [(name, (val / total) * 100.0) for name, val in ordered if (val / total) * 100.0 >= 0.1]
    if not filtered:
        return [(name, (val / total) * 100.0) for name, val in ordered]
    s = sum(p for _, p in filtered)
    return [(n, (p / s) * 100.0) for n, p in filtered]


def render_telemetry_svg(stats, updated_utc):
    w, h = 1200, 240
    total_str = f"{stats['total_contributions']:,}"
    curr_str = f"{stats['current_streak']}d"
    long_str = f"{stats['longest_streak']}d"
    repos_str = f"{stats['public_repos']}"

    metrics = [
        ("CONTRIBUTIONS (1Y)", total_str, "TRAILING 365 DAYS"),
        ("CURRENT STREAK", curr_str, "CONSECUTIVE ACTIVE"),
        ("LONGEST STREAK", long_str, "ANNUAL RECORD"),
        ("PUBLIC REPOSITORIES", repos_str, f"GITHUB · {USERNAME.upper()}"),
    ]

    # Archival monochrome-and-brass swatches (NO rainbow colors)
    swatches = ["#C8A96E", "#E2C992", "#9C9488", "#635C54", "#3A332A"]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
        "<style>",
        ".serif{font-family:Georgia, 'Palatino Linotype', 'Book Antiqua', Palatino, 'Times New Roman', serif}",
        ".mono{font-family:'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace}",
        "</style>",
        f'<rect width="{w}" height="{h}" fill="#131210"/>',
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" fill="none" stroke="#2A2622" stroke-width="1"/>',
        f'<rect x="10" y="10" width="{w-20}" height="{h-20}" fill="none" stroke="#3A332A" stroke-width="0.75"/>',
        # Corner crosshairs
        '<path d="M6 10H14M10 6V14" stroke="#8F774B" stroke-width="0.75"/>',
        f'<path d="M{w-14} 10H{w-6}M{w-10} 6V14" stroke="#8F774B" stroke-width="0.75"/>',
        f'<path d="M6 {h-10}H14M10 {h-14}V{h-6}" stroke="#8F774B" stroke-width="0.75"/>',
        f'<path d="M{w-14} {h-10}H{w-6}M{w-10} {h-14}V{h-6}" stroke="#8F774B" stroke-width="0.75"/>',
        # Header
        '<text class="serif" x="52" y="42" font-size="11.5" letter-spacing="3.5" fill="#C8A96E">ARCHIVAL TELEMETRY</text>',
        f'<text class="mono" x="1148" y="42" font-size="10.5" letter-spacing="1.6" fill="#635C54" text-anchor="end">LIVE &#183; UPDATED {updated_utc}</text>',
        '<line x1="52" y1="56" x2="1148" y2="56" stroke="#2A2622" stroke-width="0.75"/>',
    ]

    # 4 metric columns
    col_w = (1148 - 52) / 4.0
    for idx, (label, val, sub) in enumerate(metrics):
        cx = 52 + col_w * idx
        if idx > 0:
            parts.append(f'<line x1="{cx:.1f}" y1="70" x2="{cx:.1f}" y2="144" stroke="#2A2622" stroke-width="0.75"/>')
        tx = cx + (0 if idx == 0 else 28)
        parts.append(f'<text class="mono" x="{tx:.1f}" y="84" font-size="9.5" letter-spacing="2.1" fill="#8F774B">{html.escape(label)}</text>')
        parts.append(f'<text class="serif" x="{tx:.1f}" y="124" font-size="34" letter-spacing="1.2" fill="#F2EDE4">{html.escape(val)}</text>')
        parts.append(f'<text class="mono" x="{tx:.1f}" y="142" font-size="8.5" letter-spacing="1.4" fill="#635C54">{html.escape(sub)}</text>')

    parts.append('<line x1="52" y1="158" x2="1148" y2="158" stroke="#2A2622" stroke-width="0.75"/>')
    parts.append('<text class="mono" x="52" y="177" font-size="9.5" letter-spacing="2.2" fill="#8F774B">LANGUAGE COMPOSITION</text>')
    parts.append('<text class="mono" x="1148" y="177" font-size="9" letter-spacing="1.4" fill="#635C54" text-anchor="end">PRIMARY ORIGINAL REPOSITORIES</text>')

    # Segmented monochrome-brass bar
    langs = stats["top_languages"]
    bar_x = 52.0
    bar_y = 187.0
    bar_w = 1096.0
    bar_h = 8.0
    gap = 2.0
    if langs:
        usable_w = bar_w - gap * max(0, len(langs) - 1)
        cur_x = bar_x
        for i, (name, pct) in enumerate(langs):
            seg_w = max(4.0, usable_w * (pct / 100.0))
            if i == len(langs) - 1:
                seg_w = max(4.0, (bar_x + bar_w) - cur_x)
            color = swatches[i % len(swatches)]
            parts.append(f'<rect x="{cur_x:.1f}" y="{bar_y:.1f}" width="{seg_w:.1f}" height="{bar_h:.1f}" fill="{color}"/>')
            cur_x += seg_w + gap

        # Legend row cleanly spaced across 1096px
        step = bar_w / len(langs)
        for i, (name, pct) in enumerate(langs):
            lx = bar_x + i * step
            color = swatches[i % len(swatches)]
            parts.append(f'<rect x="{lx:.1f}" y="207" width="7" height="7" fill="{color}"/>')
            parts.append(
                f'<text class="serif" x="{lx + 14:.1f}" y="214" font-size="12.5" fill="#F2EDE4">{html.escape(name)} '
                f'<tspan class="mono" font-size="10.5" fill="#9C9488">{pct:.1f}%</tspan></text>'
            )

    parts.append("</svg>")
    return "".join(parts)


def render_skyline_svg(stats):
    w, h = 1200, 330
    days = stats["days"]
    # Take the most recent 28 full weeks (196 days)
    num_weeks = 28
    slice_days = days[-(num_weeks * 7):] if len(days) >= num_weeks * 7 else days
    # Pad front if needed so length is multiple of 7
    while len(slice_days) % 7 != 0:
        slice_days.insert(0, ("", 0))
    cols = len(slice_days) // 7

    counts = [c for _, c in slice_days]
    max_c = max(counts) if counts else 1
    if max_c <= 0:
        max_c = 1
    active_days = sum(1 for c in counts if c > 0)
    peak_date, peak_val = max(slice_days, key=lambda x: x[1]) if slice_days else ("", 0)
    start_date = next((d for d, _ in slice_days if d), "")
    end_date = next((d for d, _ in reversed(slice_days) if d), "")

    # Axonometric projection parameters (tuned so 28x7 sits centered and majestic inside 1200x330)
    dx_c, dy_c = 28.0, 2.7
    dx_r, dy_r = -21.0, 9.2
    # Center the diamond grid horizontally
    # Grid spans X from 6*dx_r to (cols-1)*dx_c -> (-126 to +756) => midpoint +315
    x0 = 600.0 - 315.0  # 285.0
    y0 = 152.0          # top corner of (col=0, row=0) -> bottom at 152 + 27*2.7 + 6*9.2 = 280.1

    inset = 0.80  # crisp street gaps between architectural brass towers

    def iso(c, r):
        return (x0 + c * dx_c + r * dx_r, y0 + c * dy_c + r * dy_r)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
        "<style>",
        ".serif{font-family:Georgia, 'Palatino Linotype', 'Book Antiqua', Palatino, 'Times New Roman', serif}",
        ".mono{font-family:'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace}",
        "</style>",
        f'<rect width="{w}" height="{h}" fill="#0C0B0A"/>',
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" fill="none" stroke="#2A2622" stroke-width="1"/>',
        f'<rect x="10" y="10" width="{w-20}" height="{h-20}" fill="none" stroke="#3A332A" stroke-width="0.75"/>',
        # Corner crosshairs
        '<path d="M6 10H14M10 6V14" stroke="#8F774B" stroke-width="0.75"/>',
        f'<path d="M{w-14} 10H{w-6}M{w-10} 6V14" stroke="#8F774B" stroke-width="0.75"/>',
        f'<path d="M6 {h-10}H14M10 {h-14}V{h-6}" stroke="#8F774B" stroke-width="0.75"/>',
        f'<path d="M{w-14} {h-10}H{w-6}M{w-10} {h-14}V{h-6}" stroke="#8F774B" stroke-width="0.75"/>',
        # Header
        '<text class="serif" x="52" y="42" font-size="11.5" letter-spacing="3.5" fill="#C8A96E">CONTRIBUTION SKYLINE</text>',
        '<text class="mono" x="1148" y="42" font-size="10.5" letter-spacing="1.5" fill="#635C54" text-anchor="end">FIG. 02 &#8212; 3D ISOMETRIC COMMIT ELEVATION</text>',
        '<line x1="52" y1="56" x2="1148" y2="56" stroke="#2A2622" stroke-width="0.75"/>',
    ]

    # Subtle architectural elevation guide lines on left margin
    for level_frac, lbl in [(0.0, "0"), (0.5, str(max(1, max_c // 2))), (1.0, str(max_c))]:
        gy = 212.0 - level_frac * 78.0
        parts.append(f'<line x1="52" y1="{gy:.1f}" x2="96" y2="{gy:.1f}" stroke="#231F1B" stroke-width="0.75" stroke-dasharray="2 3"/>')
        parts.append(f'<text class="mono" x="52" y="{gy - 4:.1f}" font-size="8.5" fill="#635C54">{lbl}</text>')
    parts.append('<text class="mono" x="52" y="114" font-size="8.5" letter-spacing="1.6" fill="#8F774B">ELEVATION</text>')

    # Draw matte slate base plinth outline beneath the entire 28x7 grid
    p_top = iso(-0.25, -0.25)
    p_right = iso(cols - 0.15, -0.25)
    p_bot = iso(cols - 0.15, 6.85)
    p_left = iso(-0.25, 6.85)
    plinth_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in [p_top, p_right, p_bot, p_left])
    parts.append(f'<polygon points="{plinth_pts}" fill="#11100E" stroke="#2A2622" stroke-width="0.9"/>')
    # Plinth side thickness (6px)
    pb_left = f"{p_left[0]:.1f},{p_left[1]:.1f} {p_bot[0]:.1f},{p_bot[1]:.1f} {p_bot[0]:.1f},{p_bot[1]+7:.1f} {p_left[0]:.1f},{p_left[1]+7:.1f}"
    pb_right = f"{p_bot[0]:.1f},{p_bot[1]:.1f} {p_right[0]:.1f},{p_right[1]:.1f} {p_right[0]:.1f},{p_right[1]+7:.1f} {p_bot[0]:.1f},{p_bot[1]+7:.1f}"
    parts.append(f'<polygon points="{pb_left}" fill="#181613" stroke="#2A2622" stroke-width="0.7"/>')
    parts.append(f'<polygon points="{pb_right}" fill="#0D0C0A" stroke="#2A2622" stroke-width="0.7"/>')

    # Painter's algorithm back-to-front: col 0..cols-1, row 0..6
    pad = (1.0 - inset) * 0.5
    max_tower_h = 84.0
    for c in range(cols):
        for r in range(7):
            idx = c * 7 + r
            dt, count = slice_days[idx]
            # 4 base diamond corners
            t_pt = iso(c + pad, r + pad)
            r_pt = iso(c + 1 - pad, r + pad)
            b_pt = iso(c + 1 - pad, r + 1 - pad)
            l_pt = iso(c + pad, r + 1 - pad)

            if count <= 0:
                pts = f"{t_pt[0]:.1f},{t_pt[1]:.1f} {r_pt[0]:.1f},{r_pt[1]:.1f} {b_pt[0]:.1f},{b_pt[1]:.1f} {l_pt[0]:.1f},{l_pt[1]:.1f}"
                parts.append(f'<polygon points="{pts}" fill="#161412" stroke="#24201C" stroke-width="0.5"/>')
            else:
                norm = math.sqrt(count / max_c)
                th = 8.0 + norm * (max_tower_h - 8.0)
                # Top shifted up by th
                tt = (t_pt[0], t_pt[1] - th)
                tr = (r_pt[0], r_pt[1] - th)
                tb = (b_pt[0], b_pt[1] - th)
                tl = (l_pt[0], l_pt[1] - th)

                # Slight brushed-brass brightness boost for taller peaks
                if norm > 0.72:
                    c_top, c_left, c_right = "#E6CE97", "#C09F60", "#765E33"
                elif norm > 0.40:
                    c_top, c_left, c_right = "#D6BA80", "#B08F53", "#6B552E"
                else:
                    c_top, c_left, c_right = "#C4A56A", "#9B7D47", "#5D4A27"

                # Left visible face: l_pt -> b_pt -> tb -> tl
                left_face = f"{l_pt[0]:.1f},{l_pt[1]:.1f} {b_pt[0]:.1f},{b_pt[1]:.1f} {tb[0]:.1f},{tb[1]:.1f} {tl[0]:.1f},{tl[1]:.1f}"
                # Right visible face: b_pt -> r_pt -> tr -> tb
                right_face = f"{b_pt[0]:.1f},{b_pt[1]:.1f} {r_pt[0]:.1f},{r_pt[1]:.1f} {tr[0]:.1f},{tr[1]:.1f} {tb[0]:.1f},{tb[1]:.1f}"
                # Top face: tt -> tr -> tb -> tl
                top_face = f"{tt[0]:.1f},{tt[1]:.1f} {tr[0]:.1f},{tr[1]:.1f} {tb[0]:.1f},{tb[1]:.1f} {tl[0]:.1f},{tl[1]:.1f}"

                parts.append(f'<polygon points="{left_face}" fill="{c_left}" stroke="#241E14" stroke-width="0.45"/>')
                parts.append(f'<polygon points="{right_face}" fill="{c_right}" stroke="#241E14" stroke-width="0.45"/>')
                parts.append(f'<polygon points="{top_face}" fill="{c_top}" stroke="#2E261A" stroke-width="0.45"/>')
                # Subtle specular highlight on front-top bevel
                parts.append(f'<polyline points="{tl[0]:.1f},{tl[1]:.1f} {tb[0]:.1f},{tb[1]:.1f} {tr[0]:.1f},{tr[1]:.1f}" fill="none" stroke="#F4E3BE" stroke-opacity="0.38" stroke-width="0.6"/>')

    # Bottom archival caption bar
    parts.append('<line x1="52" y1="294" x2="1148" y2="294" stroke="#24201C" stroke-width="0.75"/>')
    parts.append(
        f'<text class="mono" x="52" y="311" font-size="9.5" letter-spacing="1.6" fill="#8F774B">'
        f'WINDOW: {start_date} &#8594; {end_date} ({cols} WEEKS)</text>'
    )
    parts.append(
        f'<text class="mono" x="600" y="311" font-size="9.5" letter-spacing="1.6" fill="#635C54" text-anchor="middle">'
        f'ACTIVE DAYS: {active_days} / {len(slice_days)}</text>'
    )
    parts.append(
        f'<text class="mono" x="1148" y="311" font-size="9.5" letter-spacing="1.6" fill="#C8A96E" text-anchor="end">'
        f'PEAK: {peak_val} COMMITS &#183; {peak_date}</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    data = fetch_data()
    current_streak, longest_streak = compute_streaks(data["days"])
    top_languages = compute_top_languages(data["lang_weights"], limit=5)

    stats = {
        "total_contributions": data["total_contributions"],
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "public_repos": data["public_repos"],
        "total_stars": data["total_stars"],
        "top_languages": top_languages,
        "days": data["days"],
    }

    updated_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d UTC")
    telemetry_svg = render_telemetry_svg(stats, updated_utc)
    skyline_svg = render_skyline_svg(stats)

    t_path = os.path.join(ASSETS_DIR, "telemetry.svg")
    s_path = os.path.join(ASSETS_DIR, "skyline.svg")
    with open(t_path, "w", encoding="utf-8") as f:
        f.write(telemetry_svg)
    with open(s_path, "w", encoding="utf-8") as f:
        f.write(skyline_svg)

    print(json.dumps({
        "source": data["source"],
        "updated_utc": updated_utc,
        "total_contributions": stats["total_contributions"],
        "current_streak": stats["current_streak"],
        "longest_streak": stats["longest_streak"],
        "public_repos": stats["public_repos"],
        "total_stars": stats["total_stars"],
        "top_languages": [(n, round(p, 1)) for n, p in top_languages],
        "days_loaded": len(data["days"]),
        "telemetry_bytes": len(telemetry_svg),
        "skyline_bytes": len(skyline_svg),
    }, indent=2))


if __name__ == "__main__":
    main()
