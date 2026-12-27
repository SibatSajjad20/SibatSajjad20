#!/usr/bin/env python3
"""Regenerate the live parts of Sibat Sajjad's profile README.

Pure Python stdlib. Reads scripts/ascii_pfp.txt (precomputed portrait) and
scripts/pfp_comic.png, and rewrites:
  assets/pixel-studio.svg      (Islamabad sky + clock + latest commits + language shelf)
  assets/neofetch-dark.svg     (live GitHub stats)
  assets/neofetch-light.svg
  assets/comic-cover.svg       (live contribution count on the starburst)

Every network source has a fallback to data/profile_cache.json, so a failed
request never blanks the profile.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import studio  # noqa: E402
import neofetch  # noqa: E402
import comic  # noqa: E402

USER = "SibatSajjad20"
PKT = ZoneInfo("Asia/Karachi")
CACHE = os.path.join(ROOT, "data", "profile_cache.json")
UA = {"User-Agent": "sibat-profile-readme-updater", "Accept": "application/vnd.github+json"}

LANG_COLORS = {
    "TypeScript": "#3178C6", "Python": "#F1E05A", "Java": "#B07219",
    "JavaScript": "#F0DB4F", "HTML": "#E34C26", "CSS": "#563D7C", "Shell": "#89E051",
}
PROJECT_REPOS = ["reamarc-app", "OrionOne", "propertyERP", "LeadAI-AI-Qualified-LeadGen-Mini-App",
                 "AgenticDevOps", "ScreenQueryAI", "flashhire", "campusfound", "company-portfolio",
                 "reamarc-portfolio", "srwms-sen1002"]
SHORT = {
    "reamarc-app": "reamarc", "OrionOne": "orion", "propertyERP": "property",
    "LeadAI-AI-Qualified-LeadGen-Mini-App": "leadai", "AgenticDevOps": "devops",
    "ScreenQueryAI": "screenquery", "flashhire": "flashhire", "campusfound": "campusfound",
    "company-portfolio": "portfolio", "reamarc-portfolio": "portfolio", "srwms-sen1002": "srwms",
    USER: "profile",
}


def get(url, headers=None, timeout=20):
    req = urllib.request.Request(url, headers=headers or UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def get_json(url):
    return json.loads(get(url))


def load_cache():
    try:
        with open(CACHE) as fh:
            return json.load(fh)
    except Exception:
        return {}


def save_cache(data):
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, "w") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.write("\n")


def fetch_weather():
    url = ("https://api.open-meteo.com/v1/forecast?latitude=33.6844&longitude=73.0479"
           "&current=temperature_2m,weather_code,is_day,precipitation&daily=sunrise,sunset"
           "&timezone=Asia%2FKarachi&forecast_days=1")
    d = get_json(url)
    cur = d["current"]
    return {
        "temp": cur["temperature_2m"],
        "code": cur["weather_code"],
        "is_day": cur["is_day"],
        "precipitation": cur.get("precipitation", 0),
        "sunrise": d["daily"]["sunrise"][0],
        "sunset": d["daily"]["sunset"][0],
    }


def fetch_contributions():
    html = get(f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "Mozilla/5.0"})
    cells = re.findall(r'data-date="(\d{4}-\d\d-\d\d)"[^>]*id="([^"]+)"', html)
    tips = dict(re.findall(r'for="([^"]+)"[^>]*>([^<]*)</tool-tip>', html))
    days = {}
    for date, cid in cells:
        m = re.match(r"(\d+|No) contribution", tips.get(cid, ""))
        days[date] = 0 if not m or m.group(1) == "No" else int(m.group(1))
    if len(days) < 300:
        raise RuntimeError("contribution calendar not parsed")
    ordered = sorted(days)
    total = sum(days.values())
    # current streak: count back from today; if today is 0, start from yesterday
    cur = 0
    seq = list(reversed(ordered))
    if days[seq[0]] == 0:
        seq = seq[1:]
    for d in seq:
        if days[d] > 0:
            cur += 1
        else:
            break
    longest = run = 0
    for d in ordered:
        run = run + 1 if days[d] > 0 else 0
        longest = max(longest, run)
    peak_day, peak = max(days.items(), key=lambda kv: kv[1])
    return {"commits": total, "streak": cur, "longest": longest, "peak": peak, "peak_day": peak_day}


def fetch_repos_and_languages():
    repos = get_json(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    public = [r for r in repos if not r.get("fork")]
    totals = {}
    for r in public:
        langs = get_json(r["languages_url"])
        for k, v in langs.items():
            totals[k] = totals.get(k, 0) + v
    s = sum(totals.values()) or 1
    shares = sorted(((k, 100 * v / s) for k, v in totals.items()), key=lambda kv: -kv[1])
    user = get_json(f"https://api.github.com/users/{USER}")
    return {"repos": user.get("public_repos", len(repos)), "languages": shares[:6]}


def fetch_commits():
    items = []
    for repo in PROJECT_REPOS:
        try:
            commits = get_json(f"https://api.github.com/repos/{USER}/{repo}/commits?per_page=8")
        except Exception:
            continue
        for c in commits:
            author = (c.get("author") or {}).get("login") or ""
            name = c["commit"]["author"]["name"]
            if author and author != USER and "sibat" not in name.lower():
                continue
            msg = c["commit"]["message"].splitlines()[0].strip()
            if msg.lower().startswith(("merge ", "rename ", "delete ")):
                continue
            items.append({"date": c["commit"]["author"]["date"], "repo": repo, "msg": msg})
    items.sort(key=lambda x: x["date"], reverse=True)
    # keep variety: at most 3 per repo
    out, per = [], {}
    for it in items:
        if per.get(it["repo"], 0) >= 3:
            continue
        per[it["repo"]] = per.get(it["repo"], 0) + 1
        out.append(it)
    return out[:6]


def scene_for(now, weather):
    code = int(weather.get("code", 0))
    raining = code in set(range(51, 68)) | set(range(80, 83)) | set(range(95, 100)) or float(weather.get("precipitation") or 0) > 0
    sunrise = dt.datetime.fromisoformat(weather["sunrise"]).replace(tzinfo=PKT)
    sunset = dt.datetime.fromisoformat(weather["sunset"]).replace(tzinfo=PKT)
    if now < sunrise - dt.timedelta(minutes=40) or now > sunset + dt.timedelta(minutes=40):
        base = "night"
    elif now < sunrise + dt.timedelta(minutes=50):
        base = "dawn"
    elif now > sunset - dt.timedelta(minutes=60):
        base = "dusk"
    else:
        base = "day"
    if raining:
        scene = "rain_night" if base == "night" else "rain_day"
    else:
        scene = base
    lamp_on = base in ("night", "dusk") or scene == "rain_day" and code >= 61
    return scene, raining, lamp_on


def short_msg(msg, limit):
    msg = msg.replace("\u2014", "-").replace("\u2013", "-").replace("\u2019", "'")
    msg = re.sub(r"\s*\(#\d+\)\s*$", "", msg)
    msg = "".join(ch for ch in msg if 32 <= ord(ch) < 127)
    if len(msg) > limit:
        cut = msg[: limit - 1]
        msg = cut.rstrip(" ,:-") + "\u2026"
    return msg


def monitor_lines(commits):
    lines = [[("$ git log --oneline", "#8B949E")]]
    for c in commits[:5]:
        repo = SHORT.get(c["repo"], c["repo"].lower())
        prefix = repo + ": "
        lines.append([(prefix, "#79C0FF"), (short_msg(c["msg"], 34 - len(prefix)), "#7EE787")])
    return lines


def books_for(languages):
    books = []
    top = languages[:5]
    max_share = max((s for _, s in top), default=1) or 1
    for name, share in top:
        h = int(round(6 + 8 * (share / max_share) ** 0.5))
        w = 4 if share >= 20 else 3
        books.append({"name": name, "share": round(share, 1), "color": LANG_COLORS.get(name, "#8B949E"), "h": h, "w": w})
    return books


def main():
    cache = load_cache()
    now = dt.datetime.now(PKT)
    errors = []

    try:
        weather = fetch_weather()
        cache["weather"] = weather
    except Exception as e:
        errors.append(f"weather: {e}")
        weather = cache.get("weather") or {"code": 0, "is_day": 0, "precipitation": 0,
                                           "sunrise": now.strftime("%Y-%m-%dT07:10"),
                                           "sunset": now.strftime("%Y-%m-%dT17:06")}
    try:
        contrib = fetch_contributions()
        cache["contrib"] = contrib
    except Exception as e:
        errors.append(f"contributions: {e}")
        contrib = cache.get("contrib") or {"commits": 1072, "streak": 5, "longest": 27, "peak": 317}
    try:
        rl = fetch_repos_and_languages()
        cache["repos_langs"] = rl
    except Exception as e:
        errors.append(f"repos: {e}")
        rl = cache.get("repos_langs") or {"repos": 24, "languages": [["TypeScript", 64.1], ["Python", 26.1], ["Java", 5.1], ["JavaScript", 2.5], ["HTML", 1.1]]}
    try:
        commits = fetch_commits()
        if len(commits) < 3:
            raise RuntimeError("too few commits")
        cache["commits"] = commits
    except Exception as e:
        errors.append(f"commits: {e}")
        commits = cache.get("commits") or []

    scene, raining, lamp_on = scene_for(now, weather)
    languages = [(n, float(s)) for n, s in rl["languages"]]
    shares = dict(languages)
    books = books_for(languages)

    with open(os.path.join(HERE, "ascii_pfp.txt")) as fh:
        art = fh.read().rstrip("\n").split("\n")

    sky_word = {"night": "night sky", "rain_night": "rainy night", "day": "daylight", "rain_day": "rain",
                "dawn": "sunrise", "dusk": "sunset"}[scene]
    studio_data = {
        "scene": scene, "raining": raining, "lamp_on": lamp_on,
        "hour": now.hour, "minute": now.minute,
        "monitor_lines": monitor_lines(commits),
        "books": books,
        "aria": (f"Pixel studio of Sibat Sajjad: the window shows Islamabad's {sky_word} at "
                 f"{now.strftime('%H:%M')} PKT, the clock reads Islamabad time, the monitor lists latest commits, "
                 f"and the shelf holds a book for each language."),
    }
    assets = os.path.join(ROOT, "assets")
    os.makedirs(assets, exist_ok=True)
    with open(os.path.join(assets, "pixel-studio.svg"), "w") as fh:
        fh.write(studio.studio_svg(studio_data))

    stats = {
        "repos": rl["repos"], "peak": contrib["peak"], "commits": contrib["commits"],
        "streak": contrib["streak"], "longest": contrib["longest"],
        "ts": shares.get("TypeScript", 0.0), "py": shares.get("Python", 0.0),
    }
    for theme in ("dark", "light"):
        svg, _ = neofetch.neofetch_svg(theme, art, stats)
        with open(os.path.join(assets, f"neofetch-{theme}.svg"), "w") as fh:
            fh.write(svg)
    with open(os.path.join(assets, "comic-cover.svg"), "w") as fh:
        fh.write(comic.cover_svg(contrib["commits"]))
    for pn in comic.PANELS:
        path = os.path.join(assets, pn["file"])
        if not os.path.exists(path):
            with open(path, "w") as fh:
                fh.write(comic.panel_svg(pn))

    cache["updated_pkt"] = now.isoformat(timespec="minutes")
    cache["scene"] = scene
    save_cache(cache)
    print(json.dumps({"time_pkt": now.strftime("%Y-%m-%d %H:%M"), "scene": scene, "raining": raining,
                      "lamp_on": lamp_on, "stats": stats, "books": books,
                      "commits": [c["repo"] + ": " + c["msg"] for c in commits[:5]],
                      "errors": errors}, indent=2))


if __name__ == "__main__":
    main()
