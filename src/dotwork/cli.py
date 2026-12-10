# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""The command line: starts the window."""

from __future__ import annotations

import argparse

from dotwork import APP_NAME, __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dotwork", description=f"{APP_NAME}: design QR codes.")
    parser.add_argument("--sample", action="store_true",
                        help="open with a few made-up codes in a throwaway library")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    args = parser.parse_args(argv)
    from dotwork.app import run
    return run(sample_mode=args.sample)
