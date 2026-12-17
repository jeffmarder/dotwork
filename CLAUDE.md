# Dotwork: notes for coding agents

A QR code designer for the KDE Plasma desktop. Type what the code should say (a web address,
text, a Wi-Fi network, a contact, an email, a phone number, a text message), choose how it
looks (the shape of the body, of the eye frames and of the eye balls, the colors or a
gradient, the background, a logo in the middle), and export it as PNG or SVG. A library in
the app keeps the codes you made, each with a title and a description, to view, change and
export again. The look and feel are Plasma's own, and it has to be beautiful and obvious
to use.

## Session notes

`docs/private/` is gitignored: notes between the maintainer and their coding agent. The work
may pass between agents and models, so everything a newcomer needs is written down there: the
decisions, and the reasoning around them.

- **Starting a session:** read `docs/private/handoff.md` first. It is the starting prompt for
  a fresh session: where things stand, what to do first. Then `docs/private/concept.md` for
  the design, and the active sprint.
- **Sprints:** work that spans more than one session gets a doc in `docs/private/sprints/`:
  goal, decisions, and a checklist. Tick items as they're done and record decisions as
  they're made. When a sprint is finished, move it to `docs/private/sprints/archive/` and
  carry anything left open to the next sprint or the handoff's open items. The sprints'
  `README.md` lists the active ones.
- **Decisions:** when the maintainer decides something, record it in `concept.md` section 2
  (with their words in appendix A) and in the active sprint. Proposals stay marked as
  proposals until the maintainer confirms them.
- **Notes:** design conversations are minuted in `docs/private/notes/`, one file per session
  or topic (`DATE-topic.md`, listed in its `README.md`): what was discussed, what was
  explored and rejected and why, what was decided, what was left open, what was checked by
  running and what was only stated. Write them before the session ends, for a reader who
  wasn't there.
- **Records:** raw observations worth keeping but not publishing (which shapes scanned with
  which reader, measurements, mock-ups and icon candidates) go in `docs/private/records/`.
- **Ending a session** (or before the context is cleared): rewrite the handoff so a fresh
  session can start from it alone. Current state first, settled decisions, what's next.
  Leave history to Git and the sprint archive.

Two repositories: this one is treated as public from the first commit. `docs/private/` is a
separate Git repository of its own, nested here and ignored by this one, with no remote; it
is never pushed anywhere (a `pre-push` hook refuses). Commit there after each piece of
writing, with a plain message, so the notes have history too. If it is missing in a fresh
checkout, that is expected: it exists only on the maintainer's machine.

Nothing from `docs/private/` belongs in a commit, a public doc or a commit message of this
repository.

## Commands

Development uses uv. PySide6 comes from the distribution, so the environment is built on
the system's Python with access to its packages; `pyproject.toml` tells uv never to use a
Python it downloaded.

```sh
# Once per checkout (a second). Not a plain `uv sync`: without the flag the environment
# cannot see the system's PySide6.
uv venv --system-site-packages && uv sync

# All tests (about 10 seconds). The scan tests build a small ZXing reader with g++ on
# first use and are skipped, and reported as skipped, where that cannot be built.
QT_QPA_PLATFORM=offscreen uv run python -m unittest discover -s tests

# Every shape in the catalog on one sheet, plus a few whole designs: local/shapes.png
uv run tools/contact-sheet.py

# The app. --sample opens a throwaway library of made-up codes instead of your own.
uv run dotwork
uv run dotwork --sample

# The app icon (data/io.github.jeffmarder.Dotwork.svg): a working code that leads to the
# project's page, drawn by the app's own renderer. A test scans it.
uv run tools/make-icon.py

# Screenshots of every view, light and dark, into local/shots/ (about 40 seconds).
# Headless KWin at 2x; nothing appears on screen. Look at them after any visible change.
tools/screenshots.sh

# The README's pictures are three of those, copied by hand when the window changes:
# colors-light -> docs/images/editor.png, library-dark -> library.png, shapes-light -> shapes.png

# The Nix package (packaging/nix/package.nix): builds it, runs all tests in the sandbox
# and fails if any is skipped (about a minute). The command lands in result/bin/dotwork.
# Nix only sees files Git knows about: `git add` a new file before building.
nix build .#dotwork
```

