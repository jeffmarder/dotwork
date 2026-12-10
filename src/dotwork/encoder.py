# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""Text to a QR symbol's grid of modules, through the system's libqrencode."""

from __future__ import annotations

import ctypes
import ctypes.util
import errno
from dataclasses import dataclass

EC_LEVELS = ("L", "M", "Q", "H")

# How much of the symbol each level can lose and still be read (ISO/IEC 18004).
EC_RECOVERY = {"L": 0.07, "M": 0.15, "Q": 0.25, "H": 0.30}

_QR_MODE_8 = 2


class EncoderUnavailable(RuntimeError):
    """libqrencode could not be loaded."""


class TooLong(ValueError):
    """The text does not fit in the largest QR symbol at this level."""


class _QRcode(ctypes.Structure):
    _fields_ = [("version", ctypes.c_int),
                ("width", ctypes.c_int),
                ("data", ctypes.POINTER(ctypes.c_ubyte))]


@dataclass(frozen=True)
class Matrix:
    """A QR symbol: ``size`` modules on a side, without the quiet zone."""

    size: int
    version: int
    ec: str
    rows: tuple[tuple[bool, ...], ...]

    def dark(self, x: int, y: int) -> bool:
        """Whether the module at column x, row y is dark; False outside the symbol."""
        return 0 <= x < self.size and 0 <= y < self.size and self.rows[y][x]

    @property
    def eyes(self) -> tuple[tuple[int, int], ...]:
        """Top-left corners of the three 7x7 finder patterns."""
        return ((0, 0), (self.size - 7, 0), (0, self.size - 7))

    def in_eye(self, x: int, y: int) -> bool:
        return any(ex <= x < ex + 7 and ey <= y < ey + 7 for ex, ey in self.eyes)


_lib = None


def _library():
    global _lib
    if _lib is None:
        name = ctypes.util.find_library("qrencode") or "libqrencode.so.4"
        try:
            lib = ctypes.CDLL(name, use_errno=True)
        except OSError as e:
            raise EncoderUnavailable(
                "The QR encoding library (libqrencode) is not installed.") from e
        lib.QRcode_encodeString.restype = ctypes.POINTER(_QRcode)
        lib.QRcode_encodeString.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int,
                                            ctypes.c_int, ctypes.c_int]
        lib.QRcode_encodeData.restype = ctypes.POINTER(_QRcode)
        lib.QRcode_encodeData.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                                          ctypes.c_int]
        lib.QRcode_free.restype = None
        lib.QRcode_free.argtypes = [ctypes.POINTER(_QRcode)]
        _lib = lib
    return _lib


def encode(text: str, ec: str = "M") -> Matrix:
    """Encode ``text`` (as UTF-8) in the smallest symbol that holds it at level ``ec``."""
    if ec not in EC_LEVELS:
        raise ValueError(f"unknown error correction level: {ec!r}")
    data = text.encode("utf-8")
    if not data:
        raise ValueError("nothing to encode")
    lib = _library()
    level = EC_LEVELS.index(ec)
    ctypes.set_errno(0)
    if b"\0" in data:
        code = lib.QRcode_encodeData(len(data), data, 0, level)
    else:
        # The library picks numeric, alphanumeric or byte mode for each stretch
        # of the text; case-sensitive, so nothing is folded to upper case.
        code = lib.QRcode_encodeString(data, 0, level, _QR_MODE_8, 1)
    if not code:
        err = ctypes.get_errno()
        if err == errno.ERANGE:
            raise TooLong("That is too much to fit in a QR code.")
        raise RuntimeError(f"libqrencode failed: {errno.errorcode.get(err, err)}")
    try:
        n = code.contents.width
        cells = code.contents.data
        rows = tuple(tuple(bool(cells[y * n + x] & 1) for x in range(n)) for y in range(n))
        return Matrix(size=n, version=code.contents.version, ec=ec, rows=rows)
    finally:
        lib.QRcode_free(code)
