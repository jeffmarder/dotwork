# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""Read a rendered code back with ZXing, to check that a design still scans.

The reader is a small C++ program (zxdecode.cpp) built on first use. Where a
compiler or ZXing's headers are missing, ``available()`` is False and the
tests that need it are skipped, and reported as skipped.
"""

import atexit
import os
import shutil
import subprocess
import tempfile

from PySide6.QtGui import QImage

_HERE = os.path.dirname(os.path.abspath(__file__))
_binary: str | None = None
_tried = False


def available() -> bool:
    global _binary, _tried
    if not _tried:
        _tried = True
        if shutil.which("g++") and shutil.which("pkg-config"):
            flags = subprocess.run(["pkg-config", "--cflags", "--libs", "zxing"],
                                   capture_output=True, text=True)
            if flags.returncode == 0:
                work = tempfile.mkdtemp(prefix="dotwork-scan-")
                atexit.register(shutil.rmtree, work, True)
                out = os.path.join(work, "zxdecode")
                built = subprocess.run(["g++", "-O1", "-std=c++20", "-o", out,
                                        os.path.join(_HERE, "zxdecode.cpp"),
                                        *flags.stdout.split()], capture_output=True)
                if built.returncode == 0:
                    _binary = out
    return _binary is not None


def scan(image: QImage) -> str | None:
    """The text ZXing reads from the image, or None when it finds no code."""
    gray = image.convertToFormat(QImage.Format.Format_Grayscale8)
    w, h = gray.width(), gray.height()
    pixels = b"".join(bytes(gray.constScanLine(y)[:w]) for y in range(h))
    result = subprocess.run([_binary], input=b"%d %d\n" % (w, h) + pixels, capture_output=True)
    return result.stdout.decode("utf-8") if result.returncode == 0 else None
