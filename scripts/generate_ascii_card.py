#!/usr/bin/env python3
"""Build assets/profile-card.svg: the terminal card at the top of the profile,
with an animated ASCII portrait on the left and the profile lines on the right.

The photo itself is never committed. Run this locally when the photo or the
profile lines change:

    python3 scripts/generate_ascii_card.py path/to/photo.jpg assets/profile-card.svg

Optional: --crop LEFT,TOP,RIGHT,BOTTOM (pixels) to cut the photo first.
Needs Pillow.
"""
import argparse
import random
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

# Profile lines on the right side of the card: (label, value).
INFO = [
    ("Name", "Nolan Marcondes"),
    ("Role", "Software Developer, intern at GSW"),
    ("Location", "Taubaté, Brazil (UTC-3)"),
    ("Education", "Systems Analysis and Development, IFSP"),
    ("Graduation", "mid-2027"),
    ("Languages", "C#, Python, C++, Java, TypeScript"),
    ("Web", "Angular, React, Spring Boot"),
    ("Desktop/Games", "Electron, raylib, Phaser, p5.js"),
    ("Now building", "Quantyun, an AI short-video app"),
]

W, H = 900, 410
# Portrait box on the left.
PX, PY, PW, PH = 28, 72, 284, 286
COLS, ROWS = 96, 60
# Dark to bright. Two ramps of the same density, so the second frame
# looks like the same face with the characters reshuffled.
RAMP_A = " .,:;-=+*cxoO#%@"
RAMP_B = " `.'_~<>?ae0Q&8$"
# Below 1 lifts dark areas (hair) so they show as light characters.
GAMMA = 0.8
# Anything darker than this stays blank, so the background is clean.
FLOOR = 0.16
# Four greens, dark to bright.
SHADES = ["#0e4429", "#006d32", "#1f8a3a", "#26a641", "#39d353", "#56e06b", "#8be99a", "#c6f6cd"]


def load_gray(path, crop, spots):
    image = Image.open(path).convert("L")
    if crop:
        image = image.crop(crop)
    draw = ImageDraw.Draw(image)
    for x, y, r in spots:  # paint out stray lights in the background
        draw.ellipse((x - r, y - r, x + r, y + r), fill=0)
    image = ImageOps.autocontrast(image, cutoff=1)
    image = image.point(lambda v: 255 * (v / 255) ** GAMMA)
    image = image.filter(ImageFilter.UnsharpMask(radius=4, percent=160, threshold=2))
    return image.resize((COLS, ROWS), Image.LANCZOS)


def ascii_rows(image):
    pixels = image.load()
    rows = []
    for y in range(ROWS):
        row = []
        for x in range(COLS):
            v = pixels[x, y] / 255
            if v < FLOOR:
                row.append((0, 0))
                continue
            v = (v - FLOOR) / (1 - FLOOR)
            i = min(1 + int(v * (len(RAMP_A) - 1)), len(RAMP_A) - 1)
            shade = min(int(v * len(SHADES)), len(SHADES) - 1)
            row.append((i, shade))
        rows.append(row)
    return rows


def row_text(row, ramp, x0, cw):
    """One line as tspans: one per run of characters with the same shade.
    Every character gets its own x, so the picture does not depend on the font."""
    parts = []
    run, shade, xs = "", None, []
    for col, (i, s) in enumerate(row):
        ch = ramp[i]
        if ch == " " or (run and s != shade):
            if run:
                parts.append((shade, run, xs))
            run, xs = "", []
        if ch != " ":
            shade = s
            run += ch
            xs.append(f"{x0 + col * cw:.1f}")
    if run:
        parts.append((shade, run, xs))
    return "".join(
        f'<tspan class="g{s}" x="{" ".join(x)}">{escape(t)}</tspan>' for s, t, x in parts
    )


