// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtCore
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs

// An image in the middle of the code.
Column {
    id: root

    readonly property var d: app.design

    spacing: 16

    Txt { text: "Logo"; font.pixelSize: 20; font.weight: Font.DemiBold }

    FileDialog {
        id: chooser
        title: "Choose a logo"
        currentFolder: StandardPaths.writableLocation(StandardPaths.PicturesLocation)
        nameFilters: ["Images (*.png *.svg *.svgz *.jpg *.jpeg *.webp *.gif *.bmp)", "All files (*)"]
        onAccepted: app.setLogo(selectedFile)
    }

    Rectangle {
        width: parent.width
        height: 150
        radius: Theme.radius
        color: Theme.surface
        border.width: 1
        border.color: Theme.cardBorder

        Image {
            visible: root.d.hasLogo
            anchors.centerIn: parent
            width: 110; height: 110
            fillMode: Image.PreserveAspectFit
            sourceSize: Qt.size(220, 220)
            source: app.logoSource
            cache: false
        }
        Column {
            visible: !root.d.hasLogo
            anchors.centerIn: parent
            spacing: 8
            ThemeIcon { name: "insert-image|image-x-generic"; size: 40; anchors.horizontalCenter: parent.horizontalCenter }
            Txt { text: "No logo"; color: Theme.subtle; anchors.horizontalCenter: parent.horizontalCenter }
        }
    }

    Row {
        spacing: 8
        Button { text: root.d.hasLogo ? "Choose another…" : "Choose an image…"; icon.name: "document-open"; onClicked: chooser.open() }
        Button { visible: root.d.hasLogo; text: "Remove"; icon.name: "edit-delete"; onClicked: app.removeLogo() }
    }

    Column {
        visible: root.d.hasLogo
        width: parent.width
        spacing: 14

        Row {
            width: parent.width
            spacing: 12
            Txt { id: sizeLabel; text: "Size"; font.pixelSize: 12; font.weight: Font.DemiBold; color: Theme.subtle; anchors.verticalCenter: parent.verticalCenter }
            Slider {
                width: parent.width - sizeLabel.width - sizeValue.width - 24
                from: 0.1; to: 0.4
                value: root.d.logoSize
                onMoved: app.setDesign("logoSize", value)
                Accessible.name: "Logo size"
                anchors.verticalCenter: parent.verticalCenter
            }
            Txt { id: sizeValue; width: 40; text: Math.round(root.d.logoSize * 100) + "%"; font.pixelSize: 13; horizontalAlignment: Text.AlignRight; anchors.verticalCenter: parent.verticalCenter }
        }
        CheckBox {
            text: "Clear the space behind it"
            checked: root.d.logoClear
            onToggled: app.setDesign("logoClear", checked)
        }
        Segmented {
            visible: root.d.logoClear
            width: parent.width
            model: [{ id: "square", label: "Square" }, { id: "rounded", label: "Rounded" }, { id: "circle", label: "Circle" }]
            current: root.d.logoBackdrop
            onPicked: id => app.setDesign("logoBackdrop", id)
        }
        Note {
            width: parent.width
            warning: app.logoTooBig
            text: app.logoTooBig ? "The logo hides a lot of the code: it may not scan. Try a smaller size."
                                 : "The code now carries extra error correction to make up for the logo"
        }
    }
}
