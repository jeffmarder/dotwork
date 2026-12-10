# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import unittest

from dotwork.design import Design, Logo, Paint


class DesignTests(unittest.TestCase):
    def test_round_trip_through_json(self):
        d = Design(body="fluid", eye_frame="leaf", eye_ball="drop",
                   fill=Paint("linear", "#1D99F3", "#9b59b6", 45), eye_ball_color="#da4453",
                   background=None, margin=2,
                   logo=Logo(b"\x89PNG\0\xff", "image/png", aspect=1.5, size=0.3,
                             clear=False, backdrop="circle", padding=1))
        self.assertEqual(Design.from_dict(json.loads(json.dumps(d.to_dict()))), d)

    def test_defaults_round_trip_and_fill_in_missing_keys(self):
        self.assertEqual(Design.from_dict(Design().to_dict()), Design())
        self.assertEqual(Design.from_dict({}), Design())
        self.assertEqual(Design.from_dict({"body": "dots"}), Design(body="dots"))

    def test_colors_are_normalized_and_checked(self):
        self.assertEqual(Paint(color="#ABCDEF").color, "#abcdef")
        for bad in ("red", "#fff", "#12345g", None):
            with self.assertRaises(ValueError):
                Paint(color=bad)
        with self.assertRaises(ValueError):
            Design(background="white")

    def test_unknown_shapes_and_bad_values_are_refused(self):
        for bad in ({"body": "blob"}, {"eye_frame": "blob"}, {"eye_ball": "blob"},
                    {"margin": -1}, {"margin": 99}):
            with self.assertRaises(ValueError):
                Design(**bad)
        with self.assertRaises(ValueError):
            Paint(kind="conic")
        with self.assertRaises(ValueError):
            Logo(b"x", "image/png", size=0.9)
        with self.assertRaises(ValueError):
            Logo(b"x", "image/png", backdrop="star")

    def test_with_changes_one_thing(self):
        d = Design().with_(body="dots")
        self.assertEqual((d.body, d.eye_frame), ("dots", "square"))


class LogoTypeTests(unittest.TestCase):
    def test_a_logo_type_that_is_not_an_image_type_is_refused(self):
        # The type is written into the exported SVG, so a library file edited by
        # hand must not be able to put anything else there.
        with self.assertRaises(ValueError):
            Logo(data=b"x", mime='image/png" onload="alert(1)')
        saved = Design(logo=Logo(data=b"x", mime="image/png")).to_dict()
        saved["logo"]["mime"] = 'text/html"><script>'
        with self.assertRaises(ValueError):
            Design.from_dict(saved)


if __name__ == "__main__":
    unittest.main()
