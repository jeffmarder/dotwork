# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import tempfile
import unittest
import xml.etree.ElementTree as ET

from PySide6.QtGui import QColor, QGuiApplication, QImage

from dotwork import encoder, raster, render, shapes
from dotwork.design import Design, Logo, Paint

app = QGuiApplication.instance() or QGuiApplication([])

SVG = "{http://www.w3.org/2000/svg}"
TEXT = "https://example.org/dotwork"
LOGO_SVG = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10">'
            b'<rect width="20" height="10" fill="#ff0000"/></svg>')


def red_png(w=8, h=8) -> bytes:
    image = QImage(w, h, QImage.Format.Format_ARGB32)
    image.fill(QColor("#ff0000"))
    return raster.png_bytes(image)


class SvgTests(unittest.TestCase):
    def setUp(self):
        self.m = encoder.encode(TEXT, "M")

    def parse(self, design, **kw):
        return ET.fromstring(render.to_svg(self.m, design, **kw))

    def test_every_shape_gives_a_well_formed_document(self):
        designs = ([Design(body=k) for k in shapes.BODIES]
                   + [Design(eye_frame=k) for k in shapes.EYE_FRAMES]
                   + [Design(eye_ball=k) for k in shapes.EYE_BALLS])
        for d in designs:
            root = self.parse(d)
            paths = root.findall(f".//{SVG}path")
            self.assertEqual(len(paths), 3, d)  # body, eye frames, eye balls
            self.assertTrue(all(p.get("d").startswith("M") for p in paths), d)

    def test_a_big_code_is_split_into_paths_qt_will_read_whole(self):
        big = encoder.encode("Dotwork " * 125, "M")
        root = ET.fromstring(render.to_svg(big, Design(body="dots")))
        paths = root.findall(f".//{SVG}path")
        self.assertGreater(len(paths), 3)
        for p in paths:
            d = p.get("d")
            self.assertLess(d.count("L") + d.count("M") + 6 * d.count("A"), 32767)

    def test_view_box_counts_the_quiet_zone(self):
        root = self.parse(Design(margin=3), pixels=500)
        side = self.m.size + 6
        self.assertEqual(root.get("viewBox"), f"0 0 {side} {side}")
        self.assertEqual((root.get("width"), root.get("height")), ("500", "500"))

    def test_background_is_a_rect_and_transparent_has_none(self):
        self.assertEqual(self.parse(Design(background="#ffeedd")).find(f"{SVG}rect").get("fill"),
                         "#ffeedd")
        self.assertIsNone(self.parse(Design(background=None)).find(f"{SVG}rect"))

    def test_solid_fill_has_no_gradient(self):
        root = self.parse(Design(fill=Paint(color="#123456")))
        self.assertIsNone(root.find(f"{SVG}defs"))
        self.assertEqual({p.get("fill") for p in root.iter(f"{SVG}path")}, {"#123456"})

    def test_gradients_and_eye_colors(self):
        root = self.parse(Design(fill=Paint("linear", "#ff0000", "#0000ff", 90),
                                 eye_ball_color="#00ff00"))
        g = root.find(f"{SVG}defs/{SVG}linearGradient")
        n = self.m.size
        self.assertEqual([float(g.get(k)) for k in ("x1", "y1", "x2", "y2")], [n / 2, 0, n / 2, n])
        self.assertEqual([p.get("fill") for p in root.iter(f"{SVG}path")],
                         ["url(#fill)", "url(#fill)", "#00ff00"])  # body, frames, balls
        root = self.parse(Design(fill=Paint("radial", "#ff0000", "#0000ff")))
        self.assertIsNotNone(root.find(f"{SVG}defs/{SVG}radialGradient"))

    def test_body_leaves_the_eyes_to_the_eye_shapes(self):
        cells = render.body_cells(self.m, Design())
        self.assertFalse(any(self.m.in_eye(x, y) for x, y in cells))
        dark = sum(sum(r) for r in self.m.rows)
        self.assertEqual(len(cells), dark - 3 * 33)  # a finder pattern has 33 dark modules

    def test_logo_is_embedded_centerd_and_keeps_its_shape(self):
        logo = raster.logo_from_bytes(LOGO_SVG, size=0.3)
        self.assertEqual((logo.mime, logo.aspect), ("image/svg+xml", 2.0))
        root = self.parse(Design(logo=logo))
        image = root.find(f".//{SVG}image")
        x, y, w, h = (float(image.get(k)) for k in ("x", "y", "width", "height"))
        n = self.m.size
        self.assertAlmostEqual(w, 0.3 * n, places=2)
        self.assertAlmostEqual(h, 0.15 * n, places=2)
        self.assertAlmostEqual(x + w / 2, n / 2, places=2)
        self.assertAlmostEqual(y + h / 2, n / 2, places=2)
        self.assertTrue(image.get("href").startswith("data:image/svg+xml;base64,"))
        self.assertIsNone(self.parse(Design(logo=logo), logo=False).find(f".//{SVG}image"))

    def test_logo_clears_the_modules_behind_it_only_when_asked(self):
        full = render.body_cells(self.m, Design())
        logo = Logo(red_png(), "image/png", size=0.3)
        cleared = render.body_cells(self.m, Design(logo=logo))
        self.assertLess(len(cleared), len(full))
        c = self.m.size // 2
        self.assertFalse(any(abs(x - c) <= 3 and abs(y - c) <= 3 for x, y in cleared))
        kept = Logo(red_png(), "image/png", size=0.3, clear=False)
        self.assertEqual(render.body_cells(self.m, Design(logo=kept)), full)
        self.assertEqual(render.cleared_fraction(self.m, Design(logo=kept)), 0)
        self.assertGreater(render.cleared_fraction(self.m, Design(logo=logo)), 0.08)

    def test_each_backdrop_clears_a_different_area(self):
        counts = {b: len(render.body_cells(self.m, Design(
            logo=Logo(red_png(), "image/png", size=0.5, backdrop=b, padding=0)))) for b in
            ("square", "rounded", "circle")}
        self.assertLess(counts["circle"], counts["square"])  # the circle goes round the corners
        self.assertLess(counts["square"], counts["rounded"])


