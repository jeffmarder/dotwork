// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick

// Text as the app shows it: plain (never interpreted as markup), system font.
Text {
    textFormat: Text.PlainText
    color: Theme.text
    font.pixelSize: 14
    elide: Text.ElideRight
}
