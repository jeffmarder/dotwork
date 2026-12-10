# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""A matrix and a design to an SVG document.

The SVG is the one description of a finished code: the SVG export is this
text, and the PNG export and the preview are this text rasterized. One unit
of the drawing is one module.
"""

from __future__ import annotations

import base64
import math
from xml.sax.saxutils import quoteattr

from dotwork import shapes
from dotwork.design import Design
from dotwork.encoder import Matrix
from dotwork.geometry import Circle, Rect, bundle, num, path_of


def logo_box(matrix: Matrix, design: Design) -> tuple[float, float, float, float] | None:
    """Where the logo goes, in module units from the symbol's corner: x, y, w, h."""
    logo = design.logo
    if not logo:
        return None
    longest = logo.size * matrix.size
    w = longest if logo.aspect >= 1 else longest * logo.aspect
    h = longest / logo.aspect if logo.aspect >= 1 else longest
    return ((matrix.size - w) / 2, (matrix.size - h) / 2, w, h)


def _cleared(matrix: Matrix, design: Design):
    """A test for cells that make way for the logo, and the backdrop's outline."""
    box = logo_box(matrix, design)
    if not box or not design.logo.clear:
        return (lambda x, y: False), None
    x, y, w, h = box
    pad = design.logo.padding
    c = matrix.size / 2
    if design.logo.backdrop == "circle":
        r = math.hypot(w, h) / 2 + pad
        return (lambda cx, cy: math.hypot(cx + 0.5 - c, cy + 0.5 - c) < r), Circle(c, c, r)
    x, y, w, h = x - pad, y - pad, w + 2 * pad, h + 2 * pad
    radius = min(w, h) * 0.3 if design.logo.backdrop == "rounded" else 0

    def inside(cx: int, cy: int) -> bool:
        px, py = cx + 0.5, cy + 0.5
        if not (x < px < x + w and y < py < y + h):
            return False
        if radius:
            # In a corner square, keep only what is inside the corner's arc.
            qx = min(px - x, x + w - px)
            qy = min(py - y, y + h - py)
            if qx < radius and qy < radius:
                return math.hypot(radius - qx, radius - qy) < radius
        return True

    return inside, Rect(x, y, w, h, (radius,) * 4)


def body_cells(matrix: Matrix, design: Design) -> set[tuple[int, int]]:
    """The dark modules the body shape draws: all but the eyes and what the logo clears."""
    hidden, _ = _cleared(matrix, design)
    n = matrix.size
    return {(x, y) for y in range(n) for x in range(n)
            if matrix.rows[y][x] and not matrix.in_eye(x, y) and not hidden(x, y)}


def cleared_fraction(matrix: Matrix, design: Design) -> float:
    """The share of the symbol's modules that the logo takes away."""
    hidden, _ = _cleared(matrix, design)
    n = matrix.size
    return sum(hidden(x, y) for y in range(n) for x in range(n)) / (n * n)


def _eyes(matrix: Matrix, catalog: dict, name: str) -> str:
    primitives = catalog[name][1]()
    out = []
    for i, (ex, ey) in enumerate(matrix.eyes):
        for p in primitives:
            out.append(p.mirrored(i == 1, i == 2, 3.5, 3.5).moved(ex, ey))
    return path_of(out)


def _gradient(design: Design, n: int) -> str:
    f = design.fill
    c = n / 2
    stops = (f'<stop offset="0" stop-color="{f.color}"/>'
             f'<stop offset="1" stop-color="{f.color2}"/>')
    if f.kind == "linear":
        a = math.radians(f.angle)
        dx, dy = math.cos(a), math.sin(a)
        half = c * (abs(dx) + abs(dy))  # reaches the corners at any angle
        return (f'<linearGradient id="fill" gradientUnits="userSpaceOnUse" '
                f'x1="{num(c - dx * half)}" y1="{num(c - dy * half)}" '
                f'x2="{num(c + dx * half)}" y2="{num(c + dy * half)}">{stops}</linearGradient>')
    return (f'<radialGradient id="fill" gradientUnits="userSpaceOnUse" '
            f'cx="{num(c)}" cy="{num(c)}" r="{num(c * math.sqrt(2))}">{stops}</radialGradient>')


def to_svg(matrix: Matrix, design: Design, pixels: int = 1024, *, logo: bool = True) -> str:
    """The code as an SVG document ``pixels`` wide and high.

    ``logo=False`` leaves the logo image out (its cleared space stays), for
    the rasteriser, which paints the logo itself at full resolution.
    """
    n = matrix.size
    m = design.margin
    total = n + 2 * m
    solid = design.fill.kind == "solid"
    fill = design.fill.color if solid else "url(#fill)"

    out = ['<?xml version="1.0" encoding="UTF-8"?>\n',
           f'<svg xmlns="http://www.w3.org/2000/svg" width="{pixels}" height="{pixels}" '
           f'viewBox="0 0 {total} {total}">']
    if not solid:
        out.append(f"<defs>{_gradient(design, n)}</defs>")
    if design.background:
        out.append(f'<rect width="{total}" height="{total}" fill="{design.background}"/>')
    out.append(f'<g transform="translate({m} {m})" fill-rule="evenodd">')

    for d in bundle(shapes.BODIES[design.body][1](body_cells(matrix, design))):
        out.append(f'<path fill="{fill}" d="{d}"/>')
    out.append(f'<path fill="{design.eye_frame_color or fill}" '
               f'd="{_eyes(matrix, shapes.EYE_FRAMES, design.eye_frame)}"/>')
    out.append(f'<path fill="{design.eye_ball_color or fill}" '
               f'd="{_eyes(matrix, shapes.EYE_BALLS, design.eye_ball)}"/>')

    if logo and design.logo:
        x, y, w, h = logo_box(matrix, design)
        href = f"data:{design.logo.mime};base64,{base64.b64encode(design.logo.data).decode('ascii')}"
        out.append(f'<image x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" '
                   f'preserveAspectRatio="xMidYMid meet" href={quoteattr(href)}/>')
    out.append("</g></svg>\n")
    return "".join(out)