Add each new command here when it first works, with what it does and how long it takes.

## Layout

- `src/dotwork/encoder.py`: text to a matrix of modules, through the system's libqrencode.
- `src/dotwork/content.py`: the text for each kind of content (Wi-Fi, contact, email, ...).
- `src/dotwork/design.py`: how a code looks, as a plain record that converts to JSON.
- `src/dotwork/geometry.py`, `shapes.py`: outlines in module units; the shape catalog.
- `src/dotwork/render.py`: matrix and design to SVG. The SVG is the one description of a
  finished code; `raster.py` turns it into pixels with Qt and reads logo files.
- `src/dotwork/library.py`: saved codes as plain folders (`code.json`, `preview.png`).
- `src/dotwork/controller.py`: what the window talks to (`app` in QML); `app.py` sets Qt up
  and holds the image providers and the development aids (`DOTWORK_OPEN`, `DOTWORK_SECTION`,
  `DOTWORK_PICKER`, `DOTWORK_SCREENSHOT`, `DOTWORK_LIBRARY`, `DOTWORK_SAMPLE`).
- `src/dotwork/qml/`: the window. `Theme.qml` derives every color from the system palette;
  all text goes through `Txt.qml` (plain text, a test checks).
- `tests/support/`: the ZXing reader the scan tests use.
- `local/` (gitignored): scratch output.

## Working here

- **The experience is the test:** someone who has never seen the app makes a good-looking
  code that scans, exports it and finds it again in the library, without reading anything.
  Every change to the design shows in the preview at once. A feature that needs explaining
  is not finished.
- **A code that does not scan is a bug,** however good it looks. Every shape in the
  catalog is read back by the scan tests; a new shape comes with its place in them, and a
  shape that fails is fixed or left out. The scan tests read a clean render, the easiest
  case: they show a shape is not broken, not that every phone will read it on paper.
- **One description of a code:** the preview, the PNG and the SVG all come from
  `render.to_svg`. Never draw the same code a second way.
- **Saved designs outlive the code:** shape identifiers and the fields of a design are
  stored in the library. Never rename or reuse one; add, and keep reading the old.
- **Native to Plasma:** system colors, the accent color, Breeze icons, light and dark,
  KDE's animation speed, full keyboard control. Prefer what Qt and KDE already provide. Use
  the distribution's PySide6, never the PyPI wheel (it cannot load the KDE platform theme).
  No dependency a Plasma system does not already have, without asking the maintainer.
  Development tools go in a uv dependency group, never in the project's dependencies.
- **Original designs:** the shapes, icons and layout are our own. Other QR designers show
  which features people expect; they are never a source of artwork or wording.
- **Report what ran:** which tests ran, passed or failed, and which were skipped. A test
  that didn't run didn't pass.
- **Verify before stating:** check how Qt, QML, libqrencode, ZXing or KDE behaves by reading
  its source or running it, before writing it into code, a comment or a doc.
- **Failures are results:** record what did not work (a shape that would not scan, a Qt
  limit) as carefully as what did.
- **A bug fix comes with a test** that fails without it.
- **Plan before building:** plan the next slice with the maintainer before writing much
  code. For the interface, show a mock-up or a screenshot before building it out.
- **Look at what you made:** after changing anything visible, render it (the contact sheet,
  a screenshot) and look, in light and dark.
- **Write for publication:** the repository may go public. No paths under the developer's
  home directory, host names, keys or personal details in tracked files. Public write-ups
  cite related work and never claim "first" or "novel".
- **Git:** work on `main`; commit when the maintainer has seen the change or asked for it;
  push only when asked. Commits carry no AI co-author trailers.
- **Style:** American English and plain wording in docs, messages and the interface. Refer to example people by
  name or as "they". Every source file carries the SPDX header (REUSE).
