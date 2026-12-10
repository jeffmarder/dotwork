# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, UTC

from PySide6.QtCore import QUrl
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from dotwork import content, raster, sample
from dotwork.app import build
from dotwork.controller import Controller, file_name, friendly_date
from dotwork.library import Library

app = QApplication.instance() or QApplication([])


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lib = Library(os.path.join(self.tmp.name, "library"))
        self.c = Controller(self.lib)
        self.notices = []
        self.c.notice.connect(self.notices.append)

    def logo_file(self, name="logo.png"):
        image = QImage(8, 4, QImage.Format.Format_ARGB32)
        image.fill(QColor("#ff0000"))
        path = os.path.join(self.tmp.name, name)
        image.save(path)
        return QUrl.fromLocalFile(path)


class EditingTests(Base):
    def test_a_new_code_is_empty_until_the_form_says_something(self):
        self.c.newCode()
        self.assertEqual((self.c.view, self.c.kind, self.c.hasCode, self.c.dirty),
                         ("editor", "url", False, False))
        self.c.setField("address", "example.org")
        self.assertTrue(self.c.hasCode and self.c.dirty)
        self.assertEqual(self.c.sizeText, "25 × 25 modules")
        self.assertFalse(self.c.preview_image(200).isNull())

    def test_every_change_gives_the_preview_a_new_address(self):
        self.c.newCode()
        seen = {self.c.previewSource}
        self.c.setField("address", "example.org")
        seen.add(self.c.previewSource)
        self.c.setDesign("body", "dots")
        seen.add(self.c.previewSource)
        self.c.setDesign("color", "#ff0000")
        seen.add(self.c.previewSource)
        self.assertEqual(len(seen), 4)

    def test_changing_the_kind_changes_the_form(self):
        self.c.newCode()
        self.c.kind = "wifi"
        self.assertEqual([f["name"] for f in self.c.fieldSpecs],
                         ["ssid", "password", "security", "hidden"])
        self.c.setField("ssid", "Net")
        self.assertTrue(self.c.hasCode)
        self.c.kind = "nonsense"
        self.assertEqual(self.c.kind, "wifi")

    def test_design_values_are_set_and_nonsense_is_ignored(self):
        self.c.newCode()
        for key, value in (("body", "fluid"), ("eyeFrame", "leaf"), ("eyeBall", "drop"),
                           ("fillKind", "linear"), ("color", "#112233"), ("color2", "#445566"),
                           ("angle", 90), ("eyeFrameColor", "#aa0000"), ("background", "")):
            self.c.setDesign(key, value)
        d = self.c.design
        self.assertEqual((d["body"], d["eyeFrame"], d["eyeBall"], d["fillKind"], d["color"],
                          d["color2"], d["angle"], d["eyeFrameColor"], d["eyeBallColor"],
                          d["background"]),
                         ("fluid", "leaf", "drop", "linear", "#112233", "#445566", 90.0,
                          "#aa0000", "", ""))
        before = self.c.design
        for key, value in (("body", "blob"), ("color", "red"), ("fillKind", "conic"),
                           ("nothing", 1), ("background", "white"), ("logoSize", 0.3)):
            self.c.setDesign(key, value)
        self.assertEqual(self.c.design, before)

    def test_too_much_text_is_a_problem_not_a_crash(self):
        self.c.newCode()
        self.c.kind = "text"
        self.c.setField("text", "x" * 8000)
        self.assertFalse(self.c.hasCode)
        self.assertIn("too much", self.c.problem)
        self.c.setField("text", "short")
        self.assertTrue(self.c.hasCode)
        self.assertEqual(self.c.problem, "")

    def test_a_logo_raises_the_correction_level_and_can_be_adjusted_and_removed(self):
        self.c.newCode()
        self.c.setField("address", "example.org/a/rather/longer/address/than/before")
        plain = self.c.sizeText
        self.c.setLogo(self.logo_file())
        self.assertTrue(self.c.design["hasLogo"])
        self.assertNotEqual(self.c.sizeText, plain)  # level H needs a bigger symbol
        self.c.setDesign("logoSize", 0.3)
        self.c.setDesign("logoBackdrop", "circle")
        self.c.setDesign("logoClear", False)
        d = self.c.design
        self.assertEqual((d["logoSize"], d["logoBackdrop"], d["logoClear"]), (0.3, "circle", False))
        self.assertFalse(self.c.logo_image(64).isNull())
        self.c.setLogo(self.logo_file("other.png"))  # another image keeps the settings
        self.assertEqual(self.c.design["logoBackdrop"], "circle")
        self.c.removeLogo()
        self.assertFalse(self.c.design["hasLogo"])
        self.assertEqual(self.c.sizeText, plain)

    def test_a_big_logo_is_warned_about(self):
        self.c.newCode()
        self.c.setField("address", "example.org")
        square = QImage(8, 8, QImage.Format.Format_ARGB32)
        square.fill(QColor("#ff0000"))
        path = os.path.join(self.tmp.name, "square.png")
        square.save(path)
        self.c.setLogo(QUrl.fromLocalFile(path))
        self.c.setDesign("logoSize", 0.15)
        self.assertFalse(self.c.logoTooBig)
        self.c.setDesign("logoSize", 0.4)
        self.assertTrue(self.c.logoTooBig)

    def test_a_file_that_is_not_an_image_leaves_the_design_alone(self):
        self.c.newCode()
        path = os.path.join(self.tmp.name, "notes.txt")
        with open(path, "w") as f:
            f.write("hello")
        self.c.setLogo(QUrl.fromLocalFile(path))
        self.assertFalse(self.c.design["hasLogo"])
        self.assertIn("notes.txt", self.notices[-1])

    def test_recent_colors_are_newest_first_without_repeats(self):
        for value in ("#111111", "#222222", "#111111", "nonsense"):
            self.c.rememberColor(value)
        self.assertEqual(self.c.recentColors, ["#111111", "#222222"])


