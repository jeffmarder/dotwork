#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw every shape in the catalog on one sheet, to judge them by eye.

Usage: tools/contact-sheet.py [OUTPUT.png]   (default: local/shapes.png)

One row each for bodies, eye frames and eye balls; under them a few whole
designs with color, gradients and a logo.
"""

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter  # noqa: E402

from dotwork import encoder, raster, shapes  # noqa: E402
from dotwork.design import Design, Paint  # noqa: E402

CELL, GAP, LABEL, PER_ROW = 300, 28, 34, 6

LOGO = b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="14" fill="#1d99f3"/>
<path d="M18 20h28v8H36v18h-8V28H18z" fill="#fff"/></svg>"""


def samples() -> list[tuple[str, Design]]:
    logo = raster.logo_from_bytes(LOGO)
    return [
        ("Fluid, gradient", Design(body="fluid", eye_frame="rounded", eye_ball="rounded",
                                   fill=Paint("linear", "#1d99f3", "#9b59b6", 45))),
        ("Dots, colored eyes", Design(body="dots", eye_frame="circle", eye_ball="circle",
                                       fill=Paint(color="#2a2e33"), eye_frame_color="#da4453",
                                       eye_ball_color="#f67400")),
        ("Logo, rounded backdrop", Design(body="rounded", eye_frame="leaf", eye_ball="leaf",
                                          fill=Paint(color="#1b668f"),
                                          logo=logo.__class__(**{**logo.__dict__, "backdrop": "rounded"}))),
        ("Logo, circle backdrop", Design(body="tiles", eye_frame="drop", eye_ball="drop",
                                         fill=Paint("radial", "#27ae60", "#1b668f"),
                                         logo=logo.__class__(**{**logo.__dict__, "backdrop": "circle",
                                                                "size": 0.2}))),
        ("Dark background", Design(body="vertical", eye_frame="octagon", eye_ball="octagon",
                                   fill=Paint(color="#fcfcfc"), background="#232629")),
        ("Transparent", Design(body="soft", eye_frame="shield", eye_ball="shield",
                               fill=Paint(color="#6c2f8a"), background=None)),
    ]


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "local", "shapes.png")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    app = QGuiApplication(sys.argv[:1])  # noqa: F841  (text needs it)

    plain = encoder.encode("https://example.org/dotwork", "M")
    sturdy = encoder.encode("https://example.org/dotwork", "H")
    sections = [
        ("Body", [(label, Design(body=k), plain) for k, (label, _) in shapes.BODIES.items()]),
        ("Eye frame", [(label, Design(eye_frame=k), plain)
                       for k, (label, _) in shapes.EYE_FRAMES.items()]),
        ("Eye ball", [(label, Design(eye_ball=k), plain)
                      for k, (label, _) in shapes.EYE_BALLS.items()]),
        ("Whole designs", [(label, d, sturdy if d.logo else plain) for label, d in samples()]),
    ]

    step_x, step_y = CELL + GAP, CELL + LABEL + GAP
    rows = sum(-(-len(items) // PER_ROW) for _, items in sections)
    width = GAP + PER_ROW * step_x
    height = GAP + rows * step_y + len(sections) * 56
    sheet = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    sheet.fill(QColor("#eff0f1"))
    p = QPainter(sheet)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    title, small = QFont("Noto Sans", 17, QFont.Weight.DemiBold), QFont("Noto Sans", 12)

    y = GAP
    for name, items in sections:
        p.setFont(title)
        p.setPen(QColor("#232629"))
        p.drawText(QRectF(GAP, y, width, 40), Qt.AlignmentFlag.AlignVCenter, name)
        y += 56
        for i, (label, design, matrix) in enumerate(items):
            cx = GAP + (i % PER_ROW) * step_x
            cy = y + (i // PER_ROW) * step_y
            if design.background is None:  # show transparency on a tint
                p.fillRect(QRectF(cx, cy, CELL, CELL), QColor("#fdf3d0"))
            p.drawImage(cx, cy, raster.to_image(matrix, design, CELL))
            p.setFont(small)
            p.setPen(QColor("#4d5257"))
            p.drawText(QRectF(cx, cy + CELL, CELL, LABEL), Qt.AlignmentFlag.AlignCenter, label)
        y += -(-len(items) // PER_ROW) * step_y
    p.end()
    sheet.save(out)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
