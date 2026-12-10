// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: win

    property alias picker: picker

    // Development aid (see app.py): open the color picker on a design value.
    function openPickerFor(key) { picker.openFor(pickerSpot, key, "From") }

    width: 1280
    height: 860
    minimumWidth: 980
    minimumHeight: 640
    visible: true
    color: Theme.window
    title: app.view === "editor" ? (app.title || "New code") + " — " + app.appName : app.appName

    StackLayout {
        anchors.fill: parent
        currentIndex: app.view === "editor" ? 1 : 0
        LibraryPage {}
        EditorPage {}
    }

    Item { id: pickerSpot; x: 119; y: 208; width: 172; height: 52 }  // where the first chip sits
    ColorPicker { id: picker }
    Toast { id: toast }

    Connections {
        target: app
        function onNotice(text) { toast.show(text) }
        function onViewChanged() { picker.close() }
        function onSectionChanged() { picker.close() }
    }
}
