// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls

// One group of shapes: a heading with the chosen shape's name, and a tile each.
Column {
    id: root

    property string title: ""
    property string group: ""      // body, frame or ball: which tiles to draw
    property string key: ""        // the design value this sets
    property var model: []         // [{ id, label }]
    readonly property string current: app.design[key] || ""
    readonly property string ink: Theme.hex(Theme.surfaceText).slice(1)

    spacing: 10

    Row {
        spacing: 8
        Txt { text: root.title; font.weight: Font.DemiBold }
        Txt {
            text: { const m = root.model.find(s => s.id === root.current); return m ? m.label : "" }
            font.pixelSize: 13
            color: Theme.subtle
            anchors.baseline: parent.children[0].baseline
        }
    }

    Grid {
        id: grid
        columns: 5
        spacing: 8
        width: parent.width
        readonly property real cell: Math.floor((width - spacing * (columns - 1)) / columns)

        Repeater {
            model: root.model

            AbstractButton {
                id: tile
                required property var modelData
                readonly property bool on: modelData.id === root.current

                width: grid.cell
                height: 62
                onClicked: app.setDesign(root.key, modelData.id)
                Accessible.name: modelData.label
                Accessible.role: Accessible.RadioButton
                Accessible.checked: on
                ToolTip.text: modelData.label
                ToolTip.visible: hovered
                ToolTip.delay: 500

                background: Rectangle {
                    radius: 10
                    color: tile.on ? Theme.selectionFill : (tile.hovered ? Theme.hoverFill : Theme.surface)
                    border.width: tile.on || tile.visualFocus ? 2 : 1
                    border.color: tile.on || tile.visualFocus ? Theme.accent : Theme.cardBorder
                }
                contentItem: Item {
                    Image {
                        anchors.centerIn: parent
                        width: 44; height: 44
                        sourceSize: Qt.size(44 * Screen.devicePixelRatio, 44 * Screen.devicePixelRatio)
                        source: "image://shape/" + root.group + "/" + tile.modelData.id + "/" + root.ink
                    }
                }
            }
        }
    }
}
