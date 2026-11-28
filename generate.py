#!/usr/bin/env python3
"""Build the terminal-style profile cards (dark.svg, light.svg).

Run locally with no token to use placeholder stats, or in GitHub Actions
with GITHUB_TOKEN set to fill in live numbers for the user below.
"""
import json
import os
import urllib.request
from html import escape
from pathlib import Path

USER = "Prohaam"
HERE = Path(__file__).parent
WIDTH = 66  # characters per info line

# (key, value) pairs. A key of "" makes a blank line; a key starting with "-"
# makes a section header.
INFO = [
    ("Role", "Prompt Engineer & AI Agent Builder"),
    ("Focus", "Claude skills, AI agents, trading tools"),
    ("", ""),
    ("Languages.Programming", "Python, JavaScript, MQL5"),
    ("Languages.Real", "Persian, English"),
    ("Tools", "Claude, Claude Code, MetaTrader 5, TradingView"),
    ("", ""),
    ("Building", "EdgeJournal, a habit analyzer for MT5"),
    ("Building.Also", "Claude skills that check their own claims"),
    ("Content", "Radio BossFight, Deadlock lore shorts"),
    ("- Contact", ""),
    ("X", "@RadioBossfight"),
    ("Portfolio", f"github.com/{USER}/portfolio"),
    ("PromptBase", "promptbase.com/profile/proham"),
]

THEMES = {
    "dark": {"bg": "#0d1117", "text": "#c9d1d9", "key": "#f2b544",
             "val": "#a5d6ff", "dots": "#484f58", "art": "#e6edf3",
             "add": "#3fb950"},
    "light": {"bg": "#f6f8fa", "text": "#24292f", "key": "#9a6700",
              "val": "#0a3069", "dots": "#afb8c1", "art": "#24292f",
              "add": "#1a7f37"},
}


def api(path, token):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={"Accept": "application/vnd.github+json",
                 "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def get_stats():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return {"repos": "-", "stars": "-", "followers": "-", "commits": "-"}
    user = api(f"/users/{USER}", token)
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner", token)
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    commits = 0
    for r in repos:
        if r.get("fork"):
            continue
        try:
            contrib = api(f"/repos/{USER}/{r['name']}/contributors?per_page=100", token)
            commits += sum(c["contributions"] for c in contrib
                           if c.get("login", "").lower() == USER.lower())
        except Exception:
            pass  # empty repos return 204/409
    return {"repos": user["public_repos"], "stars": stars,
            "followers": user["followers"], "commits": commits}


def dotted(key, value):
    """'Key: ....... value' padded to WIDTH characters."""
    left, right = f". {key}:", f" {value}"
    n = max(2, WIDTH - len(left) - len(right))
    return left, " " + "." * n, right


def build(theme_name, stats):
    t = THEMES[theme_name]
    art = (HERE / "ascii.txt").read_text().splitlines()
    fs, lh = 14, 20
    x_info = 30 + 44 * 8.4 + 30
    lines = []

    title = f"{USER.lower()}@github"
    lines.append(f'<tspan fill="{t["key"]}">{title}</tspan>'
                 f'<tspan fill="{t["dots"]}"> {"-" * (WIDTH - len(title) - 1)}</tspan>')
    for key, value in INFO:
        if key == "":
            lines.append("")
        elif key.startswith("- "):
            name = key[2:]
            lines.append("")
            lines.append(f'<tspan fill="{t["key"]}">- {escape(name)}</tspan>'
                         f'<tspan fill="{t["dots"]}"> {"-" * (WIDTH - len(name) - 3)}</tspan>')
        elif key == "STATS":
            for a, b in (("Repos", "repos"), ("Stars", "stars")), \
                        (("Commits", "commits"), ("Followers", "followers")):
                half = WIDTH // 2 - 1
                parts = []
                for label, k in (a, b):
                    l, d, r = dotted(label, stats[k])
                    d = " " + "." * max(2, half - len(l) - len(r) - 1)
                    parts.append(f'<tspan fill="{t["key"]}">{escape(l)}</tspan>'
                                 f'<tspan fill="{t["dots"]}">{d}</tspan>'
                                 f'<tspan fill="{t["val"]}">{escape(r)}</tspan>')
                lines.append(f'{parts[0]}<tspan fill="{t["dots"]}"> | </tspan>{parts[1]}')
        else:
            l, d, r = dotted(key, value)
            lines.append(f'<tspan fill="{t["key"]}">{escape(l)}</tspan>'
                         f'<tspan fill="{t["dots"]}">{d}</tspan>'
                         f'<tspan fill="{t["val"]}">{escape(r)}</tspan>')

    rows = max(len(art), len(lines))
    height = 40 + rows * lh + 20
    width = int(x_info + WIDTH * 8.4 + 30)

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="ui-monospace, SFMono-Regular, '
           f'Consolas, \'Liberation Mono\', monospace" font-size="{fs}px">',
           f'<rect width="100%" height="100%" rx="12" fill="{t["bg"]}"/>',
           f'<text x="30" y="40" fill="{t["art"]}" xml:space="preserve">']
    top = 40 + max(0, (len(lines) - len(art)) // 2) * lh
    for i, row in enumerate(art):
        out.append(f'<tspan x="30" y="{top + i * lh}">{escape(row)}</tspan>')
    out.append("</text>")
    out.append(f'<text x="{x_info}" y="40" fill="{t["text"]}" xml:space="preserve">')
    for i, row in enumerate(lines):
        out.append(f'<tspan x="{x_info}" y="{40 + i * lh}">{row}</tspan>')
    out.append("</text></svg>")
    (HERE / f"{theme_name}.svg").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    try:
        s = get_stats()
    except Exception as e:  # keep the card building even if the API fails
        print("stats unavailable:", e)
        s = {"repos": "-", "stars": "-", "followers": "-", "commits": "-"}
    for name in THEMES:
        build(name, s)
    print("stats:", s)