def build(rows):
    lh = PH / ROWS
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        'aria-label="Nolan Marcondes, Software Developer from Brazil, with an ASCII portrait. '
        'C#, Python, C++, Java, TypeScript.">',
        "<style>",
        ".t{font-family:SFMono-Regular,Consolas,Liberation Mono,Menlo,monospace;font-size:14px;fill:#c9d1d9;white-space:pre}",
        ".k{fill:#3fb950;font-weight:bold}.a{fill:#3fb950}.h{fill:#58a6ff;font-weight:bold}.m{fill:#8b949e}",
        f".p{{font-family:SFMono-Regular,Consolas,Liberation Mono,Menlo,monospace;font-size:{lh * 1.1:.2f}px;font-weight:bold}}",
        "".join(f".g{i}{{fill:{c}}}" for i, c in enumerate(SHADES)),
        ".cur{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}",
        ".in{animation:fade .5s ease both}@keyframes fade{from{opacity:0}to{opacity:1}}",
        # portrait: rows type in, then the two frames swap now and then
        ".r{animation:fade .25s ease both}",
        ".fa{animation:fa 7s steps(1) 2.4s infinite}@keyframes fa{0%,88%{opacity:1}89%,93%{opacity:0}94%,100%{opacity:1}}",
        ".fb{opacity:0;animation:fb 7s steps(1) 2.4s infinite}@keyframes fb{0%,88%{opacity:0}89%,93%{opacity:1}94%,100%{opacity:0}}",
        f".scan{{animation:scan 4.5s linear 2.4s infinite;opacity:0}}@keyframes scan{{0%{{transform:translateY(0);opacity:.0}}5%{{opacity:.16}}95%{{opacity:.16}}100%{{transform:translateY({PH - 10}px);opacity:0}}}}",
        "@media (prefers-reduced-motion:reduce){.r,.in,.fa,.fb,.scan,.cur{animation:none}.fb,.scan{opacity:0}}",
        "</style>",
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="#0d1117" stroke="#30363d"/>',
        f'<path d="M0.5 10.5a10 10 0 0 1 10-10h{W - 21}a10 10 0 0 1 10 10v22h-{W - 1}z" fill="#161b22"/>',
        '<circle cx="22" cy="17" r="6" fill="#ff5f56"/>',
        '<circle cx="42" cy="17" r="6" fill="#ffbd2e"/>',
        '<circle cx="62" cy="17" r="6" fill="#27c93f"/>',
        f'<text x="{W / 2}" y="22" text-anchor="middle" class="t m" font-size="12">nolan@github: ~</text>',
        '<text x="30" y="60" class="t"><tspan class="a">nolan@github</tspan><tspan class="m">:~$</tspan> whoami --verbose</text>',
        f'<defs><clipPath id="pc"><rect x="{PX}" y="{PY}" width="{PW}" height="{PH}"/></clipPath>'
        '<linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7ee787" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#7ee787"/></linearGradient></defs>',
        '<g clip-path="url(#pc)">',
    ]
    for frame, ramp in (("fa", RAMP_A), ("fb", RAMP_B)):
        out.append(f'<g class="{frame}">')
        for y, row in enumerate(rows):
            base = PY + (y + 0.82) * lh
            out.append(
                f'<text y="{base:.1f}" class="p r" style="animation-delay:{y * 0.03:.2f}s">'
                f"{row_text(row, ramp, PX, PW / COLS)}</text>"
            )
        out.append("</g>")
    out.append(f'<rect class="scan" x="{PX}" y="{PY}" width="{PW}" height="10" fill="url(#sg)"/>')
    out.append("</g>")

    out.append('<text x="330" y="82" class="t h in" style="animation-delay:0.15s">nolan@github</text>')
    out.append('<text x="330" y="104" class="t m in" style="animation-delay:0.27s">------------</text>')
    for i, (label, value) in enumerate(INFO):
        y = 126 + 22 * i
        out.append(
            f'<text x="330" y="{y}" class="t in" style="animation-delay:{0.39 + 0.12 * i:.2f}s">'
            f'<tspan class="k">{escape(label)}:</tspan> {escape(value)}</text>'
        )
    palette = ["#0d1117", "#f85149", "#3fb950", "#d29922", "#58a6ff", "#bc8cff", "#39c5cf", "#c9d1d9"]
    for i, color in enumerate(palette):
        out.append(f'<rect x="{330 + 26 * i}" y="328" width="22" height="14" rx="2" fill="{color}" stroke="#30363d"/>')
    out.append('<text x="30" y="384" class="t"><tspan class="a">nolan@github</tspan><tspan class="m">:~$</tspan> <tspan class="cur">_</tspan></text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("photo")
    parser.add_argument("out")
    parser.add_argument("--crop", help="LEFT,TOP,RIGHT,BOTTOM in pixels")
    parser.add_argument("--spot", action="append", default=[], help="X,Y,R of a light to paint out, after crop")
    args = parser.parse_args()
    crop = tuple(int(v) for v in args.crop.split(",")) if args.crop else None
    spots = [tuple(int(v) for v in s.split(",")) for s in args.spot]
    random.seed(0)
    rows = ascii_rows(load_gray(args.photo, crop, spots))
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(build(rows))
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
