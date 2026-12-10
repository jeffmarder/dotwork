# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest

from dotwork import content


class ContentTests(unittest.TestCase):
    def test_url_gains_https_only_without_a_scheme(self):
        self.assertEqual(content.url(" example.org/a "), "https://example.org/a")
        self.assertEqual(content.url("http://example.org"), "http://example.org")
        self.assertEqual(content.url("mailto:a@example.org"), "mailto:a@example.org")
        self.assertEqual(content.url(""), "")

    def test_wifi_escapes_its_special_characters(self):
        self.assertEqual(content.wifi("Cafe; Net", 'p:a"s\\s,'),
                         'WIFI:T:WPA;S:Cafe\\; Net;P:p\\:a\\"s\\\\s\\,;;')

    def test_open_wifi_has_no_password_and_hidden_is_marked(self):
        self.assertEqual(content.wifi("Open", "ignored", "nopass", hidden=True),
                         "WIFI:T:nopass;S:Open;H:true;;")
        with self.assertRaises(ValueError):
            content.wifi("x", "y", "WPA9")

    def test_contact_leaves_out_empty_fields(self):
        card = content.contact(first="Ada", last="Lovelace", email="ada@example.org")
        self.assertEqual(card.split("\r\n"),
                         ["BEGIN:VCARD", "VERSION:3.0", "N:Lovelace;Ada;;;", "FN:Ada Lovelace",
                          "EMAIL:ada@example.org", "END:VCARD", ""])

    def test_contact_escapes_and_builds_the_address(self):
        card = content.contact(first="A;B", organization="Smith, Jones", city="Paris",
                               note="one\ntwo")
        self.assertIn("N:;A\\;B;;;", card)
        self.assertIn("ORG:Smith\\, Jones", card)
        self.assertIn("ADR:;;;Paris;;;", card)
        self.assertIn("NOTE:one\\ntwo", card)

    def test_contact_with_only_an_organization_is_named_after_it(self):
        self.assertIn("FN:Example Ltd", content.contact(organization="Example Ltd"))

    def test_email_encodes_subject_and_body(self):
        self.assertEqual(content.email("a@example.org"), "mailto:a@example.org")
        self.assertEqual(content.email("a@example.org", "Hi there", "1 & 2"),
                         "mailto:a@example.org?subject=Hi%20there&body=1%20%26%202")

    def test_phone_and_sms_keep_only_what_is_dialled(self):
        self.assertEqual(content.phone("+1 (555) 010-2030"), "tel:+15550102030")
        self.assertEqual(content.sms("555 0102", "See you: at 5"), "SMSTO:5550102:See you: at 5")


if __name__ == "__main__":
    unittest.main()
