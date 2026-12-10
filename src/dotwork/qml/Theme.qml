// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later
//
// Adapted from Rewind (commit 21b6768, src/rewind/qml/Theme.qml).

pragma Singleton
import QtQuick

// Every color derives from the system palette so light and dark schemes,
// and the user's accent color, carry through without separate themes.
QtObject {
    id: theme

    readonly property SystemPalette pal: SystemPalette { colorGroup: SystemPalette.Active }

    function luma(c) { return 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b }
    function mix(a, b, t) {
        return Qt.rgba(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t,
                       a.b + (b.b - a.b) * t, a.a + (b.a - a.a) * t)
    }
    // WCAG contrast ratio of two colors, 1 (none) to 21.
    function contrast(a, b) {
        function lin(v) { return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4) }
        function lum(c) { return 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b) }
        const x = lum(a), y = lum(b)
        return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)
    }
    function hex(c) {
        function two(v) { return ("0" + Math.round(v * 255).toString(16)).slice(-2) }
        return "#" + two(c.r) + two(c.g) + two(c.b)
    }

    readonly property bool dark: luma(pal.window) < 0.5

    // Fixed colors used in mixes. They must be real color values: a string
    // such as black has no .r/.g/.b, and mix() would produce garbage.
    readonly property color black: "#000000"
    readonly property color white: "#ffffff"
    readonly property color breezeOrange: "#f67400"
    readonly property color breezeGreen: "#27ae60"

    // KDE animation speed (0 = animations off); 1 when unknown.
    readonly property real motion: (typeof app !== "undefined" && app) ? app.motionFactor : 1
    function ms(duration) { return Math.round(duration * motion) }

    readonly property real radius: 12

    readonly property color window: pal.window
    readonly property color text: pal.windowText
    readonly property color subtle: mix(pal.windowText, pal.window, 0.38)
    readonly property color hairline: mix(pal.windowText, pal.window, dark ? 0.84 : 0.87)
    readonly property color accent: pal.highlight
    // The accent, darkened or lightened until it reads as text on a surface.
    readonly property color accentText: dark ? mix(pal.highlight, white, 0.35)
                                             : mix(pal.highlight, black, 0.38)

    // In dark schemes the base color is darker than the window; lift the
    // card instead so it reads as in front of the stage, not sunk into it.
    readonly property color surface: dark ? Qt.lighter(pal.window, 1.12) : pal.base
    readonly property color surfaceText: pal.text
    readonly property color cardBorder: mix(pal.text, surface, dark ? 0.82 : 0.86)
    readonly property color fieldBorder: mix(pal.text, surface, dark ? 0.70 : 0.72)
    readonly property color groove: mix(pal.windowText, pal.window, dark ? 0.86 : 0.90)

    readonly property color stageTop: dark ? mix(mix(pal.window, black, 0.30), pal.highlight, 0.10)
                                           : mix(pal.window, pal.highlight, 0.12)
    readonly property color stageBottom: dark ? mix(pal.window, black, 0.45)
                                              : mix(pal.window, white, 0.45)

    readonly property color hoverFill: mix(surface, pal.highlight, dark ? 0.12 : 0.07)
    readonly property color selectionFill: mix(surface, pal.highlight, dark ? 0.30 : 0.17)

    // Notes: Breeze positive green and neutral orange, tinted to the surface.
    readonly property color okFill: mix(surface, breezeGreen, dark ? 0.24 : 0.14)
    readonly property color okText: dark ? "#8fe0ad" : "#17552f"
    readonly property color warnFill: mix(surface, breezeOrange, dark ? 0.24 : 0.14)
    readonly property color warnText: dark ? "#ffb877" : "#7a3a05"

    // Inverted toast.
    readonly property color toastFill: dark ? "#eceff1" : "#2a2e33"
    readonly property color toastText: dark ? "#1b1e20" : "#fcfcfc"
}
