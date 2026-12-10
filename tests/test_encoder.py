# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest

from dotwork import encoder

FINDER = ("1111111", "1000001", "1011101", "1011101", "1011101", "1000001", "1111111")


class EncoderTests(unittest.TestCase):
    def test_short_text_gives_the_smallest_symbol(self):
        m = encoder.encode("hi", "L")
        self.assertEqual((m.version, m.size), (1, 21))
        self.assertEqual(len(m.rows), 21)
        self.assertTrue(all(len(r) == 21 for r in m.rows))

    def test_finder_patterns_sit_at_the_three_eyes(self):
        m = encoder.encode("https://example.org/a/longer/address", "Q")
        for ex, ey in m.eyes:
            got = tuple("".join("1" if m.dark(ex + x, ey + y) else "0" for x in range(7))
                        for y in range(7))
            self.assertEqual(got, FINDER)
        self.assertTrue(m.in_eye(0, 0) and m.in_eye(m.size - 1, 6) and m.in_eye(6, m.size - 1))
        self.assertFalse(m.in_eye(7, 0) or m.in_eye(m.size - 1, m.size - 1))

    def test_more_correction_needs_a_bigger_symbol(self):
        text = "x" * 60
        sizes = [encoder.encode(text, ec).size for ec in encoder.EC_LEVELS]
        self.assertEqual(sizes, sorted(sizes))
        self.assertLess(sizes[0], sizes[-1])

    def test_outside_the_symbol_is_light(self):
        m = encoder.encode("hi")
        self.assertFalse(m.dark(-1, 0) or m.dark(0, m.size))

    def test_too_much_text_is_refused(self):
        with self.assertRaises(encoder.TooLong):
            encoder.encode("x" * 8000, "H")

    def test_empty_text_and_unknown_level_are_refused(self):
        with self.assertRaises(ValueError):
            encoder.encode("")
        with self.assertRaises(ValueError):
            encoder.encode("hi", "Z")


if __name__ == "__main__":
    unittest.main()
