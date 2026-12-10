# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""Outlines, in module units, written as SVG path data.

Everything is drawn from three primitives (a rectangle with a treatment per
corner, a circle, a polygon) plus the traced outline of a set of cells. The
primitives can be mirrored, which is how one eye design serves all three
corners of a code.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


def num(v: float) -> str:
    """A coordinate with at most three decimals and no trailing zeros."""
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


@dataclass(frozen=True)
class Rect:
    """A rectangle whose corners are rounded or cut by ``radii``
    (top-left, top-right, bottom-right, bottom-left)."""

    x: float
    y: float
    w: float
    h: float
    radii: tuple[float, float, float, float] = (0, 0, 0, 0)
    cut: bool = False  # straight cuts instead of arcs

    def path(self) -> str:
        x, y, w, h = self.x, self.y, self.w, self.h
        limit = min(w, h) / 2
        tl, tr, br, bl = (min(r, limit) for r in self.radii)

        def corner(r: float, px: float, py: float) -> str:
            if r <= 0:
                return ""
            if self.cut:
                return f"L{num(px)} {num(py)}"
            return f"A{num(r)} {num(r)} 0 0 1 {num(px)} {num(py)}"

        return "".join((
            f"M{num(x + tl)} {num(y)}",
            f"L{num(x + w - tr)} {num(y)}", corner(tr, x + w, y + tr),
            f"L{num(x + w)} {num(y + h - br)}", corner(br, x + w - br, y + h),
            f"L{num(x + bl)} {num(y + h)}", corner(bl, x, y + h - bl),
            f"L{num(x)} {num(y + tl)}", corner(tl, x + tl, y),
            "Z"))

    def mirrored(self, flip_x: bool, flip_y: bool, cx: float, cy: float) -> Rect:
        x, y = self.x, self.y
        tl, tr, br, bl = self.radii
        if flip_x:
            x = 2 * cx - x - self.w
            tl, tr, br, bl = tr, tl, bl, br
        if flip_y:
            y = 2 * cy - y - self.h
            tl, tr, br, bl = bl, br, tr, tl
        return Rect(x, y, self.w, self.h, (tl, tr, br, bl), self.cut)

    def moved(self, dx: float, dy: float) -> Rect:
        return Rect(self.x + dx, self.y + dy, self.w, self.h, self.radii, self.cut)


@dataclass(frozen=True)
class Circle:
    cx: float
    cy: float
    r: float

    def path(self) -> str:
        cx, cy, r = self.cx, self.cy, self.r
        return (f"M{num(cx - r)} {num(cy)}"
                f"A{num(r)} {num(r)} 0 1 1 {num(cx + r)} {num(cy)}"
                f"A{num(r)} {num(r)} 0 1 1 {num(cx - r)} {num(cy)}Z")

    def mirrored(self, flip_x: bool, flip_y: bool, cx: float, cy: float) -> Circle:
        return Circle(2 * cx - self.cx if flip_x else self.cx,
                      2 * cy - self.cy if flip_y else self.cy, self.r)

    def moved(self, dx: float, dy: float) -> Circle:
        return Circle(self.cx + dx, self.cy + dy, self.r)


@dataclass(frozen=True)
class Polygon:
    points: tuple[tuple[float, float], ...]

    def path(self) -> str:
        return "M" + "L".join(f"{num(x)} {num(y)}" for x, y in self.points) + "Z"

    def mirrored(self, flip_x: bool, flip_y: bool, cx: float, cy: float) -> Polygon:
        return Polygon(tuple((2 * cx - x if flip_x else x, 2 * cy - y if flip_y else y)
                             for x, y in self.points))

    def moved(self, dx: float, dy: float) -> Polygon:
        return Polygon(tuple((x + dx, y + dy) for x, y in self.points))


def star(cx: float, cy: float, outer: float, inner: float, points: int = 5) -> Polygon:
    """A star with one point straight up."""
    pts = []
    for i in range(points * 2):
        r = outer if i % 2 == 0 else inner
        a = -math.pi / 2 + i * math.pi / points
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return Polygon(tuple(pts))


def path_of(primitives) -> str:
    return "".join(p.path() for p in primitives)


def islands(cells: set[tuple[int, int]]) -> list[set[tuple[int, int]]]:
    """The cells grouped into islands joined edge to edge (not corner to corner)."""
    left = set(cells)
    result = []
    while left:
        stack = [left.pop()]
        island = set(stack)
        while stack:
            x, y = stack.pop()
            for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if c in left:
                    left.remove(c)
                    island.add(c)
                    stack.append(c)
        result.append(island)
    result.sort(key=lambda island: min((y, x) for x, y in island))
    return result