class RasterTests(unittest.TestCase):
    def setUp(self):
        self.m = encoder.encode(TEXT, "H")

    def test_image_has_the_asked_size_and_colors(self):
        image = raster.to_image(self.m, Design(fill=Paint(color="#0000ff"), background="#ffff00"), 420)
        self.assertEqual((image.width(), image.height()), (420, 420))
        self.assertEqual(image.pixelColor(3, 3).name(), "#ffff00")
        scale = 420 / (self.m.size + 8)
        inside_eye = round(4.5 * scale)  # the middle of the top-left eye's first module
        self.assertEqual(image.pixelColor(inside_eye, inside_eye).name(), "#0000ff")

    def test_transparent_background_stays_transparent(self):
        image = raster.to_image(self.m, Design(background=None), 300)
        self.assertEqual(image.pixelColor(2, 2).alpha(), 0)

    def test_gradient_runs_from_one_color_to_the_other(self):
        image = raster.to_image(self.m, Design(fill=Paint("linear", "#ff0000", "#0000ff", 0)), 400)
        scale = 400 / (self.m.size + 8)
        y = round(4.5 * scale)
        left = image.pixelColor(round(4.5 * scale), y)
        right = image.pixelColor(round((4 + self.m.size - 0.5) * scale), y)
        self.assertGreater(left.red(), 200)
        self.assertGreater(right.blue(), 200)

    def test_logo_is_painted_in_the_middle(self):
        for data, mime in ((red_png(), "image/png"), (LOGO_SVG, "image/svg+xml")):
            logo = raster.logo_from_bytes(data, size=0.3)
            image = raster.to_image(self.m, Design(logo=logo), 400)
            self.assertEqual(image.pixelColor(200, 200).name(), "#ff0000", mime)

    def test_other_image_formats_are_stored_as_png(self):
        image = QImage(4, 2, QImage.Format.Format_RGB32)
        image.fill(QColor("#00ff00"))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "logo.bmp")
            image.save(path, "BMP")
            logo = raster.load_logo(path)
        self.assertEqual((logo.mime, logo.aspect), ("image/png", 2.0))
        self.assertTrue(logo.data.startswith(b"\x89PNG"))

    def test_a_file_that_is_not_an_image_is_refused(self):
        with self.assertRaises(raster.LogoProblem):
            raster.logo_from_bytes(b"not an image")
        with self.assertRaises(raster.LogoProblem):
            raster.load_logo("/nonexistent/logo.png")

    def test_saving_writes_both_formats(self):
        with tempfile.TemporaryDirectory() as d:
            png, svg = os.path.join(d, "a.png"), os.path.join(d, "a.svg")
            raster.save_png(self.m, Design(body="dots"), png, 256)
            raster.save_svg(self.m, Design(body="dots"), svg, 256)
            self.assertEqual(QImage(png).width(), 256)
            with open(svg, encoding="utf-8") as f:
                self.assertEqual(ET.fromstring(f.read()).tag, f"{SVG}svg")


if __name__ == "__main__":
    unittest.main()
