# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""Small pictures of each shape for the pickers, drawn by the catalog itself."""

from __future__ import annotations

from dotwork import shapes
from dotwork.geometry import bundle, path_of

_PATTERN = ("1101011", "1011101", "0111010", "1100111", "1011100", "0110111", "1101101")
_CELLS = {(x, y) for y, row in enumerate(_PATTERN) for x, c in enumerate(row) if c == "1"}
_FAINT = 0.22


def tile_svg(group: str, shape: str, ink: str = "#232629") -> str:
    """An SVG tile for ``shape`` in ``group`` ("body", "frame" or "ball")."""
    if group == "body":
        inner = "".join(f'<path fill="{ink}" d="{d}"/>'
                        for d in bundle(shapes.BODIES[shape][1](_CELLS)))
    elif group == "frame":
        ball = path_of(shapes.EYE_BALLS["square"][1]())
        inner = (f'<path fill="{ink}" d="{path_of(shapes.EYE_FRAMES[shape][1]())}"/>'
                 f'<path fill="{ink}" fill-opacity="{_FAINT}" d="{ball}"/>')
    elif group == "ball":
        frame = path_of(shapes.EYE_FRAMES["square"][1]())
        inner = (f'<path fill="{ink}" fill-opacity="{_FAINT}" d="{frame}"/>'
                 f'<path fill="{ink}" d="{path_of(shapes.EYE_BALLS[shape][1]())}"/>')
    else:
        raise ValueError(f"unknown shape group: {group!r}")
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-0.5 -0.5 8 8" '
            f'fill-rule="evenodd">{inner}</svg>')