def bundle(pieces: list[str], budget: int = 12000) -> list[str]:
    """Join pieces of path data into as few paths as stay under ``budget``
    drawing steps each.

    Qt's SVG reader gives up on a path after 32767 steps and silently draws
    only the part before, so a big code in one path would lose modules in
    every Qt program that opens the file. An arc counts for six steps here,
    the most Qt makes of one of ours.
    """
    paths, current, used = [], [], 0
    for piece in pieces:
        cost = piece.count("L") + piece.count("M") + 6 * piece.count("A")
        if current and used + cost > budget:
            paths.append("".join(current))
            current, used = [], 0
        current.append(piece)
        used += cost
    if current:
        paths.append("".join(current))
    return paths


def loops(cells: set[tuple[int, int]]) -> list[list[tuple[int, int]]]:
    """The outlines of a set of unit cells, as closed loops of corner points.

    Each loop keeps the cells on its right, so outer edges run clockwise (y
    grows downward) and holes run the other way. Cells that touch only at a
    corner stay in separate loops. Points in the middle of a straight run are
    left out.
    """
    out: dict[tuple[int, int], list[tuple[int, int]]] = {}

    def edge(a: tuple[int, int], b: tuple[int, int]) -> None:
        out.setdefault(a, []).append(b)

    for x, y in cells:
        if (x, y - 1) not in cells:
            edge((x, y), (x + 1, y))
        if (x + 1, y) not in cells:
            edge((x + 1, y), (x + 1, y + 1))
        if (x, y + 1) not in cells:
            edge((x + 1, y + 1), (x, y + 1))
        if (x - 1, y) not in cells:
            edge((x, y + 1), (x, y))

    result = []
    while out:
        first = next(iter(out))
        p, q = first, out[first][0]
        start = (p, q)
        points = []
        while True:
            ends = out[p]
            ends.remove(q)
            if not ends:
                del out[p]
            points.append(p)
            ends = out.get(q)
            # Where two cells meet at a corner, turn right to stay on ours.
            dx, dy = q[0] - p[0], q[1] - p[1]
            right = (q[0] - dy, q[1] + dx)
            if (q, right) == start:
                break
            if not ends:
                break
            p, q = q, (right if right in ends else ends[0])
        # Drop points that sit on a straight run.
        n = len(points)
        corners = []
        for i in range(n):
            a, b, c = points[i - 1], points[i], points[(i + 1) % n]
            if (b[0] - a[0]) * (c[1] - b[1]) != (b[1] - a[1]) * (c[0] - b[0]):
                corners.append(b)
        result.append(corners)
    return result


def rounded_loop(points: list[tuple[int, int]], convex: float, concave: float) -> str:
    """Path data for one loop from loops(), rounding the corners of the dark
    area that point outward by ``convex`` and those that point inward by
    ``concave`` (each at most 0.5, since a side can be one module long)."""
    n = len(points)
    parts = []
    for i in range(n):
        a, v, b = points[i - 1], points[i], points[(i + 1) % n]
        ix, iy = _unit(v[0] - a[0], v[1] - a[1])
        ox, oy = _unit(b[0] - v[0], b[1] - v[1])
        turn = ix * oy - iy * ox  # > 0: a right turn, a corner pointing outward
        r = convex if turn > 0 else concave
        cmd = "M" if i == 0 else "L"
        if r <= 0:
            parts.append(f"{cmd}{num(v[0])} {num(v[1])}")
            continue
        parts.append(f"{cmd}{num(v[0] - ix * r)} {num(v[1] - iy * r)}"
                     f"A{num(r)} {num(r)} 0 0 {1 if turn > 0 else 0} "
                     f"{num(v[0] + ox * r)} {num(v[1] + oy * r)}")
    return "".join(parts) + "Z"


def _unit(dx: int, dy: int) -> tuple[int, int]:
    return ((dx > 0) - (dx < 0), (dy > 0) - (dy < 0))


def runs(cells: set[tuple[int, int]], vertical: bool) -> list[tuple[int, int, int]]:
    """Unbroken lines of cells: (x, y, length) of each run's first cell."""
    result = []
    step = (0, 1) if vertical else (1, 0)
    for x, y in sorted(cells):
        if (x - step[0], y - step[1]) in cells:
            continue
        n = 1
        while (x + step[0] * n, y + step[1] * n) in cells:
            n += 1
        result.append((x, y, n))
    return result
