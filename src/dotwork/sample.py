# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""A few made-up codes, for trying the app and for screenshots."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone, UTC

from dotwork import content, encoder, raster
from dotwork.design import Design, Paint
from dotwork.library import Entry, Library

_SAMPLES = [
    ("Corner Cafe Wi-Fi", "Table cards and the window sticker", "wifi",
     {"ssid": "Corner Cafe Guest", "password": "flatwhite2026", "security": "WPA"},
     Design(body="fluid", eye_frame="rounded", eye_ball="rounded",
            fill=Paint("linear", "#1d99f3", "#7b4fc9", 45), margin=2), 0),
    ("Spring menu", "Links to the menu page; printed on the specials board", "url",
     {"address": "example.org/menu"},
     Design(body="dots", eye_frame="circle", eye_ball="circle", fill=Paint(color="#2a2e33"),
            eye_frame_color="#da4453", eye_ball_color="#c2570c", margin=2), 1),
    ("Ada's contact card", "For the back of the business cards", "contact",
     {"first": "Ada", "last": "Lovelace", "email": "ada@example.org"},
     Design(body="rounded", eye_frame="leaf", eye_ball="leaf", fill=Paint(color="#1b668f"),
            margin=2), 5),
    ("Spring concert tickets", "Poster and flyers, A3 and A5", "url",
     {"address": "example.org/tickets/spring"},
     Design(body="tiles", eye_frame="drop", eye_ball="drop",
            fill=Paint("radial", "#27ae60", "#1b668f"), margin=2), 7),
    ("Portfolio", "Dark version for the slides", "url", {"address": "example.org/portfolio"},
     Design(body="vertical", eye_frame="octagon", eye_ball="octagon",
            fill=Paint(color="#fcfcfc"), background="#232629", margin=2), 11),
    ("Say hello", "Opens an email to the shop", "email",
     {"address": "hello@example.org", "subject": "Hello"},
     Design(body="soft", eye_frame="shield", eye_ball="shield", fill=Paint(color="#6c2f8a"),
            background="#f6effa", margin=2), 18),
    ("Garden party", "Invitation insert", "url", {"address": "example.org/garden-party"},
     Design(body="leaves", eye_frame="petal", eye_ball="petal", fill=Paint(color="#1d6e3f"),
            background="#f1f8ee", margin=2), 30),
]


def fill(library: Library, now: datetime | None = None) -> None:
    now = now or datetime.now(UTC)
    for title, description, kind, fields, design, days_ago in _SAMPLES:
        matrix = encoder.encode(content.build(kind, fields), "M")
        preview = raster.png_bytes(raster.to_image(matrix, design, 360))
        library.save(Entry(title=title, description=description, kind=kind, fields=fields,
                           design=design.to_dict()), preview, now - timedelta(days=days_ago))
