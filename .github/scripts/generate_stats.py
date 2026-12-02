"""Generate self-hosted GitHub stat cards (SVG) for the profile README.

Runs inside GitHub Actions with the built-in GITHUB_TOKEN, so the README never
depends on third-party stat services that rate-limit or go down.

Usage: python generate_stats.py <username> <output_dir>
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USER = sys.argv[1] if len(sys.argv) > 1 else "DanielTambon"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "dist")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

# Languages that only show up because of vendored folders (venv, build output).
IGNORED_LANGS = {"C", "C++", "Cython", "Assembly", "Batchfile", "PowerShell", "Shell", "Makefile", "Dockerfile"}

BG, PANEL, BORDER = "#0b1328", "#0f1b33", "#1f3054"
TEXT, MUTED = "#e6edf3", "#7d8aa5"
CYAN, VIOLET, GREEN, PINK, AMBER = "#22d3ee", "#a78bfa", "#34d399", "#f472b6", "#fbbf24"
SANS = "'Segoe UI', 'Inter', 'Helvetica Neue', Arial, sans-serif"
MONO = "'Cascadia Code', 'JetBrains Mono', Consolas, Menlo, 'DejaVu Sans Mono', monospace"


def graphql(query, variables=None):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    return payload["data"]


def fetch():
    data = graphql(
        """query($login: String!) {
          user(login: $login) {
            createdAt
            followers { totalCount }
            repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
              totalCount
              nodes {
                stargazerCount
                languages(first: 12, orderBy: {field: SIZE, direction: DESC}) {
                  edges { size node { name color } }
                }
              }
            }
            contributionsCollection {
              totalCommitContributions
              totalPullRequestContributions
              restrictedContributionsCount
            }
          }
        }""",
        {"login": USER},
    )["user"]

    # All-time contributions: one contributionsCollection per calendar year.
    first_year = int(data["createdAt"][:4])
    now = dt.datetime.now(dt.timezone.utc)
    total = this_year = 0
    for year in range(first_year, now.year + 1):
        start = f"{year}-01-01T00:00:00Z"
        end = now.strftime("%Y-%m-%dT%H:%M:%SZ") if year == now.year else f"{year}-12-31T23:59:59Z"
        y = graphql(
            """query($login: String!, $from: DateTime!, $to: DateTime!) {
              user(login: $login) { contributionsCollection(from: $from, to: $to) {
                contributionCalendar { totalContributions } } } }""",
            {"login": USER, "from": start, "to": end},
        )
        count = y["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        total += count
        if year == now.year:
            this_year = count

    repos = data["repositories"]["nodes"]
    cc = data["contributionsCollection"]

    # Each repo gets equal weight, split across its languages by size, so one
    # huge repo (or a committed venv) cannot drown out everything else.
    shares, colors = {}, {}
    for repo in repos:
        edges = [e for e in repo["languages"]["edges"] if e["node"]["name"] not in IGNORED_LANGS]
        size = sum(e["size"] for e in edges)
        for e in edges:
            name = e["node"]["name"]
            shares[name] = shares.get(name, 0) + e["size"] / size
            colors[name] = e["node"]["color"] or MUTED
    langs = sorted(shares.items(), key=lambda kv: -kv[1])

    return {
        "contributions": total,
        "year_contributions": this_year,
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": cc["totalPullRequestContributions"],
        "repos": data["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": data["followers"]["totalCount"],
        "langs": [(n, s, colors[n]) for n, s in langs],
        "since": first_year,
    }


def frame(w, h, title, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
<title>{escape(title)}</title>
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070d1a"/><stop offset="1" stop-color="{BG}"/></linearGradient>
<linearGradient id="accent" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient>
</defs>
<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="url(#bg)" stroke="{BORDER}"/>
<rect x="24" y="52" width="44" height="3" rx="1.5" fill="url(#accent)"/>
<text x="24" y="38" font-family="{SANS}" font-size="18" font-weight="700" fill="{TEXT}">{escape(title)}</text>
{body}
</svg>"""


