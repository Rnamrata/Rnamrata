#!/usr/bin/env python3
"""Build the profile README stat cards as SVG files.

Reads data from the GitHub GraphQL API and writes four cards to
assets/stats/: stats.svg, streak.svg, top-langs.svg and activity.svg.
Runs in GitHub Actions (see .github/workflows/stats.yml); needs only the
standard library.

Environment:
  GITHUB_TOKEN   token for the API (the workflow's token is enough)
  GH_USER        GitHub login to report on (default: Rnamrata)
  STATS_FIXTURE  optional path to a JSON file to use instead of the API
"""
import datetime as dt
import json
import math
import os
import pathlib
import urllib.request
from html import escape

USER = os.environ.get("GH_USER", "Rnamrata")
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "stats"

BG, TITLE, ICON, TEXT, BRIGHT, MUTED = "#0b1d2b", "#62c4f0", "#4fb6e6", "#c9d6e2", "#f2f6fa", "#9fb6c9"
FONT = "'Segoe UI', Helvetica, Arial, sans-serif"


def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]


PROFILE_Q = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}"""

YEAR_Q = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""


def fetch():
    if os.environ.get("STATS_FIXTURE"):
        return json.loads(pathlib.Path(os.environ["STATS_FIXTURE"]).read_text())
    user = gql(PROFILE_Q, {"login": USER})["user"]
    today = dt.datetime.now(dt.timezone.utc)
    start = dt.datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
    days, commits_this_year = {}, 0
    cursor = start
    while cursor < today:  # the API returns at most one year per call
        end = min(cursor + dt.timedelta(days=365), today)
        cc = gql(YEAR_Q, {"login": USER, "from": cursor.isoformat(), "to": end.isoformat()})["user"]["contributionsCollection"]
        for w in cc["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
        cursor = end
    this_year = gql(YEAR_Q, {"login": USER, "from": dt.datetime(today.year, 1, 1, tzinfo=dt.timezone.utc).isoformat(),
                              "to": today.isoformat()})["user"]["contributionsCollection"]
    commits_this_year = this_year["totalCommitContributions"] + this_year["restrictedContributionsCount"]
    langs = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            name = e["node"]["name"]
            prev = langs.get(name, {"size": 0, "repos": 0, "color": e["node"]["color"] or ICON})
            prev["size"] += e["size"]
            prev["repos"] += 1
            langs[name] = prev
    return {
        "today": today.date().isoformat(),
        "stars": sum(r["stargazerCount"] for r in user["repositories"]["nodes"]),
        "commits_this_year": commits_this_year,
        "prs": user["pullRequests"]["totalCount"],
        "issues": user["issues"]["totalCount"],
        "contributed_to": user["repositoriesContributedTo"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "days": days,
        "langs": langs,
    }


def card(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}"><rect width="{w}" height="{h}" rx="8" fill="{BG}"/>'
            f'<text x="25" y="35" font-size="18" font-weight="600" fill="{TITLE}">{escape(title)}</text>'
            f'{body}</svg>\n')


def fmt(n):
    return f"{n / 1000:.1f}k" if n >= 10000 else f"{n:,}"


def stats_card(d):
    rows = [("Total stars", d["stars"]), (f"Commits in {d['today'][:4]}", d["commits_this_year"]),
            ("Pull requests", d["prs"]), ("Issues", d["issues"]), ("Contributed to", d["contributed_to"])]
    body = ""
    for i, (label, val) in enumerate(rows):
        y = 72 + i * 25
        body += (f'<circle cx="32" cy="{y - 5}" r="4" fill="{ICON}"/>'
                 f'<text x="45" y="{y}" font-size="14" fill="{TEXT}">{label}:</text>'
                 f'<text x="230" y="{y}" font-size="14" font-weight="700" fill="{BRIGHT}">{fmt(val)}</text>')
    year = d["today"][:4]
    total = sum(v for k, v in d["days"].items() if k.startswith(year))
    body += (f'<circle cx="370" cy="105" r="48" fill="none" stroke="{ICON}" stroke-opacity="0.25" stroke-width="7"/>'
             f'<circle cx="370" cy="105" r="48" fill="none" stroke="{TITLE}" stroke-width="7"/>'
             f'<text x="370" y="112" font-size="22" font-weight="700" fill="{BRIGHT}" text-anchor="middle">{fmt(total)}</text>'
             f'<text x="370" y="175" font-size="12" fill="{MUTED}" text-anchor="middle">contributions in {year}</text>')
    return card(467, 195, f"{USER}'s GitHub stats", body)


def streaks(days, today):
    dates = sorted(days)
    longest = run = 0
    for day in dates:
        run = run + 1 if days[day] > 0 else 0
        longest = max(longest, run)
    cur = 0
    d = dt.date.fromisoformat(today)
    if days.get(today, 0) == 0:  # today may still be empty; the streak is alive if yesterday counted
        d -= dt.timedelta(days=1)
    while days.get(d.isoformat(), 0) > 0:
        cur += 1
        d -= dt.timedelta(days=1)
    return cur, longest


def streak_card(d):
    cur, longest = streaks(d["days"], d["today"])
    cols = [(f"{sum(d['days'].values()):,}", "Total contributions"),
            (str(cur), "Current streak"), (str(longest), "Longest streak")]
    body = ""
    for i, (num, label) in enumerate(cols):
        x = 78 + i * 156
        big = i == 1
        if big:
            body += f'<circle cx="{x}" cy="98" r="40" fill="none" stroke="{ICON}" stroke-width="5"/>'
        body += (f'<text x="{x}" y="{107 if big else 104}" font-size="{26 if big else 24}" font-weight="700" '
                 f'fill="{BRIGHT}" text-anchor="middle">{num}</text>'
                 f'<text x="{x}" y="165" font-size="13" fill="{TITLE if big else TEXT}" text-anchor="middle">{label}</text>')
        if i:
            body += f'<line x1="{x - 78}" y1="60" x2="{x - 78}" y2="170" stroke="{MUTED}" stroke-opacity="0.3"/>'
    body += f'<text x="234" y="186" font-size="10" fill="{MUTED}" text-anchor="middle">streaks in days · updated {d["today"]}</text>'
    return card(467, 195, "Contribution streak", body)


def lang_score(v):
    # Weight by sqrt(bytes) x repos using the language, so one repo with large
    # files (e.g. notebooks with saved outputs) cannot dominate the card.
    return math.sqrt(v["size"]) * v.get("repos", 1)


def langs_card(d):
    scored = {name: dict(v, score=lang_score(v)) for name, v in d["langs"].items()}
    top = sorted(scored.items(), key=lambda kv: -kv[1]["score"])[:8]
    total = sum(v["score"] for _, v in top) or 1
    body, x = "", 25.0
    for name, v in top:
        w = 300 * v["score"] / total
        body += f'<rect x="{x:.1f}" y="52" width="{w:.1f}" height="8" fill="{v["color"]}"/>'
        x += w
    body = f'<clipPath id="bar"><rect x="25" y="52" width="300" height="8" rx="4"/></clipPath><g clip-path="url(#bar)">{body}</g>'
    for i, (name, v) in enumerate(top):
        cx, cy = 30 + (i % 2) * 170, 88 + (i // 2) * 25
        body += (f'<circle cx="{cx}" cy="{cy - 4}" r="5" fill="{v["color"]}"/>'
                 f'<text x="{cx + 12}" y="{cy}" font-size="12" fill="{TEXT}">{escape(name)} '
                 f'<tspan fill="{MUTED}">{100 * v["score"] / total:.1f}%</tspan></text>')
    return card(350, 195, "Most used languages", body)


def activity_card(d):
    end = dt.date.fromisoformat(d["today"])
    series = [(end - dt.timedelta(days=30 - i)) for i in range(31)]
    vals = [d["days"].get(day.isoformat(), 0) for day in series]
    w, h, left, right, top, bottom = 1000, 300, 60, 30, 60, 250
    peak = max(max(vals), 1)
    step = max(1, -(-peak // 4))
    ymax = step * 4
    sx = lambda i: left + i * (w - left - right) / 30
    sy = lambda v: bottom - v * (bottom - top) / ymax
    body = ""
    for k in range(5):
        y = sy(k * step)
        body += (f'<line x1="{left}" y1="{y:.1f}" x2="{w - right}" y2="{y:.1f}" stroke="{MUTED}" stroke-opacity="0.15"/>'
                 f'<text x="{left - 10}" y="{y + 4:.1f}" font-size="11" fill="{MUTED}" text-anchor="end">{k * step}</text>')
    for i, day in enumerate(series):
        if i % 5 == 0 or i == 30:
            body += f'<text x="{sx(i):.1f}" y="{bottom + 22}" font-size="11" fill="{MUTED}" text-anchor="middle">{day.strftime("%b %d")}</text>'
    pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(vals))
    body += (f'<polygon points="{sx(0):.1f},{bottom} {pts} {sx(30):.1f},{bottom}" fill="{ICON}" fill-opacity="0.18"/>'
             f'<polyline points="{pts}" fill="none" stroke="{ICON}" stroke-width="2.5" stroke-linejoin="round"/>')
    body += "".join(f'<circle cx="{sx(i):.1f}" cy="{sy(v):.1f}" r="3.5" fill="{TITLE}"/>' for i, v in enumerate(vals))
    return card(w, h, "Contributions in the last 31 days", body)


def main():
    data = fetch()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in [("stats", stats_card), ("streak", streak_card), ("top-langs", langs_card), ("activity", activity_card)]:
        (OUT / f"{name}.svg").write_text(fn(data))
        print(f"wrote assets/stats/{name}.svg")


if __name__ == "__main__":
    main()
