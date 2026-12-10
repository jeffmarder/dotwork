// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtCore
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

// One code: its title, the four sections of controls, and the code itself.
Item {
    id: root

    function leave() {
        if (app.dirty && app.hasCode)
            unsaved.open()
        else
            app.showLibrary()
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ---- header -----------------------------------------------------------
        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 64
            Layout.leftMargin: 12
            Layout.rightMargin: 16
            spacing: 12

            ToolButton {
                Layout.preferredHeight: 36
                text: "Library"
                icon.name: "go-previous"
                display: AbstractButton.TextBesideIcon
                onClicked: root.leave()
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.maximumWidth: 520
                spacing: 0
                TextField {
                    Layout.fillWidth: true
                    Layout.maximumWidth: 520
                    placeholderText: "Title"
                    font.pixelSize: 16
                    font.weight: Font.DemiBold
                    background: Rectangle {
                        radius: 6
                        color: parent.activeFocus || parent.hovered ? Theme.surface : "transparent"
                        border.width: parent.activeFocus ? 2 : (parent.hovered ? 1 : 0)
                        border.color: parent.activeFocus ? Theme.accent : Theme.fieldBorder
                    }
                    Accessible.name: "Title"
                    Binding on text { when: !parent.activeFocus; value: app.title }
                    onTextEdited: app.title = text
                }
                TextField {
                    Layout.fillWidth: true
                    Layout.maximumWidth: 520
                    placeholderText: "Description: what is it for?"
                    font.pixelSize: 12
                    color: Theme.subtle
                    background: Rectangle {
                        radius: 6
                        color: parent.activeFocus || parent.hovered ? Theme.surface : "transparent"
                        border.width: parent.activeFocus ? 2 : (parent.hovered ? 1 : 0)
                        border.color: parent.activeFocus ? Theme.accent : Theme.fieldBorder
                    }
                    Accessible.name: "Description"
                    Binding on text { when: !parent.activeFocus; value: app.description }
                    onTextEdited: app.description = text
                }
            }
            Item { Layout.fillWidth: true }
            Button {
                Layout.preferredHeight: 36
                text: app.saved ? "Save" : "Save to Library"
                icon.name: "document-save"
                enabled: app.hasCode && (app.dirty || !app.saved)
                onClicked: app.save()
            }
            Button {
                Layout.preferredHeight: 36
                text: "Export…"
                icon.name: "document-export"
                highlighted: true
                enabled: app.hasCode
                onClicked: exporter.open()
            }
        }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.hairline }

        // ---- sections, panel, stage ----------------------------------------------
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            Column {
                Layout.alignment: Qt.AlignTop
                Layout.preferredWidth: 96
                topPadding: 12
                leftPadding: 10
                spacing: 6

                Repeater {
                    model: [{ id: "content", label: "Content", icon: "draw-text|document-edit" },
                            { id: "shapes", label: "Shapes", icon: "shapes|draw-rectangle" },
                            { id: "colors", label: "Colors", icon: "color-management|fill-color" },
                            { id: "logo", label: "Logo", icon: "insert-image|image-x-generic" }]
                    AbstractButton {
                        id: tab
                        required property var modelData
                        readonly property bool on: modelData.id === app.section
                        width: 76
                        height: 68
                        onClicked: app.section = modelData.id
                        Accessible.name: modelData.label
                        Accessible.role: Accessible.PageTab
                        background: Rectangle {
                            radius: 12
                            color: tab.on ? Theme.selectionFill : (tab.hovered ? Theme.hoverFill : "transparent")
                            border.width: tab.visualFocus ? 2 : 0
                            border.color: Theme.accent
                        }
                        contentItem: Column {
                            spacing: 4
                            topPadding: 10
                            ThemeIcon { name: tab.modelData.icon; size: 22; anchors.horizontalCenter: parent.horizontalCenter }
                            Txt {
                                text: tab.modelData.label
                                font.pixelSize: 12
                                font.weight: tab.on ? Font.DemiBold : Font.Medium
                                color: tab.on ? Theme.accentText : Theme.subtle
                                anchors.horizontalCenter: parent.horizontalCenter
                            }
                        }
                    }
                }
            }

            Rectangle { Layout.fillHeight: true; Layout.preferredWidth: 1; color: Theme.hairline }
            Rectangle {
                Layout.fillHeight: true
                Layout.preferredWidth: 396
                color: Theme.surface

                ScrollView {
                    id: scroll
                    anchors.fill: parent
                    contentWidth: availableWidth
                    clip: true

                    Item {
                        width: scroll.availableWidth
                        implicitHeight: panel.item ? panel.item.implicitHeight + 40 : 0

                        Loader {
                            id: panel
                            x: 22
                            y: 20
                            width: parent.width - 44
                            source: ({ content: "ContentPanel.qml", shapes: "ShapesPanel.qml",
                                       colors: "ColorsPanel.qml", logo: "LogoPanel.qml" })[app.section]
                        }
                    }
                }
            }
            Rectangle { Layout.fillHeight: true; Layout.preferredWidth: 1; color: Theme.hairline }

            Stage {
                Layout.fillWidth: true
                Layout.fillHeight: true
            }
        }
    }

    // ---- leaving with changes ---------------------------------------------------
    Dialog {
        id: unsaved
        title: "Save your changes?"
        modal: true
        anchors.centerIn: parent
        width: 440
        standardButtons: Dialog.Save | Dialog.Discard | Dialog.Cancel
        Txt {
            width: unsaved.availableWidth
            text: app.saved ? "This code has changes that are not in the library yet."
                            : "This code is not in the library yet."
            wrapMode: Text.WordWrap
            elide: Text.ElideNone
        }
        onAccepted: if (app.save()) app.showLibrary()
        onDiscarded: { close(); app.showLibrary() }
    }

    // ---- export -------------------------------------------------------------------
    Dialog {
        id: exporter
        property string format: "png"
        title: "Export"
        modal: true
        anchors.centerIn: parent
        width: 380
        standardButtons: Dialog.Cancel | Dialog.Ok

        Column {
            width: exporter.availableWidth
            spacing: 14
            Segmented {
                width: parent.width
                model: [{ id: "png", label: "PNG image" }, { id: "svg", label: "SVG drawing" }]
                current: exporter.format
                onPicked: id => exporter.format = id
            }
            Row {
                visible: exporter.format === "png"
                spacing: 12
                Txt { text: "Size"; anchors.verticalCenter: parent.verticalCenter }
                ComboBox {
                    id: pixels
                    width: 220
                    model: [{ label: "512 pixels: screens", value: 512 }, { label: "1024 pixels: most uses", value: 1024 },
                            { label: "2048 pixels: print", value: 2048 }, { label: "4096 pixels: large print", value: 4096 }]
                    textRole: "label"
                    valueRole: "value"
                    currentIndex: 1
                }
            }
            Txt {
                width: parent.width
                visible: exporter.format === "svg"
                text: "An SVG stays sharp at any size and can be edited in Inkscape."
                color: Theme.subtle
                wrapMode: Text.WordWrap
                elide: Text.ElideNone
            }
        }
        onAccepted: {
            saver.defaultSuffix = format
            saver.nameFilters = format === "svg" ? ["SVG drawing (*.svg)"] : ["PNG image (*.png)"]
            saver.selectedFile = saver.currentFolder + "/" + app.suggestedName + "." + format
            saver.open()
        }
    }
    FileDialog {
        id: saver
        title: "Export"
        fileMode: FileDialog.SaveFile
        currentFolder: StandardPaths.writableLocation(StandardPaths.PicturesLocation)
        onAccepted: app.exportTo(selectedFile, exporter.format === "svg" ? 1024 : pixels.currentValue)
    }
}
