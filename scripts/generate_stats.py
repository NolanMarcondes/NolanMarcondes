"""Build assets/languages.svg: which languages Nolan's repositories are written in.

Each repository counts once, under its main language. Build-script languages
(Makefile, CMake, ...) are skipped so a C++ game is not counted as "Makefile".
With a STATS_TOKEN secret (a personal token), private repositories are counted
too, by language only; their names never appear in the image.
"""
import json
import math
import os
import sys
import urllib.request

LOGIN = os.environ.get("GITHUB_LOGIN", "NolanMarcondes")
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/languages.svg"
PRIVATE_TOKEN = os.environ.get("STATS_TOKEN", "").strip()
TOKEN = PRIVATE_TOKEN or os.environ.get("GITHUB_TOKEN", "").strip()

BUILD_LANGS = {"Makefile", "CMake", "Batchfile", "Dockerfile", "Shell", "PowerShell", "Procfile"}
COLORS = {
    "C#": "#178600", "Python": "#3572A5", "C++": "#f34b7d", "C": "#555555",
    "Java": "#b07219", "TypeScript": "#3178c6", "JavaScript": "#f1e05a",
    "HTML": "#e34c26", "CSS": "#663399", "SCSS": "#c6538c", "Kotlin": "#A97BFF",
    "Go": "#00ADD8", "Rust": "#dea584", "PHP": "#4F5D95", "Dart": "#00B4AB",
    "Jupyter Notebook": "#DA5B0B", "Vue": "#41b883", "Lua": "#000080",
}
OTHER_COLOR = "#8b949e"
FALLBACK = ["#58a6ff", "#3fb950", "#d29922", "#bc8cff", "#39c5cf", "#ff7b72"]


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "profile-stats"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def list_repos():
    repos, page = [], 1
    while True:
        if PRIVATE_TOKEN:
            url = f"https://api.github.com/user/repos?affiliation=owner&per_page=100&page={page}"
        else:
            url = f"https://api.github.com/users/{LOGIN}/repos?type=owner&per_page=100&page={page}"
        batch = get(url)
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def main_language(repo):
    langs = get(repo["languages_url"])
    langs = {k: v for k, v in langs.items() if k not in BUILD_LANGS}
    if not langs:
        return None
    return max(langs, key=langs.get)


def collect():
    counts, total = {}, 0
    for repo in list_repos():
        if repo.get("fork") or repo.get("archived"):
            continue
        if repo["name"].lower() == LOGIN.lower():
            continue
        lang = main_language(repo)
        if not lang:
            continue
        counts[lang] = counts.get(lang, 0) + 1
        total += 1
    return counts, total


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(counts, total, include_private):
    rows = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    if len(rows) > 7:
        rest = sum(n for _, n in rows[6:])
        rows = rows[:6] + [("Other", rest)]
    fb = iter(FALLBACK)
    items = []
    for name, n in rows:
        color = OTHER_COLOR if name == "Other" else COLORS.get(name) or next(fb, OTHER_COLOR)
        items.append((name, n, color))

    row_h = 34
    width = 900
    list_top = 86
    r_out, r_in = 100, 60
    cx = 165
    cy = max(list_top + 12 + row_h * len(items) / 2, 92 + r_out)
    height = int(max(cy + r_out + 28, list_top + row_h * len(items) + 30))

    scope = "repositories, public and private" if include_private else "public repositories"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" role="img" aria-label="Languages used across {total} {scope}">',
           '<style>'
           '.t{font-family:SFMono-Regular,Consolas,"Liberation Mono",Menlo,monospace}'
           '.f{animation:in .6s ease-out both}'
           '@keyframes in{from{opacity:0}to{opacity:1}}'
           '</style>',
           f'<rect width="{width}" height="{height}" rx="8" fill="#0d1117" stroke="#30363d"/>',
           f'<text class="t" x="32" y="42" fill="#3fb950" font-size="15">nolan@github:~$ '
           f'<tspan fill="#c9d1d9">languages --summary</tspan></text>',
           f'<text class="t" x="32" y="66" fill="#8b949e" font-size="13">'
           f'{total} {scope}, counted by main language</text>']

    # donut
    start = -math.pi / 2
    for i, (name, n, color) in enumerate(items):
        frac = n / total
        end = start + frac * 2 * math.pi
        if frac >= 0.999:
            out.append(f'<circle class="f" cx="{cx}" cy="{cy}" r="{(r_out + r_in) / 2}" fill="none" '
                       f'stroke="{color}" stroke-width="{r_out - r_in}"/>')
        else:
            large = 1 if end - start > math.pi else 0
            p = lambda a, r: (cx + r * math.cos(a), cy + r * math.sin(a))
            x1, y1 = p(start, r_out); x2, y2 = p(end, r_out)
            x3, y3 = p(end, r_in); x4, y4 = p(start, r_in)
            out.append(f'<path class="f" style="animation-delay:{i * .08:.2f}s" fill="{color}" '
                       f'stroke="#0d1117" stroke-width="2" d="M{x1:.2f},{y1:.2f} '
                       f'A{r_out},{r_out} 0 {large} 1 {x2:.2f},{y2:.2f} L{x3:.2f},{y3:.2f} '
                       f'A{r_in},{r_in} 0 {large} 0 {x4:.2f},{y4:.2f} Z"/>')
        start = end
    out.append(f'<text class="t" x="{cx}" y="{cy - 2}" text-anchor="middle" fill="#c9d1d9" '
               f'font-size="26" font-weight="bold">{total}</text>')
    out.append(f'<text class="t" x="{cx}" y="{cy + 18}" text-anchor="middle" fill="#8b949e" '
               f'font-size="12">repos</text>')

    # list
    lx, bar_w = 340, 230
    for i, (name, n, color) in enumerate(items):
        y = cy - row_h * len(items) / 2 + 22 + i * row_h
        pct = 100 * n / total
        d = f'style="animation-delay:{0.3 + i * .08:.2f}s"'
        out.append(f'<g class="f" {d}>'
                   f'<rect x="{lx}" y="{y - 11}" width="12" height="12" rx="2" fill="{color}"/>'
                   f'<text class="t" x="{lx + 22}" y="{y}" fill="#c9d1d9" font-size="14">{esc(name)}</text>'
                   f'<text class="t" x="{lx + 230}" y="{y}" fill="#8b949e" font-size="12" text-anchor="end">'
                   f'{n} repo{"s" if n != 1 else ""}</text>'
                   f'<rect x="{lx + 245}" y="{y - 8}" width="{bar_w}" height="6" rx="3" fill="#21262d"/>'
                   f'<rect x="{lx + 245}" y="{y - 8}" width="{max(4, bar_w * n / total):.1f}" height="6" '
                   f'rx="3" fill="{color}"/>'
                   f'<text class="t" x="{width - 32}" y="{y}" fill="#c9d1d9" font-size="13" '
                   f'text-anchor="end">{pct:.0f}%</text></g>')
    out.append('</svg>')
    return "\n".join(out)


if __name__ == "__main__":
    if os.environ.get("STATS_FAKE"):
        counts = json.loads(os.environ["STATS_FAKE"])
        total = sum(counts.values())
    else:
        counts, total = collect()
    if not total:
        sys.exit("No repositories with a language were found.")
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(counts, total, bool(PRIVATE_TOKEN)))
    print(f"Wrote {OUT}: {total} repositories, {len(counts)} languages")
