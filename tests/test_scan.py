# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""Every shape must still read back as the text that went in.

This scans a clean, straight-on render, which is the easiest case there is:
passing here says a shape is not broken, not that every phone camera will
like it on paper.
"""

import os
import unittest

from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

from support import scan
from dotwork import content, encoder, raster, render, shapes
from dotwork.design import Design, Logo, Paint

app = QGuiApplication.instance() or QGuiApplication([])

TEXT = "https://example.org/dotwork?ref=scan-test"


def logo(**kw) -> Logo:
    image = QImage(16, 16, QImage.Format.Format_ARGB32)
    image.fill(QColor("#1d99f3"))
    return Logo(raster.png_bytes(image), "image/png", **kw)


@unittest.skipUnless(scan.available(), "needs g++ and ZXing's headers to build the test reader")
class ScanTests(unittest.TestCase):
    def read(self, design, text=TEXT, ec="M", pixels=600):
        return scan.scan(raster.to_image(encoder.encode(text, ec), design, pixels))

    def test_every_body_shape_scans(self):
        for name in shapes.BODIES:
            self.assertEqual(self.read(Design(body=name)), TEXT, name)

    def test_every_eye_frame_scans(self):
        for name in shapes.EYE_FRAMES:
            self.assertEqual(self.read(Design(eye_frame=name)), TEXT, name)

    def test_every_eye_ball_scans(self):
        for name in shapes.EYE_BALLS:
            self.assertEqual(self.read(Design(eye_ball=name)), TEXT, name)

    def test_shapes_scan_in_a_large_symbol_too(self):
        text = "Dotwork " * 125  # a thousand characters: 121 modules a side
        for name in shapes.BODIES:
            self.assertEqual(self.read(Design(body=name), text, pixels=1500), text, name)

    def test_a_large_svg_scans_when_read_the_way_other_qt_programs_read_it(self):
        # No trusted-source option here: this is Gwenview or Plasma opening
        # the exported file, with Qt's limit on the length of a path.
        text = "Dotwork " * 125
        m = encoder.encode(text, "M")
        for name in ("fluid", "dots", "tiles"):
            image = QImage(1500, 1500, QImage.Format.Format_ARGB32_Premultiplied)
            painter = QPainter(image)
            QSvgRenderer(render.to_svg(m, Design(body=name), 1500).encode()).render(painter)
            painter.end()
            self.assertEqual(scan.scan(image), text, name)

    def test_colors_gradients_and_colored_eyes_scan(self):
        for d in (Design(fill=Paint(color="#1b668f"), background="#fdf3d0"),
                  Design(body="fluid", fill=Paint("linear", "#1d99f3", "#9b59b6", 45)),
                  Design(body="dots", fill=Paint("radial", "#27ae60", "#1b668f")),
                  Design(eye_frame="circle", eye_ball="circle", eye_frame_color="#da4453",
                         eye_ball_color="#8f4300")):
            self.assertEqual(self.read(d), TEXT, d)

    def test_a_logo_scans_at_the_highest_correction_level(self):
        for backdrop in ("square", "rounded", "circle"):
            d = Design(body="rounded", logo=logo(size=0.22, backdrop=backdrop))
            self.assertEqual(self.read(d, ec="H"), TEXT, backdrop)

    def test_the_svg_export_scans_with_its_embedded_logo(self):
        m = encoder.encode(TEXT, "H")
        svg = render.to_svg(m, Design(body="fluid", eye_frame="leaf", logo=logo()), 600)
        image = QImage(600, 600, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(QColor("#ffffff"))
        painter = QPainter(image)
        QSvgRenderer(svg.encode()).render(painter)
        painter.end()
        self.assertEqual(image.pixelColor(300, 300).name(), "#1d99f3")  # the logo was drawn
        self.assertEqual(scan.scan(image), TEXT)

    def test_the_app_icon_is_a_code_that_leads_to_the_project_page(self):
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(here, "data", "io.github.jeffmarder.Dotwork.svg")
        for pixels in (256, 512):
            image = QImage(pixels, pixels, QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(QColor("#eff0f1"))  # a light panel behind the icon
            painter = QPainter(image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            QSvgRenderer(path).render(painter)
            painter.end()
            self.assertEqual(scan.scan(image), "https://github.com/jeffmarder/dotwork", pixels)

    def test_each_kind_of_content_reads_back_exactly(self):
        for text in (content.wifi("Café; Net", "pa:ss"),
                     content.contact(first="Ada", last="Lovelace", mobile="+1 555 0100",
                                     email="ada@example.org", city="London"),
                     content.email("a@example.org", "Hello", "Grüße"),
                     content.phone("+1 555 0100"), content.sms("5550100", "On my way"),
                     "日本語のテキスト"):
            self.assertEqual(self.read(Design(), text), text)


if __name__ == "__main__":
    unittest.main()
