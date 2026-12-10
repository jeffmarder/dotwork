// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls

// One field of a content form, drawn by its type. It starts from the value
// the code has and reports every edit; the form is rebuilt when another code
// or another kind of content is shown, never while someone is typing.
Column {
    id: root

    required property var modelData
    readonly property string name: modelData.name
    readonly property string type: modelData.type

    spacing: 6

    Txt {
        visible: root.type !== "bool"
        text: root.modelData.label
        font.pixelSize: 12
        font.weight: Font.DemiBold
        color: Theme.subtle
    }

    Loader {
        width: parent.width
        sourceComponent: root.type === "multiline" ? area
                       : root.type === "choice" ? choice
                       : root.type === "bool" ? toggle : line
    }

    Component {
        id: line
        TextField {
            placeholderText: root.modelData.placeholder
            echoMode: root.type === "password" && !reveal.checked ? TextInput.Password : TextInput.Normal
            rightPadding: root.type === "password" ? reveal.width + 8 : leftPadding
            Accessible.name: root.modelData.label
            Component.onCompleted: text = app.fields[root.name] || ""
            onTextEdited: app.setField(root.name, text)

            ToolButton {
                id: reveal
                visible: root.type === "password"
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                checkable: true
                icon.name: checked ? "password-show-off" : "password-show-on"
                Accessible.name: checked ? "Hide the password" : "Show the password"
            }
        }
    }
    Component {
        id: area
        Rectangle {
            implicitHeight: 96
            radius: 6
            color: Theme.surface
            border.width: edit.activeFocus ? 2 : 1
            border.color: edit.activeFocus ? Theme.accent : Theme.fieldBorder
            ScrollView {
                anchors.fill: parent
                anchors.margins: 2
                TextArea {
                    id: edit
                    placeholderText: root.modelData.placeholder
                    wrapMode: TextEdit.Wrap
                    textFormat: TextEdit.PlainText
                    background: null
                    Accessible.name: root.modelData.label
                    Component.onCompleted: text = app.fields[root.name] || ""
                    onTextChanged: if (activeFocus) app.setField(root.name, text)
                }
            }
        }
    }
    Component {
        id: choice
        ComboBox {
            model: root.modelData.options
            textRole: "label"
            valueRole: "value"
            Accessible.name: root.modelData.label
            Component.onCompleted: currentIndex = Math.max(0, indexOfValue(app.fields[root.name] || ""))
            onActivated: app.setField(root.name, currentValue)
        }
    }
    Component {
        id: toggle
        CheckBox {
            text: root.modelData.label
            Component.onCompleted: checked = !!app.fields[root.name]
            onToggled: app.setField(root.name, checked)
        }
    }
}