class LibraryAndExportTests(Base):
    def make(self, title="Menu"):
        self.c.newCode()
        self.c.title = title
        self.c.description = "For the board"
        self.c.setField("address", "example.org/menu")
        self.c.setDesign("body", "dots")

    def test_nothing_to_save_is_said_so(self):
        self.c.newCode()
        self.assertFalse(self.c.save())
        self.assertEqual(self.c.library, [])

    def test_save_then_open_gives_the_same_code_back(self):
        self.make()
        self.c.setLogo(self.logo_file())
        self.assertTrue(self.c.save())
        self.assertFalse(self.c.dirty)
        (card,) = self.c.library
        self.assertEqual((card["title"], card["description"], card["kind"], card["date"]),
                         ("Menu", "For the board", "Web address", "Today"))
        self.assertTrue(os.path.isfile(QUrl(card["preview"].split("?")[0]).toLocalFile()))
        design = self.c.design
        other = Controller(self.lib)
        other.openCode(card["id"])
        self.assertEqual((other.title, other.kind, other.fields, other.design),
                         ("Menu", "url", {"address": "example.org/menu"}, design))
        self.assertTrue(other.hasCode and other.saved and not other.dirty)

    def test_saving_twice_changes_the_one_code(self):
        self.make()
        self.c.save()
        self.c.title = "Menu, spring"
        self.assertTrue(self.c.dirty)
        self.c.save()
        self.assertEqual([e["title"] for e in self.c.library], ["Menu, spring"])

    def test_leaving_without_saving_keeps_the_library_as_it_was(self):
        self.make()
        self.c.save()
        self.c.setDesign("body", "stars")
        self.c.showLibrary()
        self.assertEqual(self.c.view, "library")
        self.c.openCode(self.c.library[0]["id"])
        self.assertEqual(self.c.design["body"], "dots")

    def test_delete(self):
        self.make()
        self.c.save()
        self.c.deleteCode(self.c.library[0]["id"])
        self.assertEqual(self.c.library, [])

    def test_a_code_that_is_gone_cannot_be_opened(self):
        self.c.openCode("0" * 32)
        self.assertEqual(self.c.view, "library")
        self.assertTrue(self.notices)

    def test_a_design_from_a_newer_version_opens_plain_instead_of_failing(self):
        self.make()
        self.c.save()
        entry = self.lib.entries()[0]
        entry.design["body"] = "a-shape-from-the-future"
        self.lib.save(entry, None)
        self.c.openCode(entry.id)
        self.assertEqual((self.c.view, self.c.design["body"]), ("editor", "square"))
        self.assertTrue(self.c.hasCode)

    def test_export_writes_png_and_svg_by_the_file_ending(self):
        self.make()
        png = os.path.join(self.tmp.name, "out.png")
        svg = os.path.join(self.tmp.name, "out.svg")
        bare = os.path.join(self.tmp.name, "bare")
        self.assertTrue(self.c.exportTo(QUrl.fromLocalFile(png), 512))
        self.assertTrue(self.c.exportTo(QUrl.fromLocalFile(svg), 512))
        self.assertTrue(self.c.exportTo(QUrl.fromLocalFile(bare), 256))
        self.assertEqual(QImage(png).width(), 512)
        self.assertEqual(QImage(bare + ".png").width(), 256)
        with open(svg, encoding="utf-8") as f:
            self.assertTrue(ET.fromstring(f.read()).tag.endswith("svg"))

    def test_export_with_nothing_or_nowhere_to_write_fails_quietly(self):
        self.c.newCode()
        self.assertFalse(self.c.exportTo(QUrl.fromLocalFile(os.path.join(self.tmp.name, "a.png")), 64))
        self.make()
        self.assertFalse(self.c.exportTo(QUrl.fromLocalFile("/nonexistent-folder/a.png"), 64))
        self.assertIn("could not be written", self.notices[-1])

    def test_sample_library_fills_and_every_code_opens(self):
        sample.fill(self.lib)
        cards = self.c.library
        self.assertEqual(len(cards), 7)
        for card in cards:
            self.c.openCode(card["id"])
            self.assertTrue(self.c.hasCode, card["title"])


