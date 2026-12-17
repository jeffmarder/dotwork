<!--
SPDX-FileCopyrightText: 2026 Jeff Marder
SPDX-License-Identifier: GPL-3.0-or-later
-->

<div align="center">

<img src="data/io.github.jeffmarder.Dotwork.svg" alt="" width="96">

# Dotwork

*QR codes that look like yours.*

[![License: GPL v3+](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platform: KDE Plasma](https://img.shields.io/badge/platform-KDE%20Plasma%206-1d99f3)
![Status: early development](https://img.shields.io/badge/status-early%20development-lightgrey)

<img src="docs/images/editor.png" alt="Dotwork's editor: a blue-to-violet Wi-Fi code beside the color controls, with the color picker open" width="860">

</div>

Dotwork is a QR code designer for the KDE Plasma desktop. Type what the code
should say, choose how it looks, and export it as a PNG or an SVG. The codes
you make are kept in a library inside the app, each with a title and a
description, so you can find one again, change it and export it once more.

There are tons of free QR code generators online. The nice ones have the features
this one has. The difference is this one runs locally, doesn't send anything out
to the internet, doesn't display ads, and it will never nag you to buy anything.

Enjoy!

## Features

- **Seven kinds of content.** A web address, plain text, a Wi-Fi network, a
  contact, an email, a phone number or a text message. Each has its own short
  form; Dotwork writes the text the code needs.
- **Shapes.** Twelve styles for the body of the code, ten for the frames of
  the three corner eyes and nine for the balls inside them, in any combination.
- **Colors.** One color or a linear or radial gradient, separate colors for
  the eye frames and balls, and a background that can be any color or
  transparent. The color picker has a saturation and brightness square, a hue
  slider, a hex field and your recent colors.
- **A logo in the middle.** PNG, JPEG, SVG, GIF or WebP, at the size you
  choose, on a square, rounded or round backdrop. Dotwork raises the code's
  error correction when there is a logo and tells you when the logo covers
  too much.
- **It tells you when a code may be hard to scan:** too little contrast with
  the background, light on dark, or a logo that is too big.
- **PNG and SVG export.** PNG from 512 to 4096 pixels; SVG stays sharp at any
  size and can be edited in a drawing program. The preview and both exports
  come from the same drawing, so what you see is what you get.
- **A library.** Save a code with a title and a description, search, open,
  change and delete. Each code is a plain folder with a JSON file and a
  preview picture.
- **Native to Plasma.** Breeze icons and colors, light and dark themes, your
  accent color and KDE's animation speed setting.

<table>
  <tr>
    <td><img src="docs/images/library.png" alt="The library: a grid of saved codes with titles, descriptions and dates, in the dark theme"></td>
    <td><img src="docs/images/shapes.png" alt="The Shapes section: tiles for each body, eye frame and eye ball shape"></td>
  </tr>
  <tr>
    <td align="center"><em>The library</em></td>
    <td align="center"><em>Shapes for the body and the eyes</em></td>
  </tr>
</table>

<sub>Screenshots use Dotwork's built-in sample codes.</sub>

## Status

Dotwork is new and in early development. There are no packages yet; it runs
from a checkout. Things still to come include a scan check inside the app and
picking a color from the screen.

**Check a code with your phone before you print it.** Every shape in Dotwork
is read back by an automated test, but that test reads a clean picture, which
is the easiest case. A camera, a small print or a glossy surface is harder,
and strong styling, pale colors and big logos all make a code harder to read.

## Requirements

- KDE Plasma 6 (other desktops work, with less integration)
- Python 3.11 or later and your distribution's **PySide6**
- **libqrencode**
  (Arch: `pacman -S pyside6 qrencode`;
  Gentoo: `dev-python/pyside` and `media-gfx/qrencode`)

Use your distribution's PySide6, not the PyPI wheel: the wheel bundles its own
Qt and cannot use the KDE platform theme, so Breeze colors, fonts and dark
mode would not apply.

## Installing

**NixOS:** the repository is a flake with a package. Try it without installing
anything:

```sh
nix run github:jeffmarder/dotwork -- --sample
```

To install it, add the flake as an input and the package to your packages:

```nix
{
  inputs.dotwork = {
    url = "github:jeffmarder/dotwork";
    inputs.nixpkgs.follows = "nixpkgs";
  };

  # in a NixOS configuration:
  environment.systemPackages = [ inputs.dotwork.packages.${pkgs.stdenv.hostPlatform.system}.dotwork ];
}
```

`nix flake check` builds the package and runs the tests.

## Running from source

From a checkout:

```sh
PYTHONPATH=src python3 -m dotwork            # your library
PYTHONPATH=src python3 -m dotwork --sample   # a throwaway library of sample codes
```

Your library is kept in `~/.local/share/dotwork/library`.

## Developing

Development uses [uv](https://docs.astral.sh/uv/), on the system's Python so
that it can see the distribution's PySide6:

```sh
uv venv --system-site-packages && uv sync
uv run dotwork --sample
QT_QPA_PLATFORM=offscreen uv run python -m unittest discover -s tests
```

The scan tests read each rendered code back with
[ZXing-C++](https://github.com/zxing-cpp/zxing-cpp). They build a small reader
with `g++` on first use, and are reported as skipped where zxing-cpp or a
compiler is missing.

## Related work
- [libqrencode](https://fukuchi.org/works/qrencode/) by Kentaro Fukuchi does
  the encoding.

## License

Dotwork is free software under the GNU General Public License, version 3 or
later. See [LICENSE](LICENSE).

"QR Code" is a registered trademark of DENSO WAVE INCORPORATED.
