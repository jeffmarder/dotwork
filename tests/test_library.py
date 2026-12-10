# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone, UTC

from dotwork.library import Entry, Library

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lib = Library(os.path.join(self.tmp.name, "library"))

    def test_an_empty_or_missing_library_lists_nothing(self):
        self.assertEqual(self.lib.entries(), [])

    def test_save_gives_an_id_and_dates_and_reads_back(self):
        e = self.lib.save(Entry(title="Wi-Fi", description="Café", kind="wifi",
                                fields={"ssid": "Net", "hidden": True}, design={"body": "dots"}),
                          b"png-bytes", T0)
        self.assertRegex(e.id, r"^[0-9a-f]{32}$")
        self.assertEqual((e.created, e.modified), (T0.isoformat(), T0.isoformat()))
        back = self.lib.load(e.id)
        self.assertEqual(back, e)
        with open(self.lib.preview_path(e.id), "rb") as f:
            self.assertEqual(f.read(), b"png-bytes")

    def test_saving_again_keeps_the_id_and_created_date(self):
        e = self.lib.save(Entry(title="One"), b"a", T0)
        e.title = "Two"
        again = self.lib.save(e, b"b", T0 + timedelta(hours=1))
        self.assertEqual((again.id, again.created), (e.id, T0.isoformat()))
        self.assertEqual(self.lib.load(e.id).title, "Two")
        self.assertEqual(len(self.lib.entries()), 1)
        with open(self.lib.preview_path(e.id), "rb") as f:
            self.assertEqual(f.read(), b"b")

    def test_entries_come_most_recently_changed_first(self):
        for i, title in enumerate(("old", "new", "middle")):
            self.lib.save(Entry(title=title), None, T0 + timedelta(days=(0, 2, 1)[i]))
        self.assertEqual([e.title for e in self.lib.entries()], ["new", "middle", "old"])

    def test_delete_removes_only_that_code(self):
        a = self.lib.save(Entry(title="a"), b"x", T0)
        b = self.lib.save(Entry(title="b"), b"x", T0)
        self.lib.delete(a.id)
        self.assertEqual([e.id for e in self.lib.entries()], [b.id])

    def test_damaged_and_foreign_folders_are_skipped_and_left_alone(self):
        good = self.lib.save(Entry(title="good"), b"x", T0)
        broken = os.path.join(self.lib.root, "0" * 32)
        os.makedirs(broken)
        with open(os.path.join(broken, "code.json"), "w") as f:
            f.write("{not json")
        os.makedirs(os.path.join(self.lib.root, "notes"))
        self.assertEqual([e.id for e in self.lib.entries()], [good.id])
        self.assertTrue(os.path.isdir(broken))

    def test_ids_that_could_leave_the_library_are_refused(self):
        for bad in ("../x", "", "abc", "/etc", "0" * 31 + "/"):
            with self.assertRaises(ValueError):
                self.lib.load(bad)
            with self.assertRaises(ValueError):
                self.lib.delete(bad)

    def test_the_file_is_plain_json_and_no_temporary_files_stay_behind(self):
        e = self.lib.save(Entry(title="Grüße"), b"x", T0)
        folder = os.path.join(self.lib.root, e.id)
        self.assertEqual(sorted(os.listdir(folder)), ["code.json", "preview.png"])
        with open(os.path.join(folder, "code.json"), encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual((d["title"], d["format"]), ("Grüße", 1))


if __name__ == "__main__":
    unittest.main()
