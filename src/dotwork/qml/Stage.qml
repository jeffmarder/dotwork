// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Effects

// The code, large, as it will be exported.
Rectangle {
    id: root

    gradient: Gradient {
        GradientStop { position: 0; color: Theme.stageTop }
        GradientStop { position: 1; color: Theme.stageBottom }
    }

    readonly property real side: Math.max(200, Math.min(width - 120, height - 170, 520))

    Column {
        anchors.centerIn: parent
        spacing: 22

        Item {
            width: root.side
            height: root.side
            anchors.horizontalCenter: parent.horizontalCenter

            RectangularShadow {
                anchors.fill: card
                offset.y: 14
                radius: card.radius
                blur: 48
                spread: 0
                color: Qt.rgba(0.14, 0.15, 0.16, Theme.dark ? 0.55 : 0.22)
            }
            Rectangle {
                id: card
                anchors.fill: parent
                radius: 24
                // A transparent code is shown on white, as most paper is.
                color: app.design.background || "#ffffff"
                border.width: 1
                border.color: Qt.rgba(0, 0, 0, Theme.dark ? 0.4 : 0.08)

                Image {
                    visible: app.hasCode
                    anchors.fill: parent
                    anchors.margins: 18
                    sourceSize: Qt.size(Math.round(width * Screen.devicePixelRatio), Math.round(height * Screen.devicePixelRatio))
                    source: app.previewSource
                    cache: false
                }
                Column {
                    visible: !app.hasCode
                    anchors.centerIn: parent
                    width: parent.width - 80
                    spacing: 10
                    ThemeIcon { name: "view-barcode-qr|view-barcode"; size: 56; opacity: 0.5; anchors.horizontalCenter: parent.horizontalCenter }
                    Txt {
                        width: parent.width
                        text: app.problem || "Fill in the content and your code appears here"
                        color: "#565c62"
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                    }
                }
            }
        }

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 10
            Repeater {
                model: app.hasCode ? [app.kindLabel, app.sizeText] : []
                Rectangle {
                    required property string modelData
                    height: 30
                    width: chipText.implicitWidth + 24
                    radius: 15
                    color: Theme.mix(Theme.surface, Theme.window, 0.25)
                    border.width: 1
                    border.color: Theme.cardBorder
                    Txt { id: chipText; anchors.centerIn: parent; text: parent.modelData; font.pixelSize: 13 }
                }
            }
        }
    }
}
