// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls

// A color of the design, shown as a swatch with its value; opens the picker.
AbstractButton {
    id: root

    property string key: ""        // the design value this edits
    property string label: ""
    readonly property string value: app.design[key] || "#ffffff"

    implicitHeight: 52
    implicitWidth: 160
    onClicked: ApplicationWindow.window.picker.openFor(root, key, label)
    Accessible.name: label + ", " + value

    background: Rectangle {
        radius: 10
        color: root.hovered ? Theme.hoverFill : Theme.surface
        border.width: root.visualFocus || ApplicationWindow.window.picker.showing(root.key) ? 2 : 1
        border.color: border.width === 2 ? Theme.accent : Theme.cardBorder
    }
    contentItem: Item {
        Rectangle {
            id: swatch
            anchors.left: parent.left
            anchors.leftMargin: 12
            anchors.verticalCenter: parent.verticalCenter
            width: 26; height: 26; radius: 13
            color: root.value
            border.width: 1
            border.color: Theme.fieldBorder
        }
        Column {
            anchors.left: swatch.right
            anchors.leftMargin: 10
            anchors.right: parent.right
            anchors.rightMargin: 8
            anchors.verticalCenter: parent.verticalCenter
            Txt { text: root.label; font.pixelSize: 13; font.weight: Font.DemiBold; width: parent.width }
            Txt { text: root.value.toUpperCase(); font.pixelSize: 12; color: Theme.subtle; width: parent.width }
        }
    }
}
