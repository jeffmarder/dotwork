# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""The saved codes: one folder each, holding plain files.

    <root>/<id>/code.json     title, description, content, design, dates
    <root>/<id>/preview.png   what the library shows

Nothing here needs Qt; the caller hands in the preview's bytes.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone, UTC

FORMAT = 1
_ID = re.compile(r"^[0-9a-f]{32}$")


@dataclass
class Entry:
    id: str = ""
    title: str = ""
    description: str = ""
    kind: str = "url"
    fields: dict = field(default_factory=dict)
    design: dict = field(default_factory=dict)
    created: str = ""   # ISO 8601, UTC
    modified: str = ""

    def to_dict(self) -> dict:
        return {"format": FORMAT, "id": self.id, "title": self.title,
                "description": self.description, "kind": self.kind, "fields": self.fields,
                "design": self.design, "created": self.created, "modified": self.modified}


class Library:
    def __init__(self, root: str) -> None:
        self.root = root

    def _dir(self, entry_id: str) -> str:
        if not _ID.match(entry_id):
            raise ValueError(f"not a library id: {entry_id!r}")
        return os.path.join(self.root, entry_id)

    def preview_path(self, entry_id: str) -> str:
        return os.path.join(self._dir(entry_id), "preview.png")

    def entries(self) -> list[Entry]:
        """Every readable code, most recently changed first."""
        found = []
        try:
            names = os.listdir(self.root)
        except OSError:
            return []
        for name in names:
            if _ID.match(name):
                try:
                    found.append(self.load(name))
                except (OSError, ValueError, KeyError):
                    continue  # a damaged folder is skipped, never deleted
        found.sort(key=lambda e: e.modified, reverse=True)
        return found

    def load(self, entry_id: str) -> Entry:
        with open(os.path.join(self._dir(entry_id), "code.json"), encoding="utf-8") as f:
            d = json.load(f)
        if not isinstance(d, dict):
            raise ValueError("code.json is not an object")
        return Entry(id=entry_id, title=str(d.get("title", "")),
                     description=str(d.get("description", "")), kind=str(d.get("kind", "url")),
                     fields=dict(d.get("fields") or {}), design=dict(d.get("design") or {}),
                     created=str(d.get("created", "")), modified=str(d.get("modified", "")))

    def save(self, entry: Entry, preview: bytes | None, now: datetime | None = None) -> Entry:
        """Write a new code (empty id) or replace an existing one; returns it with id and dates."""
        stamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat(
            timespec="seconds")
        if not entry.id:
            entry.id = uuid.uuid4().hex
            entry.created = stamp
        entry.modified = stamp
        folder = self._dir(entry.id)
        os.makedirs(folder, exist_ok=True)
        self._write(os.path.join(folder, "code.json"),
                    json.dumps(entry.to_dict(), ensure_ascii=False, indent=1).encode("utf-8"))
        if preview is not None:
            self._write(os.path.join(folder, "preview.png"), preview)
        return entry

    @staticmethod
    def _write(path: str, data: bytes) -> None:
        # Write beside the file and rename, so a crash never leaves half a code.
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(tmp, path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def delete(self, entry_id: str) -> None:
        shutil.rmtree(self._dir(entry_id))
