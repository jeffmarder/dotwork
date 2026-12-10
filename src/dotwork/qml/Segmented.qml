// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls

// A row of choices where one is chosen: [{ id, label }].
Rectangle {
    id: root

    property var model: []
    property string current: ""
    signal picked(string id)

    implicitHeight: 42
    radius: 11
    color: Theme.groove

    Row {
        anchors.fill: parent
        anchors.margins: 3
        spacing: 2

        Repeater {
            model: root.model

            AbstractButton {
                id: choice
                required property var modelData
                readonly property bool on: modelData.id === root.current

                width: (parent.width - parent.spacing * (root.model.length - 1)) / root.model.length
                height: parent.height
                onClicked: root.picked(modelData.id)
                Accessible.name: modelData.label
                Accessible.role: Accessible.RadioButton
                Accessible.checked: on

                background: Rectangle {
                    radius: 8
                    color: choice.on ? Theme.surface : (choice.hovered ? Theme.hoverFill : "transparent")
                    border.width: choice.visualFocus ? 2 : (choice.on ? 1 : 0)
                    border.color: choice.visualFocus ? Theme.accent : Theme.cardBorder
                }
                contentItem: Txt {
                    text: choice.modelData.label
                    font.pixelSize: 13
                    font.weight: choice.on ? Font.DemiBold : Font.Normal
                    color: choice.on ? Theme.text : Theme.subtle
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }
    }
}
