// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls

// What the code says: the kind of content, then that kind's form.
Column {
    spacing: 16

    Txt { text: "Content"; font.pixelSize: 20; font.weight: Font.DemiBold }

    Flow {
        width: parent.width
        spacing: 8
        Repeater {
            model: app.kinds
            AbstractButton {
                id: chip
                required property var modelData
                readonly property bool on: modelData.id === app.kind
                height: 36
                width: label.implicitWidth + 28
                onClicked: app.kind = modelData.id
                Accessible.name: modelData.label
                Accessible.role: Accessible.RadioButton
                Accessible.checked: on
                background: Rectangle {
                    radius: 18
                    color: chip.on ? Theme.selectionFill : (chip.hovered ? Theme.hoverFill : Theme.surface)
                    border.width: chip.on || chip.visualFocus ? 2 : 1
                    border.color: chip.on || chip.visualFocus ? Theme.accent : Theme.cardBorder
                }
                contentItem: Txt {
                    id: label
                    text: chip.modelData.label
                    font.pixelSize: 13
                    font.weight: chip.on ? Font.DemiBold : Font.Normal
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }
    }

    Repeater {
        model: app.fieldSpecs
        Field { width: parent.width }
    }
}
