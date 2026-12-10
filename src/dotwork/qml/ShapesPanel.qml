// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick

Column {
    spacing: 18

    Txt { text: "Shapes"; font.pixelSize: 20; font.weight: Font.DemiBold }
    ShapeGrid { width: parent.width; title: "Body"; group: "body"; key: "body"; model: app.bodies }
    ShapeGrid { width: parent.width; title: "Eye frame"; group: "frame"; key: "eyeFrame"; model: app.eyeFrames }
    ShapeGrid { width: parent.width; title: "Eye ball"; group: "ball"; key: "eyeBall"; model: app.eyeBalls }
}
