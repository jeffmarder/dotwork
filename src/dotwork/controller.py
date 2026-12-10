# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

"""What the window talks to: the code being edited, and the library."""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone, UTC

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QImage

from dotwork import APP_NAME, content, encoder, raster, render, shapes
from dotwork.design import BACKDROPS, PAINT_KINDS, Design, Logo, Paint, check_color
from dotwork.library import Entry, Library

PREVIEW_PIXELS = 360
SECTIONS = ("content", "shapes", "colors", "logo")

# Design values as the interface names them -> how they are checked.
_SHAPE_KEYS = {"body": shapes.BODIES, "eyeFrame": shapes.EYE_FRAMES, "eyeBall": shapes.EYE_BALLS}
_COLOR_KEYS = ("color", "color2")
_OPTIONAL_COLOR_KEYS = ("eyeFrameColor", "eyeBallColor", "background")


def friendly_date(iso: str, now: datetime | None = None) -> str:
    """Today, Yesterday, "4 Dec", or "4 Dec 2025" for another year."""
    try:
        when = datetime.fromisoformat(iso).astimezone()
    except ValueError:
        return ""
    now = (now or datetime.now(UTC)).astimezone()
    days = (now.date() - when.date()).days
    if days == 0:
        return "Today"
    if days == 1:
        return "Yesterday"
    text = f"{when.day} {when.strftime('%b')}"
    return text if when.year == now.year else f"{text} {when.year}"


def file_name(title: str) -> str:
    """A title as a file name: nothing a file system or shell trips on."""
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', " ", title).strip(" .")
    return re.sub(r"\s+", " ", name)[:80] or "code"


