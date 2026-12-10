// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls
import QtQuick.Effects

// The color picker: a square for saturation and brightness, a slider for
// the hue, the value as text, and colors to pick at a click. It edits one
// design value live; the code behind it changes as you drag.
Popup {
    id: root

    property string key: ""
    property string label: ""
    // Hue is kept apart from the color: at no saturation a color has no
    // hue, and reading it back would send the slider home.
    property real h: 0
    property real s: 0
    property real v: 0
    readonly property color current: Qt.hsva(h, s, v, 1)
    property color probe

    function showing(k) { return opened && key === k }

    function load(value) {
        probe = value
        if (probe.hsvSaturation > 0 && probe.hsvValue > 0)
            h = Math.max(0, probe.hsvHue)
        s = probe.hsvSaturation
        v = probe.hsvValue
    }
    function commit() { app.setDesign(key, Theme.hex(current)) }
    function choose(value) { load(value); commit() }

    function openFor(item, k, text) {
        if (opened && key === k) { close(); return }
        if (opened)
            app.rememberColor(Theme.hex(current))
        key = k
        label = text
        load(app.design[k] || "#ffffff")
        const p = item.mapToItem(parent, item.width + 14, -60)
        // Beside the panel of controls, over the stage, so no control is covered.
        x = Math.max(12, Math.min(Math.max(p.x, 506), parent.width - width - 12))
        y = Math.max(12, Math.min(p.y, parent.height - height - 12))
        open()
    }

    padding: 18
    width: 300
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    onClosed: app.rememberColor(Theme.hex(current))

    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(120) } }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.ms(90) } }

    background: Rectangle {
        radius: 16
        color: Theme.surface
        border.width: 1
        border.color: Theme.cardBorder
        RectangularShadow {
            anchors.fill: parent
            z: -1
            offset.y: 10
            radius: parent.radius
            blur: 36
            color: Qt.rgba(0.14, 0.15, 0.16, Theme.dark ? 0.6 : 0.28)
        }
    }

    contentItem: Column {
        spacing: 14

        Txt { text: root.label; font.pixelSize: 15; font.weight: Font.DemiBold; width: parent.width }

        // Saturation left to right, brightness bottom to top.
        Rectangle {
            id: square
            width: parent.width
            height: 172
            radius: 12
            color: Qt.hsva(root.h, 1, 1, 1)

            Rectangle {
                anchors.fill: parent
                radius: parent.radius
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "#ffffffff" }
                    GradientStop { position: 1; color: "#00ffffff" }
                }
            }
            Rectangle {
                anchors.fill: parent
                radius: parent.radius
                gradient: Gradient {
                    GradientStop { position: 0; color: "#00000000" }
                    GradientStop { position: 1; color: "#ff000000" }
                }
                border.width: 1
                border.color: Qt.rgba(0, 0, 0, 0.2)
            }
            Rectangle {
                x: root.s * square.width - width / 2
                y: (1 - root.v) * square.height - height / 2
                width: 22; height: 22; radius: 11
                color: root.current
                border.width: 3
                border.color: "#ffffff"
                Rectangle {
                    anchors.fill: parent; anchors.margins: -1; radius: 12
                    color: "transparent"; border.width: 1; border.color: Qt.rgba(0, 0, 0, 0.45)
                }
            }
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.CrossCursor
                function set(mouse) {
                    root.s = Math.max(0, Math.min(1, mouse.x / width))
                    root.v = 1 - Math.max(0, Math.min(1, mouse.y / height))
                    root.commit()
                }
                onPressed: mouse => set(mouse)
                onPositionChanged: mouse => set(mouse)
            }
        }

        Slider {
            id: hue
            width: parent.width
            height: 22
            from: 0; to: 1
            value: root.h
            onMoved: { root.h = value; root.commit() }
            Accessible.name: "Hue"

            background: Rectangle {
                x: 0
                y: (hue.height - height) / 2
                width: hue.width
                height: 16
                radius: 8
                border.width: 1
                border.color: Qt.rgba(0, 0, 0, 0.2)
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.000; color: "#ff0000" }
                    GradientStop { position: 0.167; color: "#ffff00" }
                    GradientStop { position: 0.333; color: "#00ff00" }
                    GradientStop { position: 0.500; color: "#00ffff" }
                    GradientStop { position: 0.667; color: "#0000ff" }
                    GradientStop { position: 0.833; color: "#ff00ff" }
                    GradientStop { position: 1.000; color: "#ff0000" }
                }
            }
            handle: Rectangle {
                x: hue.visualPosition * (hue.width - width)
                y: (hue.height - height) / 2
                width: 22; height: 22; radius: 11
                color: Qt.hsva(root.h, 1, 1, 1)
                border.width: 3
                border.color: "#ffffff"
                Rectangle {
                    anchors.fill: parent; anchors.margins: -1; radius: 12
                    color: "transparent"
                    border.width: hue.visualFocus ? 2 : 1
                    border.color: hue.visualFocus ? Theme.accent : Qt.rgba(0, 0, 0, 0.45)
                }
            }
        }

        Row {
            width: parent.width
            spacing: 10

            Rectangle {
                width: 40; height: 40; radius: 10
                color: root.current
                border.width: 1
                border.color: Theme.fieldBorder
            }
            TextField {
                id: hexField
                width: parent.width - 50
                height: 40
                font.pixelSize: 14
                Accessible.name: "Color as hex"
                // Follow the picker unless the person is in the middle of typing.
                Binding on text { when: !hexField.activeFocus; value: Theme.hex(root.current).toUpperCase() }
                onTextEdited: {
                    const m = /^#?([0-9a-fA-F]{6})$/.exec(text.trim())
                    if (m)
                        root.choose("#" + m[1])
                }
            }
        }

        Flow {
            width: parent.width
            spacing: 6
            Repeater {
                model: ["#232629", "#1d99f3", "#7b4fc9", "#1b668f", "#1d6e3f", "#c2570c", "#da4453", "#ffffff"]
                    .concat(app.recentColors.filter(c => !["#232629", "#1d99f3", "#7b4fc9", "#1b668f", "#1d6e3f",
                                                           "#c2570c", "#da4453", "#ffffff"].includes(c)))
                AbstractButton {
                    id: dot
                    required property string modelData
                    width: 27; height: 27
                    onClicked: root.choose(modelData)
                    Accessible.name: modelData
                    background: Rectangle {
                        radius: width / 2
                        color: dot.modelData
                        border.width: dot.visualFocus || dot.hovered ? 2 : 1
                        border.color: dot.visualFocus || dot.hovered ? Theme.accent : Theme.fieldBorder
                    }
                }
            }
        }
    }
}
