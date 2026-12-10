# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later
#
# ThemeIconProvider, _motion_factor, _choose_style and _app_icon are copied from Rewind
# (commit 21b6768, src/rewind/app.py), with the environment variable renamed.

"""Qt application setup for the window."""

from __future__ import annotations

import configparser
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

from PySide6.QtCore import (QByteArray, QLibraryInfo, QRectF, QSize, QStandardPaths, Qt, QTimer,
                            QUrl)
from PySide6.QtGui import QGuiApplication, QIcon, QImage, QPainter, QPixmap
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

from dotwork import APP_NAME, tiles
from dotwork.controller import SECTIONS, Controller
from dotwork.library import Library

QML_DIR = Path(__file__).resolve().parent / "qml"
APP_ID = "io.github.jeffmarder.Dotwork"


class ThemeIconProvider(QQuickImageProvider):
    """Serves ``image://theme/<name>[|fallback...]`` from the desktop icon theme."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Pixmap)

    def requestPixmap(self, id: str, size: QSize, requested: QSize) -> QPixmap:  # noqa: A002, N802
        names = unquote(id.split("?", 1)[0]).split("|")
        icon = next((QIcon.fromTheme(n) for n in names if QIcon.hasThemeIcon(n)),
                    QIcon.fromTheme("unknown"))
        w = requested.width() if requested.width() > 0 else 64
        h = requested.height() if requested.height() > 0 else w
        pixmap = icon.pixmap(QSize(w, h))
        if pixmap.isNull():  # no icon theme at all: an empty picture, not an error
            pixmap = QPixmap(w, h)
            pixmap.fill(Qt.GlobalColor.transparent)
        return pixmap


class CodeProvider(QQuickImageProvider):
    """``image://code/preview/<n>`` and ``image://code/logo/<n>``: the code being
    edited and its logo. The number only tells the cache that something changed."""

    def __init__(self, controller: Controller) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._controller = controller

    def requestImage(self, id: str, size: QSize, requested: QSize) -> QImage:  # noqa: A002, N802
        pixels = max(requested.width(), requested.height())
        pixels = min(pixels, 2400) if pixels > 0 else 800
        if id.startswith("logo/"):
            image = self._controller.logo_image(pixels)
        else:
            image = self._controller.preview_image(pixels)
        if image.isNull():
            image = QImage(1, 1, QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(Qt.GlobalColor.transparent)
        return image


class ShapeProvider(QQuickImageProvider):
    """``image://shape/<group>/<shape>/<rrggbb>``: a tile for the shape pickers."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, id: str, size: QSize, requested: QSize) -> QImage:  # noqa: A002, N802
        pixels = max(requested.width(), requested.height(), 0) or 96
        image = QImage(pixels, pixels, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        try:
            group, shape, ink = id.split("/")[:3]
            svg = tiles.tile_svg(group, shape, "#" + ink)
        except (ValueError, KeyError):
            return image
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(0, 0, pixels, pixels))
        painter.end()
        return image


def _motion_factor() -> float:
    """KDE's animation speed setting; 0 means animations are off."""
    if os.environ.get("DOTWORK_REDUCED_MOTION") == "1":
        return 0.0
    cfg = configparser.ConfigParser(interpolation=None, strict=False)
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    try:
        cfg.read(os.path.join(base, "kdeglobals"), encoding="utf-8")
        return max(0.0, float(cfg.get("KDE", "AnimationDurationFactor", fallback="1")))
    except (configparser.Error, ValueError, UnicodeDecodeError):
        return 1.0


def _choose_style() -> None:
    # Set through the environment rather than QQuickStyle.setStyle: some
    # PySide6 builds (Gentoo's before 6.12) leave out QtQuickControls2. Qt
    # reads the variable when the QML engine first loads QtQuick.Controls.
    if os.environ.get("QT_QUICK_CONTROLS_STYLE"):
        return
    qml_root = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath))
    kde = (qml_root / "org/kde/desktop").is_dir()
    os.environ["QT_QUICK_CONTROLS_STYLE"] = "org.kde.desktop" if kde else "Fusion"


