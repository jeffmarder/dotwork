// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls

// The colors of the code, its eyes and its background. Each color is a
// chip that opens the picker.
Column {
    id: root

    readonly property var d: app.design
    readonly property bool gradient: d.fillKind !== "solid"
    readonly property color c1: d.color
    readonly property color c2: d.color2
    readonly property color bg: d.background || "#ffffff"
    // The weakest pair of colors a reader has to tell apart.
    readonly property real weakest: {
        let worst = Theme.contrast(c1, bg)
        if (gradient)
            worst = Math.min(worst, Theme.contrast(c2, bg))
        if (d.eyeFrameColor)
            worst = Math.min(worst, Theme.contrast(Qt.color(d.eyeFrameColor), bg))
        if (d.eyeBallColor)
            worst = Math.min(worst, Theme.contrast(Qt.color(d.eyeBallColor), bg))
        return worst
    }

    spacing: 14

    Txt { text: "Colors"; font.pixelSize: 20; font.weight: Font.DemiBold }

    Txt { text: "Code"; font.weight: Font.DemiBold }
    Segmented {
        width: parent.width
        model: [{ id: "solid", label: "Solid" }, { id: "linear", label: "Linear" }, { id: "radial", label: "Radial" }]
        current: root.d.fillKind
        onPicked: id => app.setDesign("fillKind", id)
    }
    Row {
        width: parent.width
        spacing: 8
        ColorChip { width: root.gradient ? (parent.width - 8) / 2 : parent.width; key: "color"; label: root.gradient ? "From" : "Color" }
        ColorChip { visible: root.gradient; width: (parent.width - 8) / 2; key: "color2"; label: "To" }
    }
    Rectangle {
        visible: root.gradient
        width: parent.width
        height: 20
        radius: 10
        border.width: 1
        border.color: Theme.fieldBorder
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: root.c1 }
            GradientStop { position: 1; color: root.c2 }
        }
    }
    Row {
        visible: root.d.fillKind === "linear"
        width: parent.width
        spacing: 12
        Txt { id: angleLabel; text: "Angle"; font.pixelSize: 12; font.weight: Font.DemiBold; color: Theme.subtle; anchors.verticalCenter: parent.verticalCenter }
        Slider {
            width: parent.width - angleLabel.width - angleValue.width - 24
            from: 0; to: 360
            value: root.d.angle
            onMoved: app.setDesign("angle", Math.round(value / 5) * 5)
            Accessible.name: "Gradient angle"
            anchors.verticalCenter: parent.verticalCenter
        }
        Txt { id: angleValue; width: 36; text: Math.round(root.d.angle) + "°"; font.pixelSize: 13; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter }
    }

    Item { width: 1; height: 2 }
    Txt { text: "Eyes"; font.weight: Font.DemiBold }
    Repeater {
        model: [{ key: "eyeFrameColor", label: "Frames" }, { key: "eyeBallColor", label: "Balls" }]
        Column {
            id: eye
            required property var modelData
            readonly property bool own: !!root.d[modelData.key]
            width: root.width
            spacing: 6
            CheckBox {
                text: eye.modelData.label + " in their own color"
                checked: eye.own
                onToggled: app.setDesign(eye.modelData.key, checked ? root.d.color : "")
            }
            ColorChip {
                visible: eye.own
                width: parent.width
                key: eye.modelData.key
                label: eye.modelData.label
            }
        }
    }

    Item { width: 1; height: 2 }
    Txt { text: "Background"; font.weight: Font.DemiBold }
    Row {
        width: parent.width
        spacing: 8
        CheckBox {
            id: transparent
            width: (parent.width - 8) / 2
            height: 52
            text: "Transparent"
            checked: !root.d.background
            onToggled: app.setDesign("background", checked ? "" : "#ffffff")
        }
        ColorChip { visible: !!root.d.background; width: (parent.width - 8) / 2; key: "background"; label: "Color" }
    }

    Item { width: 1; height: 2 }
    Note {
        width: parent.width
        warning: root.weakest < 3 || Theme.luma(root.c1) > Theme.luma(root.bg)
        text: root.weakest < 3 ? "Too close to the background: it may not scan"
            : warning ? "Light on dark: some older readers refuse these"
            : !root.d.background ? "Easy to scan on a light surface"
            : "Easy to scan against the background"
    }
}
