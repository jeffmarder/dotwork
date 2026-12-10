// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick

// A line that appears at the bottom of the window and leaves by itself.
Rectangle {
    id: root

    function show(text) {
        label.text = text
        opacity = 1
        timer.restart()
    }

    anchors.horizontalCenter: parent.horizontalCenter
    anchors.bottom: parent.bottom
    anchors.bottomMargin: 28
    width: label.implicitWidth + 36
    height: 44
    radius: 22
    color: Theme.toastFill
    opacity: 0
    visible: opacity > 0
    z: 100

    Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
    Timer { id: timer; interval: 3200; onTriggered: root.opacity = 0 }
    Txt { id: label; anchors.centerIn: parent; color: Theme.toastText; elide: Text.ElideNone }
}
