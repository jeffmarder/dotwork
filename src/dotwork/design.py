# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""How a code looks: shapes, colors, background and logo.

A Design holds no Qt objects and converts to and from plain JSON values, so
the same record serves the renderer, the interface and the library.
"""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass, field, replace

_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")

PAINT_KINDS = ("solid", "linear", "radial")
BACKDROPS = ("square", "rounded", "circle")
LOGO_TYPES = ("image/png", "image/jpeg", "image/svg+xml", "image/gif", "image/webp")


def check_color(value: str) -> str:
    if not isinstance(value, str) or not _COLOR.match(value):
        raise ValueError(f"not a #rrggbb color: {value!r}")
    return value.lower()


@dataclass(frozen=True)
class Paint:
    """A flat color, or a gradient from ``color`` to ``color2``.

    A linear gradient runs across the whole symbol in the direction ``angle``
    (degrees; 0 is left to right, 90 is top to bottom). A radial one runs
    from ``color`` at the center to ``color2`` at the corners.
    """

    kind: str = "solid"
    color: str = "#000000"
    color2: str = "#000000"
    angle: float = 0.0

    def __post_init__(self) -> None:
        if self.kind not in PAINT_KINDS:
            raise ValueError(f"unknown paint kind: {self.kind!r}")
        object.__setattr__(self, "color", check_color(self.color))
        object.__setattr__(self, "color2", check_color(self.color2))


@dataclass(frozen=True)
class Logo:
    """An image in the middle of the code.

    ``size`` is the logo's longer side as a fraction of the symbol's side.
    With ``clear`` set, the modules behind the logo are left out, in the
    shape ``backdrop`` and with ``padding`` modules of room around it.
    """

    data: bytes
    mime: str
    aspect: float = 1.0  # width / height
    size: float = 0.22
    clear: bool = True
    backdrop: str = "square"
    padding: float = 0.5

    def __post_init__(self) -> None:
        if self.mime not in LOGO_TYPES:  # it is written into the SVG as it is
            raise ValueError(f"unknown logo type: {self.mime!r}")
        if self.backdrop not in BACKDROPS:
            raise ValueError(f"unknown logo backdrop: {self.backdrop!r}")
        if not 0.05 <= self.size <= 0.5:
            raise ValueError("logo size must be between 0.05 and 0.5")
        if self.aspect <= 0:
            raise ValueError("logo aspect must be positive")


@dataclass(frozen=True)
class Design:
    body: str = "square"
    eye_frame: str = "square"
    eye_ball: str = "square"
    fill: Paint = field(default_factory=Paint)
    eye_frame_color: str | None = None  # None: painted like the body
    eye_ball_color: str | None = None
    background: str | None = "#ffffff"  # None: transparent
    margin: int = 4  # quiet zone, in modules
    logo: Logo | None = None

    def __post_init__(self) -> None:
        # Imported here: shapes builds on the geometry, not on the design.
        from dotwork import shapes
        for value, catalog, what in ((self.body, shapes.BODIES, "body"),
                                     (self.eye_frame, shapes.EYE_FRAMES, "eye frame"),
                                     (self.eye_ball, shapes.EYE_BALLS, "eye ball")):
            if value not in catalog:
                raise ValueError(f"unknown {what} shape: {value!r}")
        for name in ("eye_frame_color", "eye_ball_color", "background"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, check_color(value))
        if not 0 <= self.margin <= 20:
            raise ValueError("margin must be between 0 and 20 modules")

    def with_(self, **changes) -> Design:
        return replace(self, **changes)

    def to_dict(self) -> dict:
        d = {
            "body": self.body, "eye_frame": self.eye_frame, "eye_ball": self.eye_ball,
            "fill": {"kind": self.fill.kind, "color": self.fill.color,
                     "color2": self.fill.color2, "angle": self.fill.angle},
            "eye_frame_color": self.eye_frame_color, "eye_ball_color": self.eye_ball_color,
            "background": self.background, "margin": self.margin, "logo": None,
        }
        if self.logo:
            g = self.logo
            d["logo"] = {"data": base64.b64encode(g.data).decode("ascii"), "mime": g.mime,
                         "aspect": g.aspect, "size": g.size, "clear": g.clear,
                         "backdrop": g.backdrop, "padding": g.padding}
        return d

    @classmethod
    def from_dict(cls, d: dict) -> Design:
        logo = None
        if g := d.get("logo"):
            logo = Logo(data=base64.b64decode(g["data"]), mime=g["mime"],
                        aspect=float(g.get("aspect", 1.0)), size=float(g.get("size", 0.22)),
                        clear=bool(g.get("clear", True)), backdrop=g.get("backdrop", "square"),
                        padding=float(g.get("padding", 0.5)))
        f = d.get("fill") or {}
        base = cls()
        return cls(
            body=d.get("body", base.body), eye_frame=d.get("eye_frame", base.eye_frame),
            eye_ball=d.get("eye_ball", base.eye_ball),
            fill=Paint(kind=f.get("kind", "solid"), color=f.get("color", "#000000"),
                       color2=f.get("color2", "#000000"), angle=float(f.get("angle", 0.0))),
            eye_frame_color=d.get("eye_frame_color"), eye_ball_color=d.get("eye_ball_color"),
            background=d.get("background", base.background) if "background" in d else base.background,
            margin=int(d.get("margin", base.margin)), logo=logo)
