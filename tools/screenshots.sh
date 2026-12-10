#!/bin/sh
# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Adapted from Rewind (commit 21b6768, tools/readme-screenshots.sh).
#
# Take screenshots of every view into local/shots/, in light and dark.
#
# Uses the built-in sample codes and renders inside a headless KWin at 2x, so
# nothing appears on screen. Light and dark use stock Breeze color schemes
# regardless of your own settings. Needs kwin_wayland and dbus-run-session.
#
# Each nested KWin gets its own session bus (dbus-run-session). On the host's
# bus it would register its window-management shortcuts with the host's
# global shortcut service and disable them when it exits, leaving Alt+Tab,
# Alt+F4 and friends dead in your real session until KWin restarts.
set -eu

here=$(cd "$(dirname "$0")/.." && pwd)
out=$here/local/shots
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$out"

scheme_dir() {  # $1 = Light|Dark
    d=$work/xdg-$1
    mkdir -p "$d"
    { cat "/usr/share/color-schemes/Breeze$1.colors"
      printf '\n[General]\nColorScheme=Breeze%s\n[Icons]\nTheme=%s\n' "$1" \
          "$( [ "$1" = Dark ] && echo breeze-dark || echo breeze )"; } > "$d/kdeglobals"
    echo "$d"
}

cat > "$work/session.sh" <<SESSION
#!/bin/sh
cd "$here" && exec env QT_QPA_PLATFORM=wayland uv run python -m dotwork --sample
SESSION
chmod +x "$work/session.sh"

# shot NAME Light|Dark [VAR=value ...]
shot() {
    name=$1; scheme=$2; shift 2
    env "$@" XDG_CONFIG_HOME="$(scheme_dir "$scheme")" QT_SCALE_FACTOR=2 \
        DOTWORK_SCREENSHOT="$out/$name.png" DOTWORK_SCREENSHOT_DELAY=2500 \
        dbus-run-session -- kwin_wayland --virtual --width 2800 --height 1900 \
        --socket "dotwork-shot-$$" --no-lockscreen --no-global-shortcuts \
        --exit-with-session "$work/session.sh" > "$work/$name.log" 2>&1 \
        || { cat "$work/$name.log"; exit 1; }
    grep -i 'dotwork:\|qml' "$work/$name.log" || true
    echo "wrote local/shots/$name.png"
}

for scheme in Light Dark; do
    s=$(echo "$scheme" | tr 'LD' 'ld')
    shot "library-$s" "$scheme"
    shot "content-$s" "$scheme" DOTWORK_OPEN=0 DOTWORK_SECTION=content
    shot "shapes-$s" "$scheme" DOTWORK_OPEN=0 DOTWORK_SECTION=shapes
    shot "colors-$s" "$scheme" DOTWORK_OPEN=0 DOTWORK_SECTION=colors DOTWORK_PICKER=color
    shot "logo-$s" "$scheme" DOTWORK_OPEN=new DOTWORK_SECTION=logo
done