class Controller(QObject):
    viewChanged = Signal()
    sectionChanged = Signal()
    metaChanged = Signal()
    formChanged = Signal()      # another kind, or another code: rebuild the form
    fieldsChanged = Signal()
    designChanged = Signal()
    previewChanged = Signal()
    libraryChanged = Signal()
    dirtyChanged = Signal()
    recentChanged = Signal()
    notice = Signal(str)        # one line to show the person

    def __init__(self, library: Library, motion_factor: float = 1.0) -> None:
        super().__init__()
        self._library = library
        self._motion = motion_factor
        self._view = "library"
        self._section = "content"
        self._recent: list[str] = []
        self._revision = 0
        self._matrix: encoder.Matrix | None = None
        self._problem = ""
        self._reset()

    # ---- state ---------------------------------------------------------------

    def _reset(self, entry: Entry | None = None) -> None:
        e = entry or Entry()
        self._id = e.id
        self._created = e.created
        self._title = e.title
        self._description = e.description
        self._kind = e.kind if e.kind in {k["id"] for k in content.KINDS} else "url"
        self._fields = dict(e.fields)
        try:
            self._design = Design.from_dict(e.design)
        except (ValueError, KeyError, TypeError):
            self._design = Design()  # a design from a newer version: start plain
        self._dirty = False
        self._rebuild()

    def _rebuild(self) -> None:
        text = content.build(self._kind, self._fields)
        self._problem = ""
        self._matrix = None
        if text:
            try:
                # A logo hides modules; the highest level wins them back.
                self._matrix = encoder.encode(text, "H" if self._design.logo else "M")
            except encoder.TooLong as e:
                self._problem = str(e)
            except encoder.EncoderUnavailable as e:
                self._problem = str(e)
        self._revision += 1
        self.previewChanged.emit()

    def _touch(self) -> None:
        if not self._dirty:
            self._dirty = True
            self.dirtyChanged.emit()

    def preview_image(self, pixels: int) -> QImage:
        if self._matrix is None:
            return QImage()
        return raster.to_image(self._matrix, self._design, pixels)

    def logo_image(self, pixels: int) -> QImage:
        logo = self._design.logo
        return raster.logo_image(logo, pixels, pixels) if logo else QImage()

    # ---- constants for the interface ------------------------------------------

    @Property(str, constant=True)
    def appName(self) -> str:
        return APP_NAME

    @Property(float, constant=True)
    def motionFactor(self) -> float:
        return self._motion

    @Property("QVariantList", constant=True)
    def kinds(self) -> list:
        return [{"id": k["id"], "label": k["label"]} for k in content.KINDS]

    @Property("QVariantList", constant=True)
    def bodies(self) -> list:
        return [{"id": k, "label": v[0]} for k, v in shapes.BODIES.items()]

    @Property("QVariantList", constant=True)
    def eyeFrames(self) -> list:
        return [{"id": k, "label": v[0]} for k, v in shapes.EYE_FRAMES.items()]

    @Property("QVariantList", constant=True)
    def eyeBalls(self) -> list:
        return [{"id": k, "label": v[0]} for k, v in shapes.EYE_BALLS.items()]

    # ---- where we are ----------------------------------------------------------

    def _get_view(self) -> str:
        return self._view

    def _set_view(self, value: str) -> None:
        if value in ("library", "editor") and value != self._view:
            self._view = value
            self.viewChanged.emit()

    view = Property(str, _get_view, _set_view, notify=viewChanged)

    def _get_section(self) -> str:
        return self._section

    def _set_section(self, value: str) -> None:
        if value in SECTIONS and value != self._section:
            self._section = value
            self.sectionChanged.emit()

    section = Property(str, _get_section, _set_section, notify=sectionChanged)

    # ---- title and description ---------------------------------------------------

    def _get_title(self) -> str:
        return self._title

    def _set_title(self, value: str) -> None:
        if value != self._title:
            self._title = value
            self._touch()
            self.metaChanged.emit()

    title = Property(str, _get_title, _set_title, notify=metaChanged)

    def _get_description(self) -> str:
        return self._description

    def _set_description(self, value: str) -> None:
        if value != self._description:
            self._description = value
            self._touch()
            self.metaChanged.emit()

    description = Property(str, _get_description, _set_description, notify=metaChanged)

    @Property(bool, notify=dirtyChanged)
    def dirty(self) -> bool:
        return self._dirty

    @Property(bool, notify=metaChanged)
    def saved(self) -> bool:
        return bool(self._id)

    # ---- content -------------------------------------------------------------------

    def _get_kind(self) -> str:
        return self._kind

    def _set_kind(self, value: str) -> None:
        if value != self._kind and any(k["id"] == value for k in content.KINDS):
            self._kind = value
            self._touch()
            self.formChanged.emit()
            self._rebuild()

    kind = Property(str, _get_kind, _set_kind, notify=formChanged)

    @Property(str, notify=formChanged)
    def kindLabel(self) -> str:
        return content.kind(self._kind)["label"]

    @Property("QVariantList", notify=formChanged)
    def fieldSpecs(self) -> list:
        return content.kind(self._kind)["fields"]

    @Property("QVariantMap", notify=fieldsChanged)
    def fields(self) -> dict:
        return dict(self._fields)

    @Slot(str, "QVariant")
    def setField(self, name: str, value) -> None:
        if self._fields.get(name) != value:
            self._fields[name] = value
            self._touch()
            self.fieldsChanged.emit()
            self._rebuild()

    # ---- the preview -----------------------------------------------------------------

    @Property(str, notify=previewChanged)
    def previewSource(self) -> str:
        return f"image://code/preview/{self._revision}"

    @Property(bool, notify=previewChanged)
    def hasCode(self) -> bool:
        return self._matrix is not None

    @Property(str, notify=previewChanged)
    def problem(self) -> str:
        return self._problem

    @Property(str, notify=previewChanged)
    def sizeText(self) -> str:
        return f"{self._matrix.size} × {self._matrix.size} modules" if self._matrix else ""

    @Property(bool, notify=previewChanged)
    def logoTooBig(self) -> bool:
        """Whether the logo clears more than a reader can be trusted to recover."""
        return bool(self._matrix and self._design.logo
                    and render.cleared_fraction(self._matrix, self._design) > 0.16)

    # ---- the design --------------------------------------------------------------------

    @Property("QVariantMap", notify=designChanged)
    def design(self) -> dict:
        d = self._design
        g = d.logo
        return {
            "body": d.body, "eyeFrame": d.eye_frame, "eyeBall": d.eye_ball,
            "fillKind": d.fill.kind, "color": d.fill.color, "color2": d.fill.color2,
            "angle": d.fill.angle,
            "eyeFrameColor": d.eye_frame_color or "", "eyeBallColor": d.eye_ball_color or "",
            "background": d.background or "", "margin": d.margin,
            "hasLogo": g is not None, "logoSize": g.size if g else 0.22,
            "logoClear": g.clear if g else True, "logoBackdrop": g.backdrop if g else "square",
        }

    @Slot(str, "QVariant")
    def setDesign(self, key: str, value) -> None:
        """Change one design value; a value that makes no sense is ignored."""
        d = self._design
        try:
            if key in _SHAPE_KEYS:
                if value not in _SHAPE_KEYS[key]:
                    return
                new = d.with_(**{{"body": "body", "eyeFrame": "eye_frame",
                                  "eyeBall": "eye_ball"}[key]: value})
            elif key == "fillKind":
                if value not in PAINT_KINDS:
                    return
                new = d.with_(fill=Paint(value, d.fill.color, d.fill.color2, d.fill.angle))
            elif key in _COLOR_KEYS:
                f = d.fill
                new = d.with_(fill=Paint(f.kind, value if key == "color" else f.color,
                                         value if key == "color2" else f.color2, f.angle))
            elif key == "angle":
                new = d.with_(fill=Paint(d.fill.kind, d.fill.color, d.fill.color2,
                                         float(value) % 360))
            elif key in _OPTIONAL_COLOR_KEYS:
                field = {"eyeFrameColor": "eye_frame_color", "eyeBallColor": "eye_ball_color",
                         "background": "background"}[key]
                new = d.with_(**{field: check_color(value) if value else None})
            elif key == "margin":
                new = d.with_(margin=int(value))
            elif key in ("logoSize", "logoClear", "logoBackdrop") and d.logo:
                g = d.logo
                new = d.with_(logo=Logo(
                    g.data, g.mime, g.aspect,
                    size=min(0.4, max(0.1, float(value))) if key == "logoSize" else g.size,
                    clear=bool(value) if key == "logoClear" else g.clear,
                    backdrop=value if key == "logoBackdrop" and value in BACKDROPS else g.backdrop,
                    padding=g.padding))
            else:
                return
        except (ValueError, TypeError):
            return
        if new != d:
            self._apply(new)

    def _apply(self, design: Design) -> None:
        had_logo = self._design.logo is not None
        self._design = design
        self._touch()
        self.designChanged.emit()
        if had_logo != (design.logo is not None):
            self._rebuild()  # the correction level follows the logo
        else:
            self._revision += 1
            self.previewChanged.emit()

    @Slot(QUrl)
    def setLogo(self, url: QUrl) -> None:
        old = self._design.logo
        options = ({"size": old.size, "clear": old.clear, "backdrop": old.backdrop} if old else {})
        try:
            logo = raster.load_logo(url.toLocalFile(), **options)
        except raster.LogoProblem as e:
            self.notice.emit(str(e))
            return
        self._apply(self._design.with_(logo=logo))

    @Slot()
    def removeLogo(self) -> None:
        if self._design.logo:
            self._apply(self._design.with_(logo=None))

    @Property(str, notify=designChanged)
    def logoSource(self) -> str:
        return f"image://code/logo/{self._revision}" if self._design.logo else ""

    # ---- colors used lately ---------------------------------------------------------------

    @Property("QStringList", notify=recentChanged)
    def recentColors(self) -> list:
        return list(self._recent)

    @Slot(str)
    def rememberColor(self, value: str) -> None:
        try:
            value = check_color(value)
        except ValueError:
            return
        if self._recent[:1] != [value]:
            self._recent = ([value] + [c for c in self._recent if c != value])[:8]
            self.recentChanged.emit()

    # ---- export -----------------------------------------------------------------------------

    @Property(str, notify=metaChanged)
    def suggestedName(self) -> str:
        return file_name(self._title)

    @Slot(QUrl, int, result=bool)
    def exportTo(self, url: QUrl, pixels: int) -> bool:
        """Write the code as SVG or PNG, by the file's ending (PNG when there is none)."""
        if self._matrix is None:
            return False
        path = url.toLocalFile()
        if not path:
            return False
        if not path.lower().endswith((".svg", ".png")):
            path += ".png"
        try:
            if path.lower().endswith(".svg"):
                raster.save_svg(self._matrix, self._design, path, pixels)
            else:
                raster.save_png(self._matrix, self._design, path, pixels)
        except OSError:
            self.notice.emit(f"“{os.path.basename(path)}” could not be written.")
            return False
        self.notice.emit(f"Exported “{os.path.basename(path)}”.")
        return True

    # ---- the library ---------------------------------------------------------------------------

    @Property("QVariantList", notify=libraryChanged)
    def library(self) -> list:
        return [{"id": e.id, "title": e.title or "Untitled", "description": e.description,
                 "kind": content.kind(e.kind)["label"] if e.kind in content._BY_ID else "",
                 "date": friendly_date(e.modified),
                 "preview": QUrl.fromLocalFile(self._library.preview_path(e.id)).toString()
                            + "?" + e.modified}
                for e in self._library.entries()]

    @Slot()
    def newCode(self) -> None:
        self._open(None)

    @Slot(str)
    def openCode(self, entry_id: str) -> None:
        try:
            entry = self._library.load(entry_id)
        except (OSError, ValueError, KeyError):
            self.notice.emit("That code could not be opened.")
            self.libraryChanged.emit()
            return
        self._open(entry)

    def _open(self, entry: Entry | None) -> None:
        self._reset(entry)
        self._section = "content"
        self.sectionChanged.emit()
        for signal in (self.metaChanged, self.formChanged, self.fieldsChanged,
                       self.designChanged, self.dirtyChanged):
            signal.emit()
        self._set_view("editor")

    @Slot(result=bool)
    def save(self) -> bool:
        """Save the code being edited to the library, as new or over itself."""
        if self._matrix is None:
            self.notice.emit("There is nothing to save yet.")
            return False
        entry = Entry(id=self._id, title=self._title.strip(),
                      description=self._description.strip(), kind=self._kind,
                      fields=dict(self._fields), design=self._design.to_dict(),
                      created=self._created)
        try:
            preview = raster.png_bytes(self.preview_image(PREVIEW_PIXELS))
            entry = self._library.save(entry, preview)
        except OSError:
            self.notice.emit("The code could not be saved.")
            return False
        self._id, self._created = entry.id, entry.created
        self._dirty = False
        self.dirtyChanged.emit()
        self.metaChanged.emit()
        self.libraryChanged.emit()
        self.notice.emit("Saved to the library.")
        return True

    @Slot(str)
    def deleteCode(self, entry_id: str) -> None:
        try:
            self._library.delete(entry_id)
        except (OSError, ValueError):
            self.notice.emit("That code could not be deleted.")
        self.libraryChanged.emit()

    @Slot()
    def showLibrary(self) -> None:
        """Leave the editor; whatever was not saved is dropped."""
        self._set_view("library")
