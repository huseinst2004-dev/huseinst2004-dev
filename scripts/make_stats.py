#!/usr/bin/env python3
"""Draws a small SVG card (repositories, stars, followers and the language mix) for a GitHub user.

Standard library only. Usage: make_stats.py USER OUTPUT.svg
It reads public, non-fork repositories through the GitHub API. Set GITHUB_TOKEN to avoid the
low unauthenticated rate limit. Languages are measured in bytes of source, like GitHub does.
"""
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

COLORS = {
    "HTML": "#e34c26", "Kotlin": "#A97BFF", "JavaScript": "#f1e05a", "Dart": "#00B4AB",
    "Python": "#3572A5", "Java": "#b07219", "Shell": "#89e051", "CSS": "#563d7c",
    "C++": "#f34b7d", "C": "#555555", "C#": "#178600", "TypeScript": "#3178c6",
    "Batchfile": "#C1F12E", "PowerShell": "#012456", "Other": "#8b949e",
}


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "profile-stats-card"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect(user):
    repos, page = [], 1
    while True:
        chunk = api(f"/users/{user}/repos?per_page=100&type=owner&page={page}")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"] and r["name"] != user]
    langs = {}
    for r in own:
        for lang, n in api(f"/repos/{user}/{r['name']}/languages").items():
            langs[lang] = langs.get(lang, 0) + n
    return {
        "repos": len(own),
        "stars": sum(r["stargazers_count"] for r in own),
        "followers": api(f"/users/{user}")["followers"],
        "langs": langs,
    }


def top_languages(langs, keep=6):
    """The biggest languages as (name, share 0..1); the rest are folded into 'Other'."""
    total = sum(langs.values()) or 1
    ranked = sorted(langs.items(), key=lambda kv: -kv[1])
    out = [(k, v / total) for k, v in ranked[:keep]]
    rest = sum(v for _, v in ranked[keep:]) / total
    if rest > 0:
        out.append(("Other", rest))
    return out


def render(user, data):
    width, bar_x, bar_w = 495, 25, 445
    langs = top_languages(data["langs"])
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="215" viewBox="0 0 {width} 215" '
        f'role="img" aria-label="GitHub summary for {escape(user)}">',
        "<style>text{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif}"
        ".t{fill:#24292f}.m{fill:#57606a}.bg{fill:#ffffff;stroke:#d0d7de}"
        "@media (prefers-color-scheme:dark){.t{fill:#e6edf3}.m{fill:#8b949e}.bg{fill:#0d1117;stroke:#30363d}}</style>",
        f'<rect class="bg" x="0.5" y="0.5" width="{width - 1}" height="214" rx="8"/>',
        f'<text class="t" x="25" y="35" font-size="16" font-weight="600">GitHub summary</text>',
    ]
    for i, (label, value) in enumerate([("Public repositories", data["repos"]), ("Stars", data["stars"]), ("Followers", data["followers"])]):
        x = 25 + i * 150
        parts.append(f'<text class="t" x="{x}" y="75" font-size="26" font-weight="600">{value}</text>')
        parts.append(f'<text class="m" x="{x}" y="95" font-size="12">{escape(label)}</text>')
    parts.append('<text class="t" x="25" y="127" font-size="13" font-weight="600">Languages by bytes of code</text>')
    x = bar_x
    for name, share in langs:
        w = max(share * bar_w, 1.0)
        parts.append(f'<rect x="{x:.1f}" y="136" width="{w:.1f}" height="10" fill="{COLORS.get(name, "#8b949e")}"/>')
        x += w
    for i, (name, share) in enumerate(langs):
        cx, cy = 25 + (i % 4) * 115, 170 + (i // 4) * 22
        parts.append(f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{COLORS.get(name, "#8b949e")}"/>')
        parts.append(f'<text class="m" x="{cx + 15}" y="{cy}" font-size="12">{escape(name)} {share * 100:.1f}%</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    user, out = sys.argv[1], sys.argv[2]
    svg = render(user, collect(user))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    print("wrote", out)


if __name__ == "__main__":
    main()
