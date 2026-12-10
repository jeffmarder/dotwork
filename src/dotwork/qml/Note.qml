// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick

// One line of advice with an icon: good news, or a warning.
Rectangle {
    id: root

    property bool warning: false
    property string text: ""

    implicitHeight: Math.max(40, label.implicitHeight + 20)
    radius: 10
    color: warning ? Theme.warnFill : Theme.okFill

    ThemeIcon {
        id: icon
        anchors.left: parent.left
        anchors.leftMargin: 12
        anchors.verticalCenter: parent.verticalCenter
        size: 18
        name: root.warning ? "dialog-warning|data-warning" : "dialog-ok|checkmark"
    }
    Txt {
        id: label
        anchors.left: icon.right
        anchors.leftMargin: 8
        anchors.right: parent.right
        anchors.rightMargin: 12
        anchors.verticalCenter: parent.verticalCenter
        text: root.text
        font.pixelSize: 13
        color: root.warning ? Theme.warnText : Theme.okText
        wrapMode: Text.WordWrap
        elide: Text.ElideNone
    }
}
