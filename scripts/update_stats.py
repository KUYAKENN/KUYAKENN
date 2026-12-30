#!/usr/bin/env python3
"""Generate assets/stats-2026.svg: this year's GitHub contributions for KUYAKENN.

Data comes only from the GitHub API (GraphQL contributionsCollection for the
current year, Jan 1 -> now,).
Uses GH_STATS_TOKEN if set (needed to count private contributions), otherwise
GITHUB_TOKEN / GH_TOKEN.
"""
import json, os, sys, urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GH_STATS_USER", "KUYAKENN")
OUT = os.environ.get("GH_STATS_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "stats-2026.svg"))
TOKEN = os.environ.get("GH_STATS_TOKEN") or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
if not TOKEN:
    sys.exit("No token: set GH_STATS_TOKEN or GITHUB_TOKEN")

now = datetime.now(timezone.utc)
YEAR = int(os.environ.get("GH_STATS_YEAR", now.year))
frm = f"{YEAR}-01-01T00:00:00Z"
to = now.strftime("%Y-%m-%dT%H:%M:%SZ") if YEAR == now.year else f"{YEAR}-12-31T23:59:59Z"

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      restrictedContributionsCount
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      commitContributionsByRepository(maxRepositories: 100) { repository { nameWithOwner } }
      issueContributionsByRepository(maxRepositories: 100) { repository { nameWithOwner } }
      pullRequestContributionsByRepository(maxRepositories: 100) { repository { nameWithOwner } }
      pullRequestReviewContributionsByRepository(maxRepositories: 100) { repository { nameWithOwner } }
      repositoryContributions(first: 100) { nodes { repository { nameWithOwner } } }
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount weekday } } }
    }
  }
}
"""

HEADERS = {"Authorization": f"bearer {TOKEN}", "User-Agent": "kuyakenn-stats"}

def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={**HEADERS, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit("GraphQL errors: " + json.dumps(data["errors"]))
    return data["data"]

c = gql(QUERY, {"login": USER, "from": frm, "to": to})["user"]["contributionsCollection"]
cal = c["contributionCalendar"]
days = [d for w in cal["weeks"] for d in w["contributionDays"] if d["date"].startswith(str(YEAR))]
total = cal["totalContributions"]
private = c["restrictedContributionsCount"]

# Streaks within the year
longest = run = 0
for d in days:
    run = run + 1 if d["contributionCount"] > 0 else 0
    longest = max(longest, run)
current = 0
seq = list(days)
if seq and seq[-1]["contributionCount"] == 0:
    seq = seq[:-1]  # today may not be over yet
for d in reversed(seq):
    if d["contributionCount"] > 0:
        current += 1
    else:
        break
active_days = sum(1 for d in days if d["contributionCount"] > 0)

repos = set()
for k in ("commitContributionsByRepository", "issueContributionsByRepository",
          "pullRequestContributionsByRepository", "pullRequestReviewContributionsByRepository"):
    repos.update(x["repository"]["nameWithOwner"] for x in c[k])
repos.update(n["repository"]["nameWithOwner"] for n in c["repositoryContributions"]["nodes"])

commits, prs = c["totalCommitContributions"], c["totalPullRequestContributions"]
issues = c["totalIssueContributions"]
reviews = c["totalPullRequestReviewContributions"]

monthly = [0] * 12
for d in days:
    monthly[int(d["date"][5:7]) - 1] += d["contributionCount"]

# ---------- SVG ----------
def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def fmt(n):
    return f"{n:,}"

W, H = 880, 400
FONT = "Segoe UI, Ubuntu, Helvetica, Arial, sans-serif"
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
p = []
p.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{YEAR} at a glance: {fmt(total)} contributions">')
p.append(f'''<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#081F4D"/><stop offset="0.6" stop-color="#0B2A66"/><stop offset="1" stop-color="#0E3A8A"/></linearGradient>
<linearGradient id="acc" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1665FF"/><stop offset="1" stop-color="#1CC8F2"/></linearGradient>
<linearGradient id="bar" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#1665FF"/><stop offset="1" stop-color="#1CC8F2"/></linearGradient>
<radialGradient id="glow" cx="0.9" cy="0.1" r="0.6"><stop offset="0" stop-color="#1CC8F2" stop-opacity="0.22"/><stop offset="1" stop-color="#1CC8F2" stop-opacity="0"/></radialGradient>
<clipPath id="clip"><rect width="{W}" height="{H}" rx="14"/></clipPath>
</defs>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="url(#bg)" stroke="#1665FF" stroke-opacity="0.45"/>
<rect width="{W}" height="{H}" rx="14" fill="url(#glow)"/>
<g font-family="{FONT}">
<text x="28" y="44" font-size="22" font-weight="700" fill="#FFFFFF">{YEAR} at a glance</text>
<rect x="29" y="54" width="48" height="3" rx="1.5" fill="url(#acc)"/>
<text x="{W-28}" y="44" font-size="12" fill="#9FB0C9" text-anchor="end">Jan 1 – {month_names[int(days[-1]["date"][5:7])-1]} {int(days[-1]["date"][8:])} · {"includes" if private > 0 else "public"} contributions{" only" if private == 0 else ""}</text>
''')

tiles = [
    (fmt(commits), "Commits"),
    (fmt(prs), "Pull requests"),
    (fmt(issues), "Issues"),
    (fmt(reviews), "Code reviews"),
    (fmt(len(repos)), "Public repos contributed to"),
    (fmt(private), "Private contributions"),
]
p.append(f'<text x="28" y="118" font-size="52" font-weight="800" fill="#1CC8F2">{fmt(total)}</text>')
p.append(f'<text x="30" y="142" font-size="13" fill="#DCE8FA">Total contributions in {YEAR}</text>')
p.append(f'<text x="30" y="160" font-size="11" fill="#9FB0C9">{active_days} active days</text>')

tx0, ty0, tw, th, gap = 250, 70, 196, 62, 10
for i, (val, label) in enumerate(tiles):
    x = tx0 + (i % 3) * (tw + gap)
    y = ty0 + (i // 3) * (th + gap)
    p.append(f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="9" fill="#061838" fill-opacity="0.55" stroke="#1CC8F2" stroke-opacity="0.18"/>')
    p.append(f'<text x="{x+14}" y="{y+30}" font-size="24" font-weight="700" fill="#FFFFFF">{esc(val)}</text>')
    p.append(f'<text x="{x+14}" y="{y+49}" font-size="12" fill="#A9B8D0">{esc(label)}</text>')

sy = 214
for i, (val, label) in enumerate([(current, "Current streak"), (longest, f"Longest in {YEAR}")]):
    x = 28 + i * 106
    p.append(f'<rect x="{x}" y="{sy}" width="98" height="70" rx="9" fill="#061838" fill-opacity="0.55" stroke="#1CC8F2" stroke-opacity="0.18"/>')
    p.append(f'<text x="{x+49}" y="{sy+34}" font-size="26" font-weight="700" fill="#1CC8F2" text-anchor="middle">{val}</text>')
    p.append(f'<text x="{x+49}" y="{sy+52}" font-size="9.5" fill="#A9B8D0" text-anchor="middle">{esc(label)}</text>')
    p.append(f'<text x="{x+49}" y="{sy+63}" font-size="9.5" fill="#A9B8D0" text-anchor="middle">(days)</text>')

hx, hy, cell, step = 250, 226, 8.5, 11
levels = ["#0E2C5E", "#13408F", "#1665FF", "#1A96D8", "#1CC8F2"]
def level(n):
    if n == 0: return levels[0]
    if n <= 2: return levels[1]
    if n <= 5: return levels[2]
    if n <= 10: return levels[3]
    return levels[4]
p.append(f'<text x="{hx}" y="{hy-8}" font-size="12" font-weight="600" fill="#DCE8FA">{YEAR} contribution calendar</text>')
weeks = cal["weeks"]
seen = set()
for wi, w in enumerate(weeks):
    for d in w["contributionDays"]:
        if not d["date"].startswith(str(YEAR)):
            continue
        x = hx + wi * step
        y = hy + d["weekday"] * step
        m = int(d["date"][5:7])
        if m not in seen and int(d["date"][8:]) <= 7:
            p.append(f'<text x="{x}" y="{hy + 7*step + 12}" font-size="9.5" fill="#8893A4">{month_names[m-1]}</text>')
            seen.add(m)
        p.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{level(d["contributionCount"])}"><title>{d["date"]}: {d["contributionCount"]}</title></rect>')

bx, by, bw, bh = 28, 318, 204, 42
p.append(f'<text x="{bx}" y="{by-8}" font-size="11" font-weight="600" fill="#DCE8FA">By month</text>')
mx = max(monthly) or 1
slot = bw / 12
for i, v in enumerate(monthly):
    h = round(bh * v / mx, 1)
    x = bx + i * slot + 2
    p.append(f'<rect x="{x:.1f}" y="{by + bh - h:.1f}" width="{slot-4:.1f}" height="{h}" rx="1.5" fill="url(#bar)"><title>{month_names[i]}: {v}</title></rect>')
    p.append(f'<text x="{x + (slot-4)/2:.1f}" y="{by + bh + 11}" font-size="7" fill="#8893A4" text-anchor="middle">{month_names[i][0]}</text>')

notes = []
if private > 0:
    notes.append("Total and calendar include private contributions; commits, pull requests, issues and reviews are public counts.")
notes.append("Updated daily by GitHub Actions.")
p.append(f'<text x="28" y="{H-16}" font-size="10.5" fill="#8893A4">{esc(" ".join(notes))}</text>')
p.append(f'<g clip-path="url(#clip)"><rect x="0" y="{H-5}" width="{W}" height="5" fill="url(#acc)"/></g>')
p.append('</g></svg>')

os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(p) + "\n")

print(json.dumps({
    "year": YEAR, "totalContributions": total, "privateContributions": private,
    "commits": commits,     "pullRequests": prs,     "issues": issues, "codeReviews": reviews, "reposContributedTo": len(repos), "repos": sorted(repos),
    "currentStreak": current, "longestStreak": longest, "activeDays": active_days,
    "monthly": dict(zip(month_names, monthly)),
}, indent=1))


# ---------- Self-hosted stats + streak cards (replace third-party images) ----------
ASSETS = os.path.dirname(os.path.abspath(OUT))

def _mdy(date, year=True):
    dt = datetime.strptime(date, "%Y-%m-%d")
    s = dt.strftime("%b ") + str(dt.day)
    return s + dt.strftime(", %Y") if year else s

created = gql('query($login: String!) { user(login: $login) { createdAt } }', {"login": USER})["user"]["createdAt"][:10]

all_days = {}
for y in range(int(created[:4]), YEAR + 1):
    y_from = f"{y}-01-01T00:00:00Z"
    y_to = to if y == YEAR else f"{y}-12-31T23:59:59Z"
    yc = gql(QUERY, {"login": USER, "from": y_from, "to": y_to})["user"]["contributionsCollection"]["contributionCalendar"]
    for w in yc["weeks"]:
        for d in w["contributionDays"]:
            if d["date"].startswith(str(y)) and d["date"] <= to[:10]:
                all_days[d["date"]] = d["contributionCount"]
all_seq = sorted(all_days)
all_total = sum(all_days.values())

best_len, best_start, best_end = 0, None, None
run, run_start = 0, None
for dt in all_seq:
    if all_days[dt] > 0:
        if run == 0:
            run_start = dt
        run += 1
        if run > best_len:
            best_len, best_start, best_end = run, run_start, dt
    else:
        run = 0
cur_seq = list(all_seq)
if cur_seq and all_days[cur_seq[-1]] == 0:
    cur_seq = cur_seq[:-1]  # today may not be over yet
cur_len = 0
for dt in reversed(cur_seq):
    if all_days[dt] > 0:
        cur_len += 1
    else:
        break
cur_start = cur_seq[-cur_len] if cur_len else None
cur_end = cur_seq[-1] if cur_seq else None

FONT2 = "&quot;Segoe UI&quot;, Ubuntu, Helvetica, Arial, sans-serif"
CARD_BG = "#081F4D"

# Stats card: this year's numbers, no rank.
sw, sh = 450, 195
rows = [
    ("Total contributions", total),
    ("Commits", commits),
    ("Pull requests", prs),
    ("Issues", issues),
    ("Code reviews", reviews),
]
icons = [
    '<path d="M8 1.5l1.9 3.9 4.3.6-3.1 3 .7 4.3L8 11.3l-3.8 2 .7-4.3-3.1-3 4.3-.6z"/>',
    '<circle cx="8" cy="8" r="3.2" fill="none" stroke="#1665FF" stroke-width="1.8"/><path d="M8 1.2v3.6M8 11.2v3.6" stroke="#1665FF" stroke-width="1.8" stroke-linecap="round"/>',
    '<circle cx="4" cy="3.5" r="1.8" fill="none" stroke="#1665FF" stroke-width="1.5"/><circle cx="4" cy="12.5" r="1.8" fill="none" stroke="#1665FF" stroke-width="1.5"/><circle cx="12" cy="12.5" r="1.8" fill="none" stroke="#1665FF" stroke-width="1.5"/><path d="M4 5.3v5.4M12 10.7V7.5A2.5 2.5 0 0 0 9.5 5H7.2" fill="none" stroke="#1665FF" stroke-width="1.5" stroke-linecap="round"/><path d="M8.4 3.4L6.6 5l1.8 1.6" fill="none" stroke="#1665FF" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
    '<circle cx="8" cy="8" r="6" fill="none" stroke="#1665FF" stroke-width="1.7"/><circle cx="8" cy="8" r="2" />',
    '<path d="M2.2 3.2A1.7 1.7 0 0 1 3.9 1.5h8.2a1.7 1.7 0 0 1 1.7 1.7v5.2a1.7 1.7 0 0 1-1.7 1.7H7.2L4 13.4v-3.3h-.1a1.7 1.7 0 0 1-1.7-1.7z"/><path d="M5 5.2h6M5 7.4h4" stroke="#081F4D" stroke-width="1.1" stroke-linecap="round"/>',
]
sp = []
sp.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{sw}" height="{sh}" viewBox="0 0 {sw} {sh}" role="img" aria-label="{YEAR} GitHub stats: {fmt(total)} contributions, no rank">')
sp.append(f'<rect x="0.5" y="0.5" width="{sw-1}" height="{sh-1}" rx="6" fill="{CARD_BG}" stroke="#1665FF" stroke-opacity="0.35"/>')
sp.append(f'<g font-family="{FONT2}">')
sp.append(f'<text x="25" y="35" font-size="18" font-weight="600" fill="#1CC8F2">{YEAR} GitHub Stats</text>')
for i, ((label, val), icon) in enumerate(zip(rows, icons)):
    y = 62 + i * 25
    sp.append(f'<g transform="translate(25 {y-12}) scale(0.95)" fill="#1665FF">{icon}</g>')
    sp.append(f'<text x="50" y="{y}" font-size="14" font-weight="600" fill="#EEF4FB">{esc(label)}</text>')
    sp.append(f'<text x="{sw-28}" y="{y}" font-size="14" font-weight="700" fill="#FFFFFF" text-anchor="end">{fmt(val)}</text>')
sp.append('</g></svg>')
with open(os.path.join(ASSETS, "github-stats.svg"), "w", encoding="utf-8") as f:
    f.write("\n".join(sp) + "\n")

# Streak card: all-time totals and streaks, same layout as before.
kw, kh = 495, 195
if cur_len:
    cur_range = _mdy(cur_start, False) + " - " + _mdy(cur_end, False) if cur_start != cur_end else _mdy(cur_start, False)
else:
    cur_range = "No current streak"
long_range = (_mdy(best_start, True) + " - " + _mdy(best_end, True)) if best_len else "-"
fire = "M 1.5 0.67 C 1.5 0.67 2.24 3.32 2.24 5.47 C 2.24 7.53 0.89 9.2 -1.17 9.2 C -3.23 9.2 -4.79 7.53 -4.79 5.47 L -4.76 5.11 C -6.78 7.51 -8 10.62 -8 13.99 C -8 18.41 -4.42 22 0 22 C 4.42 22 8 18.41 8 13.99 C 8 8.6 5.41 3.79 1.5 0.67 Z M -0.29 19 C -2.07 19 -3.51 17.6 -3.51 15.86 C -3.51 14.24 -2.46 13.1 -0.7 12.74 C 1.07 12.38 2.9 11.53 3.92 10.16 C 4.31 11.45 4.51 12.81 4.51 14.2 C 4.51 16.85 2.36 19 -0.29 19 Z"
kp = []
kp.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{kw}" height="{kh}" viewBox="0 0 {kw} {kh}" role="img" aria-label="GitHub streak: {fmt(all_total)} total contributions, current streak {cur_len} days, longest streak {best_len} days">')
kp.append(f'<rect x="0.5" y="0.5" width="{kw-1}" height="{kh-1}" rx="4.5" fill="{CARD_BG}"/>')
kp.append('<line x1="165" y1="28" x2="165" y2="170" stroke="#E4E2E2" stroke-opacity="0.8"/>')
kp.append('<line x1="330" y1="28" x2="330" y2="170" stroke="#E4E2E2" stroke-opacity="0.8"/>')
kp.append(f'<g font-family="{FONT2}" text-anchor="middle">')
kp.append(f'<text x="82.5" y="80" font-size="28" font-weight="700" fill="#FFFFFF">{fmt(all_total)}</text>')
kp.append('<text x="82.5" y="116" font-size="14" fill="#EEF4FB">Total Contributions</text>')
kp.append(f'<text x="82.5" y="146" font-size="12" fill="#8893A4">{esc(_mdy(created))} - Present</text>')
kp.append('<circle cx="247.5" cy="71" r="40" fill="none" stroke="#1CC8F2" stroke-width="5"/>')
kp.append(f'<g transform="translate(247.5 19.5)"><circle cx="0" cy="11" r="12" fill="{CARD_BG}"/><path d="{fire}" fill="#1665FF"/></g>')
kp.append(f'<text x="247.5" y="80" font-size="28" font-weight="700" fill="#FFFFFF">{cur_len}</text>')
kp.append('<text x="247.5" y="140" font-size="14" font-weight="700" fill="#1CC8F2">Current Streak</text>')
kp.append(f'<text x="247.5" y="166" font-size="12" fill="#8893A4">{esc(cur_range)}</text>')
kp.append(f'<text x="412.5" y="80" font-size="28" font-weight="700" fill="#FFFFFF">{best_len}</text>')
kp.append('<text x="412.5" y="116" font-size="14" fill="#EEF4FB">Longest Streak</text>')
kp.append(f'<text x="412.5" y="146" font-size="12" fill="#8893A4">{esc(long_range)}</text>')
kp.append('</g></svg>')
with open(os.path.join(ASSETS, "streak.svg"), "w", encoding="utf-8") as f:
    f.write("\n".join(kp) + "\n")

print(json.dumps({
    "allTimeContributions": all_total,
    "allTimeCurrentStreak": cur_len, "currentStreakRange": cur_range,
    "allTimeLongestStreak": best_len, "longestStreakRange": long_range,
    "accountCreated": created,
}, indent=1))

