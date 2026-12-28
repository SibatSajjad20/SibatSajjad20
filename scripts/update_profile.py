#!/usr/bin/env python3
"""Refresh the live parts of Sibat Sajjad's terminal profile README.

Pure Python stdlib. Rewrites:
  assets/neofetch-dark.svg / neofetch-light.svg   GitHub stats + recent commits
  assets/projects-head-dark.svg / projects-head-light.svg
  assets/project-<slug>-dark.svg / project-<slug>-light.svg

Every network source falls back to data/profile_cache.json, so a failed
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

import neofetch  # noqa: E402
import terminal_sections as ts  # noqa: E402

USER = "SibatSajjad20"
PKT = ZoneInfo("Asia/Karachi")
CACHE = os.path.join(ROOT, "data", "profile_cache.json")
UA = {"User-Agent": "sibat-profile-readme-updater", "Accept": "application/vnd.github+json"}

FEATURED = [p["repo"] for p in ts.PROJECTS]

# Named clients that must not appear on the public profile.
CLIENT_NAMES = [
    "sardar's mall", "sardars mall", "sardar", "sp builders",
]
SECRET_RE = re.compile(
    r"(ghp_[A-Za-z0-9]{10,}|github_pat_[A-Za-z0-9_]{10,}|sk-[A-Za-z0-9]{10,}|"
    r"AKIA[0-9A-Z]{12,}|xox[baprs]-|-----BEGIN |"
    r"(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*\S+)",
    re.I,
)


def get(url, headers=None, timeout=20):
    hdrs = dict(headers or UA)
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        hdrs["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=hdrs)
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
    tmp = CACHE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, CACHE)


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


def sanitize_msg(msg):
    msg = (msg or "").splitlines()[0].strip() if msg else ""
    msg = msg.replace("\u2014", "-").replace("\u2013", "-").replace("\u2019", "'")
    msg = re.sub(r"\s*\(#\d+\)\s*$", "", msg)
    msg = "".join(ch for ch in msg if 32 <= ord(ch) < 127)
    msg = re.sub(r"\s+", " ", msg).strip()
    low = msg.lower()
    if any(name in low for name in CLIENT_NAMES):
        return None
    if SECRET_RE.search(msg):
        return None
    if not msg:
        return None
    return msg


def fetch_repo_commits(repo, max_pages=12):
    items = []
    for page in range(1, max_pages + 1):
        batch = get_json(
            f"https://api.github.com/repos/{USER}/{repo}/commits?per_page=100&page={page}"
        )
        if not isinstance(batch, list) or not batch:
            break
        items.extend(batch)
        if len(batch) < 100:
            break
    return items


def commit_day(c):
    raw = c["commit"]["committer"]["date"]
    return dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(PKT)


def weekly_buckets(commits, today, weeks=16):
    counts = [0] * weeks
    start = today - dt.timedelta(days=7 * weeks - 1)
    for c in commits:
        day = commit_day(c).date()
        if day < start or day > today:
            continue
        idx = (day - start).days // 7
        if 0 <= idx < weeks:
            counts[idx] += 1
    return counts


def display_date(when):
    return when.strftime("%d %b %Y")


def fetch_project(repo, today):
    commits = fetch_repo_commits(repo)
    if not commits:
        raise RuntimeError(f"no commits for {repo}")
    langs_raw = get_json(f"https://api.github.com/repos/{USER}/{repo}/languages")
    total = sum(langs_raw.values()) or 1
    langs = sorted(((k, 100 * v / total) for k, v in langs_raw.items()), key=lambda kv: -kv[1])
    newest = max(commit_day(c) for c in commits)
    return {
        "langs": [[k, round(v, 1)] for k, v in langs],
        "last": display_date(newest),
        "last_iso": newest.isoformat(timespec="seconds"),
        "weeks": weekly_buckets(commits, today),
    }


def recent_from_commits(repo, commits):
    out = []
    for c in commits:
        msg = c["commit"]["message"].splitlines()[0].strip()
        if msg.lower().startswith(("merge ", "rename ", "delete ")):
            continue
        clean = sanitize_msg(msg)
        if not clean:
            continue
        author = (c.get("author") or {}).get("login") or ""
        name = ((c.get("commit") or {}).get("author") or {}).get("name") or ""
        if author and author != USER and "sibat" not in name.lower() and author != "Grok-Bot":
            continue
        when = commit_day(c)
        out.append({
            "sha": c["sha"][:7],
            "repo": repo,
            "msg": clean,
            "date": when.isoformat(timespec="seconds"),
        })
    return out


def pick_recent(by_repo, now=None):
    """Newest commits, at most 3 per repo, and one slot for each featured repo
    that has a commit in the last 45 days so one busy repo cannot hide the others."""
    items = []
    for repo, commits in by_repo.items():
        items.extend(recent_from_commits(repo, commits))
    items.sort(key=lambda x: x["date"], reverse=True)
    now = now or dt.datetime.now(PKT)
    chosen = []
    seen = set()
    for repo in FEATURED:
        mine = [it for it in items if it["repo"] == repo]
        if not mine:
            continue
        when = dt.datetime.fromisoformat(mine[0]["date"])
        if (now - when).days <= 45:
            chosen.append(mine[0])
            seen.add(mine[0]["sha"] + repo)
    per = {}
    for it in chosen:
        per[it["repo"]] = per.get(it["repo"], 0) + 1
    for it in items:
        if len(chosen) >= 6:
            break
        key = it["sha"] + it["repo"]
        if key in seen:
            continue
        if per.get(it["repo"], 0) >= 3:
            continue
        per[it["repo"]] = per.get(it["repo"], 0) + 1
        chosen.append(it)
        seen.add(key)
    chosen.sort(key=lambda x: x["date"], reverse=True)
    return chosen[:6]


def write(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(text)
    os.replace(tmp, path)


def main():
    cache = load_cache()
    now = dt.datetime.now(PKT)
    today = now.date()
    errors = []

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
        rl = cache.get("repos_langs") or {
            "repos": 24,
            "languages": [["TypeScript", 64.1], ["Python", 26.1]],
        }

    projects = dict(cache.get("projects") or {})
    raw_commits = {}
    for repo in FEATURED:
        try:
            commits = fetch_repo_commits(repo)
            if not commits:
                raise RuntimeError("empty commit list")
            raw_commits[repo] = commits
            langs_raw = get_json(f"https://api.github.com/repos/{USER}/{repo}/languages")
            total = sum(langs_raw.values()) or 1
            langs = sorted(((k, 100 * v / total) for k, v in langs_raw.items()), key=lambda kv: -kv[1])
            newest = max(commit_day(c) for c in commits)
            projects[repo] = {
                "langs": [[k, round(v, 1)] for k, v in langs],
                "last": display_date(newest),
                "last_iso": newest.isoformat(timespec="seconds"),
                "weeks": weekly_buckets(commits, today),
            }
        except Exception as e:
            errors.append(f"{repo}: {e}")
            if repo not in projects:
                errors.append(f"{repo}: no cached project data")

    if raw_commits and len(raw_commits) == len(FEATURED):
        recent = pick_recent(raw_commits)
        if len(recent) < 3:
            errors.append("recent commits: too few usable commits, keeping cache")
            recent = cache.get("recent") or recent
        else:
            cache["recent"] = recent
    else:
        errors.append("recent commits: incomplete fetch, keeping cache")
        recent = cache.get("recent") or []
        # refresh week buckets from cache dates? keep cached project weeks

    cache["projects"] = projects

    with open(os.path.join(HERE, "ascii_pfp.txt")) as fh:
        art = fh.read().rstrip("\n").split("\n")

    shares = dict((n, float(s)) for n, s in rl["languages"])
    stats = {
        "repos": rl["repos"], "peak": contrib["peak"], "commits": contrib["commits"],
        "streak": contrib["streak"], "longest": contrib["longest"],
        "ts": shares.get("TypeScript", 0.0), "py": shares.get("Python", 0.0),
    }

    assets = os.path.join(ROOT, "assets")
    os.makedirs(assets, exist_ok=True)
    for theme in ("dark", "light"):
        svg, _ = neofetch.neofetch_svg(theme, art, stats)
        svg = ts.attach_recent(svg, theme, recent)
        write(os.path.join(assets, f"neofetch-{theme}.svg"), svg)
        write(os.path.join(assets, f"projects-head-{theme}.svg"), ts.header_svg(theme, len(ts.PROJECTS)))
        for p in ts.PROJECTS:
            data = projects.get(p["repo"]) or {"langs": [], "last": "", "weeks": [0] * 16}
            write(os.path.join(assets, f"project-{p['slug']}-{theme}.svg"), ts.card_svg(theme, p, data))

    cache["updated_pkt"] = now.isoformat(timespec="minutes")
    # drop studio-only keys if present
    for k in ("weather", "scene"):
        cache.pop(k, None)
    save_cache(cache)
    print(json.dumps({
        "time_pkt": now.strftime("%Y-%m-%d %H:%M"),
        "stats": stats,
        "recent": [c["sha"] + " " + c["repo"] + ": " + c["msg"] for c in recent],
        "projects": {k: {"last": v.get("last"), "weeks": v.get("weeks"), "langs": v.get("langs", [])[:3]}
                     for k, v in projects.items()},
        "errors": errors,
    }, indent=2))


if __name__ == "__main__":
    main()