class HelperTests(unittest.TestCase):
    def test_friendly_dates(self):
        now = datetime(2026, 12, 9, 15, 0, tzinfo=UTC)
        self.assertEqual(friendly_date("2026-12-09T12:00:00+00:00", now), "Today")
        self.assertEqual(friendly_date("2026-12-08T12:00:00+00:00", now), "Yesterday")
        self.assertEqual(friendly_date("2026-11-21T12:00:00+00:00", now), "21 Nov")
        self.assertEqual(friendly_date("2025-11-21T12:00:00+00:00", now), "21 Nov 2025")
        self.assertEqual(friendly_date("nonsense", now), "")

    def test_file_names(self):
        self.assertEqual(file_name("Corner Cafe Wi-Fi"), "Corner Cafe Wi-Fi")
        self.assertEqual(file_name('a/b\\c: "d"?'), "a b c d")
        self.assertEqual(file_name("  ..  "), "code")

    def test_forms_build_what_the_builders_build(self):
        self.assertEqual(content.build("url", {"address": "example.org"}), "https://example.org")
        self.assertEqual(content.build("url", {"address": "  "}), "")
        self.assertEqual(content.build("wifi", {"ssid": "Net", "password": "pw"}),
                         content.wifi("Net", "pw"))
        self.assertEqual(content.build("contact", {}), "")
        self.assertEqual(content.build("contact", {"first": "Ada"}), content.contact(first="Ada"))
        self.assertEqual(content.build("phone", {"number": "call me"}), "")
        self.assertEqual(content.build("sms", {"number": "555", "message": "hi"}), "SMSTO:555:hi")
        self.assertEqual({k["id"] for k in content.KINDS},
                         {"url", "text", "wifi", "contact", "email", "phone", "sms"})


class InterfaceTests(Base):
    """The window loads, in every view, without a single QML warning."""

    def test_every_view_loads_without_warnings(self):
        sample.fill(self.lib)
        warnings = []
        engine = build(self.c)
        engine.warnings.connect(lambda ws: warnings.extend(w.toString() for w in ws))
        self.assertTrue(engine.rootObjects(), "Main.qml did not load")
        window = engine.rootObjects()[0]
        self.c.openCode(self.c.library[0]["id"])
        for section in ("content", "shapes", "colors", "logo"):
            self.c.section = section
            app.processEvents()
        self.c.setLogo(self.logo_file())
        self.c.kind = "contact"
        self.c.newCode()
        self.c.showLibrary()
        app.processEvents()
        self.assertFalse(window.grabWindow().isNull())
        del window
        del engine
        self.assertEqual(warnings, [])

    def test_labels_are_never_interpreted_as_markup(self):
        qml = os.path.join(os.path.dirname(raster.__file__), "qml")
        for name in sorted(os.listdir(qml)):
            if name.endswith(".qml") and name != "Txt.qml":
                with open(os.path.join(qml, name), encoding="utf-8") as f:
                    text = f.read()
                self.assertNotRegex(text, r"(?m)^\s*(Label|Text)\s*\{", f"{name}: use Txt")


if __name__ == "__main__":
    unittest.main()
