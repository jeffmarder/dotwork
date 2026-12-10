#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the app icon: a real code, in dots, that leads to the project's page.

Usage: uv run tools/make-icon.py    (writes data/io.github.jeffmarder.Dotwork.svg)

The icon is made by the app's own renderer, so it is a working QR code; a
test scans the file and checks where it points.
"""

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))

from dotwork import encoder, render  # noqa: E402
from dotwork.design import Design, Paint  # noqa: E402

ADDRESS = "https://github.com/jeffmarder/dotwork"
OUT = os.path.join(HERE, "data", "io.github.jeffmarder.Dotwork.svg")
SIZE = 256      # the icon's drawing units
TILE = 232      # the white tile, centerd
CODE = 196      # the code on it; the rest of the tile is its quiet zone


def icon_svg() -> str:
    matrix = encoder.encode(ADDRESS, "M")
    design = Design(body="dots", eye_frame="rounded", eye_ball="circle",
                    fill=Paint("linear", "#1d99f3", "#7b4fc9", 45), background=None, margin=0)
    drawing = render.to_svg(matrix, design)
    inner = drawing[drawing.index(">", drawing.index("<svg")) + 1:drawing.rindex("</svg>")]
    edge = (SIZE - TILE) / 2
    start = (SIZE - CODE) / 2
    scale = CODE / matrix.size
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<!-- SPDX-" "FileCopyrightText: 2026 Jeff Marder -->\n"
        "<!-- SPDX-" "License-Identifier: GPL-3.0-or-later -->\n"
        "<!-- Made by tools/make-icon.py; change that, not this file. -->\n"
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" '
        f'viewBox="0 0 {SIZE} {SIZE}">'
        f'<rect x="{edge}" y="{edge + 3}" width="{TILE}" height="{TILE}" rx="44" '
        'fill="#232629" fill-opacity="0.18"/>'
        f'<rect x="{edge}" y="{edge}" width="{TILE}" height="{TILE}" rx="44" fill="#ffffff" '
        'stroke="#232629" stroke-opacity="0.22" stroke-width="2"/>'
        f'<g transform="translate({start} {start}) scale({scale:.5f})">{inner}</g>'
        "</svg>\n")


def main() -> int:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(icon_svg())
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