ICONS = {
    # 16x16 line icons
    "contrib": '<path d="M2 12l3-4 3 2 4-6 2 2" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    "commit": '<circle cx="8" cy="8" r="3" fill="none" stroke-width="1.8"/><path d="M1 8h4M11 8h4" stroke-width="1.8" stroke-linecap="round"/>',
    "pr": '<circle cx="4" cy="3.5" r="2" fill="none" stroke-width="1.6"/><circle cx="4" cy="12.5" r="2" fill="none" stroke-width="1.6"/><circle cx="12" cy="12.5" r="2" fill="none" stroke-width="1.6"/><path d="M4 5.5v5M12 10.5V6a2 2 0 0 0-2-2H7" fill="none" stroke-width="1.6" stroke-linecap="round"/>',
    "repo": '<path d="M3 2.5h8.5a1 1 0 0 1 1 1v10H4a1 1 0 0 1-1-1zM3 11.5h9.5" fill="none" stroke-width="1.6" stroke-linejoin="round"/>',
    "star": '<path d="M8 1.8l1.9 3.9 4.3.6-3.1 3 .7 4.3L8 11.6l-3.8 2 .7-4.3-3.1-3 4.3-.6z" fill="none" stroke-width="1.5" stroke-linejoin="round"/>',
}


def stats_svg(s):
    year = dt.date.today().year
    rows = [
        ("contrib", f"Contributions (since {s['since']})", s["contributions"], CYAN),
        ("contrib", f"Contributions in {year}", s["year_contributions"], VIOLET),
        ("commit", f"Commits in {year}", s["commits"], AMBER),
        ("pr", f"Pull requests in {year}", s["prs"], GREEN),
        ("repo", "Public repositories", s["repos"], PINK),
    ]
    body = []
    for i, (icon, label, value, col) in enumerate(rows):
        y = 84 + i * 34
        delay = 0.15 * i
        body.append(
            f'<g opacity="0" transform="translate(0 6)">'
            f'<animate attributeName="opacity" from="0" to="1" begin="{delay:.2f}s" dur="0.5s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" from="0 6" to="0 0" begin="{delay:.2f}s" dur="0.5s" fill="freeze"/>'
            f'<g transform="translate(24 {y - 13})" stroke="{col}">{ICONS[icon]}</g>'
            f'<text x="52" y="{y}" font-family="{SANS}" font-size="14.5" fill="{MUTED}">{escape(label)}</text>'
            f'<text x="376" y="{y}" text-anchor="end" font-family="{MONO}" font-size="16" font-weight="700" fill="{TEXT}">{value:,}</text>'
            f"</g>"
        )
    return frame(400, 250, "GitHub Stats", "\n".join(body))


def langs_svg(langs):
    top = langs[:8]
    total = sum(s for _, s, _ in top) or 1
    body = ['<clipPath id="bar"><rect x="24" y="72" width="352" height="10" rx="5"/></clipPath>', '<g clip-path="url(#bar)">']
    x = 24.0
    for i, (name, share, color) in enumerate(top):
        w = 352 * share / total
        body.append(
            f'<rect x="{x:.2f}" y="72" height="10" width="0" fill="{color}">'
            f'<animate attributeName="width" from="0" to="{w:.2f}" begin="{0.08 * i:.2f}s" dur="0.6s" fill="freeze"/></rect>'
        )
        x += w
    body.append("</g>")
    for i, (name, share, color) in enumerate(top):
        col, row = i % 2, i // 2
        cx, cy = 24 + col * 180, 114 + row * 30
        body.append(
            f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{0.3 + 0.06 * i:.2f}s" dur="0.4s" fill="freeze"/>'
            f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{color}"/>'
            f'<text x="{cx + 18}" y="{cy}" font-family="{SANS}" font-size="14" fill="{TEXT}">{escape(name)}'
            f'<tspan fill="{MUTED}" font-family="{MONO}" font-size="12.5"> {100 * share / total:.1f}%</tspan></text></g>'
        )
    return frame(400, 250, "Most Used Languages", "\n".join(body))


def main():
    if not TOKEN:
        sys.exit("GITHUB_TOKEN is required")
    s = fetch()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stats.svg").write_text(stats_svg(s), encoding="utf-8")
    (OUT / "languages.svg").write_text(langs_svg(s["langs"]), encoding="utf-8")
    print(json.dumps({k: v for k, v in s.items() if k != "langs"}), [n for n, _, _ in s["langs"][:8]])


if __name__ == "__main__":
    main()
