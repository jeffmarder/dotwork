// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// The saved codes, as cards.
Item {
    id: root

    readonly property string query: search.text.trim().toLowerCase()
    readonly property var shown: app.library.filter(
        e => !query || (e.title + " " + e.description + " " + e.kind).toLowerCase().includes(query))

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 64
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            spacing: 14

            Txt { text: "Library"; font.pixelSize: 20; font.weight: Font.DemiBold }
            Txt {
                visible: app.library.length > 0
                text: app.library.length === 1 ? "1 code" : app.library.length + " codes"
                font.pixelSize: 13
                color: Theme.subtle
            }
            Item { Layout.fillWidth: true }
            TextField {
                id: search
                visible: app.library.length > 0
                Layout.preferredWidth: 300
                Layout.preferredHeight: 36
                placeholderText: "Search titles and descriptions"
                Accessible.name: placeholderText
            }
            Button {
                Layout.preferredHeight: 36
                text: "New code"
                icon.name: "list-add"
                highlighted: true
                onClicked: app.newCode()
            }
        }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.hairline }

        GridView {
            id: grid
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: 18
            Layout.rightMargin: 18
            topMargin: 18
            bottomMargin: 18
            clip: true
            visible: root.shown.length > 0
            readonly property int columns: Math.max(2, Math.floor(width / 290))
            cellWidth: Math.floor(width / columns)
            cellHeight: 320
            model: root.shown
            ScrollBar.vertical: ScrollBar {}

            delegate: Item {
                id: cell
                required property var modelData
                width: grid.cellWidth
                height: grid.cellHeight

                AbstractButton {
                    id: card
                    anchors.fill: parent
                    anchors.margins: 10
                    onClicked: app.openCode(cell.modelData.id)
                    Accessible.name: cell.modelData.title

                    background: Rectangle {
                        radius: 14
                        color: Theme.surface
                        border.width: card.hovered || card.visualFocus ? 2 : 1
                        border.color: card.hovered || card.visualFocus ? Theme.accent : Theme.cardBorder
                    }
                    contentItem: Item {
                        Rectangle {
                            id: well
                            x: 1; y: 1
                            width: parent.width - 2
                            height: 184
                            topLeftRadius: 13
                            topRightRadius: 13
                            color: Theme.mix(Theme.window, Theme.surface, 0.2)
                            Image {
                                anchors.centerIn: parent
                                width: 148; height: 148
                                sourceSize: Qt.size(296, 296)
                                source: cell.modelData.preview
                                asynchronous: true
                            }
                        }
                        Column {
                            anchors.top: well.bottom
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.margins: 16
                            anchors.topMargin: 14
                            spacing: 4
                            Txt { width: parent.width; text: cell.modelData.title; font.pixelSize: 15; font.weight: Font.DemiBold }
                            Txt {
                                width: parent.width
                                height: 44
                                text: cell.modelData.description
                                font.pixelSize: 13
                                color: Theme.subtle
                                wrapMode: Text.WordWrap
                                maximumLineCount: 2
                                lineHeight: 1.15
                            }
                            Item {
                                width: parent.width
                                height: 22
                                Txt { anchors.left: parent.left; anchors.bottom: parent.bottom; text: cell.modelData.kind; font.pixelSize: 12; color: Theme.subtle }
                                Txt { anchors.right: parent.right; anchors.bottom: parent.bottom; text: cell.modelData.date; font.pixelSize: 12; color: Theme.subtle }
                            }
                        }
                    }
                }
                ToolButton {
                    anchors.top: card.top
                    anchors.right: card.right
                    anchors.margins: 8
                    visible: card.hovered || hovered || activeFocus
                    icon.name: "edit-delete"
                    Accessible.name: "Delete " + cell.modelData.title
                    ToolTip.text: "Delete"
                    ToolTip.visible: hovered
                    onClicked: { remover.entry = cell.modelData; remover.open() }
                }
            }
        }

        // ---- nothing to show -----------------------------------------------------
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: root.shown.length === 0

            Column {
                anchors.centerIn: parent
                spacing: 14
                ThemeIcon { name: "view-barcode-qr|view-barcode"; size: 72; opacity: 0.6; anchors.horizontalCenter: parent.horizontalCenter }
                Txt {
                    text: app.library.length ? "Nothing matches “" + search.text.trim() + "”" : "Your codes will be kept here"
                    font.pixelSize: 18
                    font.weight: Font.DemiBold
                    anchors.horizontalCenter: parent.horizontalCenter
                }
                Txt {
                    visible: app.library.length === 0
                    text: "Make one, save it, and find it again whenever you need it."
                    color: Theme.subtle
                    anchors.horizontalCenter: parent.horizontalCenter
                }
                Button {
                    visible: app.library.length === 0
                    text: "New code"
                    icon.name: "list-add"
                    highlighted: true
                    anchors.horizontalCenter: parent.horizontalCenter
                    onClicked: app.newCode()
                }
            }
        }
    }

    Dialog {
        id: remover
        property var entry: ({ id: "", title: "" })
        title: "Delete “" + entry.title + "”?"
        modal: true
        anchors.centerIn: parent
        width: 440
        standardButtons: Dialog.Cancel | Dialog.Ok
        Txt {
            width: remover.availableWidth
            text: "It is removed from the library. Files you exported stay where they are."
            wrapMode: Text.WordWrap
            elide: Text.ElideNone
        }
        onAccepted: app.deleteCode(entry.id)
    }
}