def _app_icon() -> QIcon:
    """The installed app icon, else the checkout's copy, else a generic one."""
    checkout = Path(__file__).resolve().parents[2] / "data" / f"{APP_ID}.svg"
    fallback = QIcon(str(checkout)) if checkout.is_file() else QIcon.fromTheme("view-barcode-qr")
    return QIcon.fromTheme(APP_ID, fallback)


def library_root() -> str:
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
    return os.path.join(base or os.path.expanduser("~/.local/share"), "dotwork", "library")


def build(controller: Controller) -> QQmlApplicationEngine:
    """An engine with the window loaded; ``rootObjects()`` is empty when loading failed."""
    engine = QQmlApplicationEngine()
    engine.addImageProvider("theme", ThemeIconProvider())
    engine.addImageProvider("code", CodeProvider(controller))
    engine.addImageProvider("shape", ShapeProvider())
    engine.rootContext().setContextProperty("app", controller)
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    return engine


def run(*, sample_mode: bool = False) -> int:
    QGuiApplication.setApplicationName(APP_NAME)
    QGuiApplication.setApplicationDisplayName(APP_NAME)
    QGuiApplication.setDesktopFileName(APP_ID)
    _choose_style()
    # QApplication rather than QGuiApplication: the KDE desktop style paints
    # controls through QStyle, which needs the widgets application object.
    qapp = QApplication(sys.argv[:1])
    if not QIcon.themeName():
        QIcon.setThemeName("breeze")
    qapp.setWindowIcon(_app_icon())

    scratch = None
    if sample_mode or os.environ.get("DOTWORK_SAMPLE") == "1":
        from dotwork import sample
        scratch = tempfile.TemporaryDirectory(prefix="dotwork-sample-")
        library = Library(scratch.name)
        sample.fill(library)
    else:
        library = Library(os.environ.get("DOTWORK_LIBRARY") or library_root())

    controller = Controller(library, motion_factor=_motion_factor())
    engine = build(controller)
    engine.warnings.connect(
        lambda warnings: [print(f"dotwork: {w.toString()}", file=sys.stderr) for w in warnings])
    if not engine.rootObjects():
        print("dotwork: failed to load the interface", file=sys.stderr)
        return 1
    window = engine.rootObjects()[0]

    # Development aids, for screenshots: DOTWORK_OPEN=<n> opens the n-th code of
    # the library (or "new"); DOTWORK_SECTION=<name> shows that section;
    # DOTWORK_PICKER=<key> opens the color picker on that design value;
    # DOTWORK_SCREENSHOT=out.png grabs the window and exits.
    if (which := os.environ.get("DOTWORK_OPEN")) is not None:
        entries = controller.library
        if which == "new" or not entries:
            controller.newCode()
        else:
            controller.openCode(entries[int(which) % len(entries)]["id"])
        if (section := os.environ.get("DOTWORK_SECTION")) in SECTIONS:
            controller.section = section
        if key := os.environ.get("DOTWORK_PICKER"):
            from PySide6.QtCore import Q_ARG, QMetaObject
            QTimer.singleShot(500, lambda: QMetaObject.invokeMethod(
                window, "openPickerFor", Q_ARG("QVariant", key)))
    if shot := os.environ.get("DOTWORK_SCREENSHOT"):
        def grab() -> None:
            window.grabWindow().save(shot)
            qapp.quit()
        QTimer.singleShot(int(os.environ.get("DOTWORK_SCREENSHOT_DELAY", "1500")), grab)

    code = qapp.exec()
    # Tear the interface down while the controller still exists, so bindings
    # never evaluate against a destroyed `app` during shutdown.
    del window
    del engine
    if scratch:
        scratch.cleanup()
    return code
