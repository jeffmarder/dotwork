# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""The catalog of shapes: bodies, eye frames and eye balls.

A body shape turns the set of dark cells into pieces of path data, each
piece complete in itself (an island of cells with its holes, or one module),
so the renderer can spread them over several paths. An eye shape is
drawn once, for the top-left eye, as primitives in a 7x7 box whose (0, 0) is
the corner of the code; the renderer mirrors it for the other two eyes, so a
shape with one odd corner stays symmetrical across the code.

Each catalog maps an identifier (stored in saved designs, so never rename
one) to a label for the interface and the function that draws it.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from dotwork.geometry import (Circle, Polygon, Rect, islands, loops, rounded_loop, runs, star)

Cells = set[tuple[int, int]]


# ---- bodies ---------------------------------------------------------------

def _outline(convex: float, concave: float) -> Callable[[Cells], list[str]]:
    def draw(cells: Cells) -> list[str]:
        return ["".join(rounded_loop(loop, convex, concave) for loop in loops(island))
                for island in islands(cells)]
    return draw


def _each(make: Callable[[int, int], object]) -> Callable[[Cells], list[str]]:
    def draw(cells: Cells) -> list[str]:
        return [make(x, y).path() for x, y in sorted(cells)]
    return draw


def _bars(vertical: bool) -> Callable[[Cells], list[str]]:
    def draw(cells: Cells) -> list[str]:
        out = []
        for x, y, n in runs(cells, vertical):
            if vertical:
                out.append(Rect(x + 0.1, y + 0.05, 0.8, n - 0.1, (0.4,) * 4))
            else:
                out.append(Rect(x + 0.05, y + 0.1, n - 0.1, 0.8, (0.4,) * 4))
        return [r.path() for r in out]
    return draw


def _plus(x: int, y: int) -> Polygon:
    a, b = 0.3, 0.7
    return Polygon(((x + a, y), (x + b, y), (x + b, y + a), (x + 1, y + a), (x + 1, y + b),
                    (x + b, y + b), (x + b, y + 1), (x + a, y + 1), (x + a, y + b),
                    (x, y + b), (x, y + a), (x + a, y + a)))


def _diamond(x: int, y: int) -> Polygon:
    r = 0.56
    cx, cy = x + 0.5, y + 0.5
    return Polygon(((cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)))


BODIES: dict[str, tuple[str, Callable[[Cells], list[str]]]] = {
    "square": ("Square", _outline(0, 0)),
    "soft": ("Soft", _outline(0.25, 0.25)),
    "rounded": ("Rounded", _outline(0.5, 0)),
    "fluid": ("Fluid", _outline(0.5, 0.5)),
    "tiles": ("Tiles", _each(lambda x, y: Rect(x + 0.07, y + 0.07, 0.86, 0.86, (0.2,) * 4))),
    "dots": ("Dots", _each(lambda x, y: Circle(x + 0.5, y + 0.5, 0.46))),
    "vertical": ("Vertical bars", _bars(True)),
    "horizontal": ("Horizontal bars", _bars(False)),
    "diamonds": ("Diamonds", _each(_diamond)),
    "leaves": ("Leaves", _each(lambda x, y: Rect(x, y, 1, 1, (0.5, 0, 0.5, 0)))),
    "plus": ("Plus signs", _each(_plus)),
    "stars": ("Stars", _each(lambda x, y: star(x + 0.5, y + 0.52, 0.62, 0.3))),
}


# ---- eyes -----------------------------------------------------------------
# Radii are (top-left, top-right, bottom-right, bottom-left) for the top-left
# eye: top-left is the corner of the code, bottom-right points at its middle.

_CUT = 2 - math.sqrt(2)  # how much less a cut corner needs one module further in


def _frame(outer: tuple[float, float, float, float], cut: bool = False) -> Callable[[], list]:
    def draw() -> list:
        shrink = _CUT if cut else 1.0
        inner = tuple(max(r - shrink, 0) for r in outer)
        return [Rect(0, 0, 7, 7, outer, cut), Rect(1, 1, 5, 5, inner, cut)]
    return draw


def _ring(make: Callable[[int, int], object]) -> Callable[[], list]:
    def draw() -> list:
        return [make(x, y) for y in range(7) for x in range(7) if x in (0, 6) or y in (0, 6)]
    return draw


EYE_FRAMES: dict[str, tuple[str, Callable[[], list]]] = {
    "square": ("Square", _frame((0, 0, 0, 0))),
    "rounded": ("Rounded", _frame((2, 2, 2, 2))),
    "circle": ("Circle", _frame((3.5, 3.5, 3.5, 3.5))),
    "leaf": ("Leaf", _frame((3, 0, 3, 0))),
    "petal": ("Petal", _frame((0, 3, 0, 3))),
    "drop": ("Drop", _frame((3, 3, 0, 3))),
    "shield": ("Shield", _frame((0, 3, 3, 3))),
    "octagon": ("Octagon", _frame((2, 2, 2, 2), cut=True)),
    "dots": ("Dots", _ring(lambda x, y: Circle(x + 0.5, y + 0.5, 0.48))),
    "tiles": ("Tiles", _ring(lambda x, y: Rect(x + 0.07, y + 0.07, 0.86, 0.86, (0.2,) * 4))),
}


def _ball(radii: tuple[float, float, float, float], cut: bool = False) -> Callable[[], list]:
    return lambda: [Rect(2, 2, 3, 3, radii, cut)]


EYE_BALLS: dict[str, tuple[str, Callable[[], list]]] = {
    "square": ("Square", _ball((0, 0, 0, 0))),
    "rounded": ("Rounded", _ball((0.8, 0.8, 0.8, 0.8))),
    "circle": ("Circle", _ball((1.5, 1.5, 1.5, 1.5))),
    "leaf": ("Leaf", _ball((1.3, 0, 1.3, 0))),
    "petal": ("Petal", _ball((0, 1.3, 0, 1.3))),
    "drop": ("Drop", _ball((1.5, 1.5, 0, 1.5))),
    "shield": ("Shield", _ball((0, 1.5, 1.5, 1.5))),
    "octagon": ("Octagon", _ball((0.9, 0.9, 0.9, 0.9), cut=True)),
    "diamond": ("Diamond", lambda: [Polygon(((3.5, 1.6), (5.4, 3.5), (3.5, 5.4), (1.6, 3.5)))]),
}
