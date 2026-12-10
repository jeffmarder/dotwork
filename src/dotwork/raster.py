# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""Pixels: the SVG rasterized with Qt, logo files read, PNG and SVG written."""

from __future__ import annotations

import os

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, QSize, Qt
from PySide6.QtGui import QImage, QImageReader, QPainter
from PySide6.QtSvg import QSvgRenderer, QtSvg

from dotwork.design import Design, Logo
from dotwork.encoder import Matrix
from dotwork.render import logo_box, to_svg

# Formats an SVG file may carry as they are; anything else is stored as PNG.
_EMBEDDABLE = {"png": "image/png", "jpeg": "image/jpeg", "jpg": "image/jpeg",
               "svg": "image/svg+xml", "svgz": "image/svg+xml",
               "gif": "image/gif", "webp": "image/webp"}


class LogoProblem(ValueError):
    """The chosen file is not an image Qt can read."""


def load_logo(path: str, **options) -> Logo:
    """Read an image file as a Logo; ``options`` are Logo's other fields."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as e:
        raise LogoProblem(f"“{os.path.basename(path)}” could not be read.") from e
    return logo_from_bytes(data, os.path.basename(path), **options)


def logo_from_bytes(data: bytes, name: str = "The image", **options) -> Logo:
    buf = QBuffer()
    buf.setData(QByteArray(data))
    buf.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buf)
    fmt = bytes(reader.format()).decode("ascii", "replace").lower()
    size = reader.size()
    if not reader.canRead() or size.width() <= 0 or size.height() <= 0:
        raise LogoProblem(f"“{name}” is not an image Dotwork can use.")
    mime = _EMBEDDABLE.get(fmt)
    if fmt == "svgz" or mime is None:
        image = reader.read()
        if image.isNull():
            raise LogoProblem(f"“{name}” is not an image Dotwork can use.")
        data, mime = png_bytes(image), "image/png"
    return Logo(data=data, mime=mime, aspect=size.width() / size.height(), **options)


def png_bytes(image: QImage) -> bytes:
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buf, "PNG")
    return bytes(buf.data())


def logo_image(logo: Logo, width: int, height: int) -> QImage:
    """The logo drawn to fit width x height; an SVG logo is drawn at that size, not scaled up."""
    buf = QBuffer()
    buf.setData(QByteArray(logo.data))
    buf.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buf)
    if logo.mime == "image/svg+xml":
        reader.setScaledSize(reader.size().scaled(QSize(width, height),
                                                  Qt.AspectRatioMode.KeepAspectRatio))
    return reader.read()


def to_image(matrix: Matrix, design: Design, pixels: int = 1024) -> QImage:
    """The code as a square image ``pixels`` on a side."""
    image = QImage(pixels, pixels, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    renderer = QSvgRenderer()
    # Our own drawing: lift the limits Qt puts on files from elsewhere, so one
    # very large island of modules cannot be cut short (see geometry.bundle).
    renderer.setOptions(QtSvg.Option.AssumeTrustedSource)
    renderer.load(QByteArray(to_svg(matrix, design, pixels, logo=False).encode()))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    renderer.render(painter, QRectF(0, 0, pixels, pixels))
    if design.logo:
        scale = pixels / (matrix.size + 2 * design.margin)
        x, y, w, h = (v * scale for v in logo_box(matrix, design))
        off = design.margin * scale
        picture = logo_image(design.logo, max(1, round(w)), max(1, round(h)))
        if not picture.isNull():
            fit = QSize(picture.size()).scaled(QSize(round(w), round(h)),
                                               Qt.AspectRatioMode.KeepAspectRatio)
            painter.drawImage(QRectF(off + x + (w - fit.width()) / 2,
                                     off + y + (h - fit.height()) / 2,
                                     fit.width(), fit.height()), picture)
    painter.end()
    return image


def save_png(matrix: Matrix, design: Design, path: str, pixels: int = 1024) -> None:
    if not to_image(matrix, design, pixels).save(path, "PNG"):
        raise OSError(f"could not write {path}")


def save_svg(matrix: Matrix, design: Design, path: str, pixels: int = 1024) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(to_svg(matrix, design, pixels))
