# Comic Hub

The pink Aero desktop app for the comic pipeline. It runs on top of
`core/cpb_core`, so pages it builds are the same `page.svg` files the command
line and the Photoshop / Illustrator importers use.

## Start it

**As a program (ComicHub.exe):** no Python needed.

- **Download it:** on GitHub, open the **Actions** tab, then the latest
  **ComicHub.exe** run, and download **ComicHub-windows** under Artifacts.
  It's built on a Windows machine every time `hub/` or `core/` changes on
  main.
- **Or build it on your PC:** double-click `hub\build_exe.bat`. It makes
  `dist\ComicHub`.

Either way you get a **folder**. Keep everything in it together, and start
`ComicHub.exe` inside it. Right-click → Pin to Start / taskbar works. The exe
isn't signed, so the first time Windows SmartScreen may say "Windows
protected your PC": click **More info → Run anyway**.

**Windows:** double-click `hub\start_comic_hub.bat`. The first run installs
PySide6 (the hub's only dependency, free and open source) if it's missing.

**By hand,** from the repository root:

```
python -m pip install -r hub/requirements.txt
$env:PYTHONPATH="core;hub"; python -m comic_hub      # Windows PowerShell
PYTHONPATH=core:hub python -m comic_hub              # macOS / Linux
```

## What works (M3)

- **All projects:** your recent projects, **New project…** (a 3-step wizard:
  General, Page setup, Folders & pages), **Open…** a project folder, and
  **Project settings…** (the same tabs, for the open project). The last
  project reopens on start.
- **Pages:** thumbnails grouped by status (Thumbs → Done) with a "+ Add page"
  tile, a details pane where you change a page's status, search, **Add page…**
  and **Batch generate…** (1–50 pages with a live preview; numbering continues
  after your last page).
- **Page builder:** page size, units (mm / cm / in; switching never changes
  the page), stroke colour and width, fill, corner radius, gutter, and
  **Layout options…** (random layouts with a lockable seed, the 36 presets,
  right-to-left numbering). The preview sits on neutral grey with the bleed
  tinted. **Save page** writes `pages/NNN/page_NN.svg` and keeps anything other
  apps added to it; if a panel was reshaped elsewhere, it asks first.
- **Open in Photoshop** (Pages) builds the selected page in Photoshop with
  vector frames, separate guides and live balloon text, saved as
  `page_NN.psd` beside the page; click again later to update that PSD.
- **Exports** writes ticked pages as PNG (one per page, dpi stored in the file)
  or PDF (one file, or one per page), trimmed or with bleed. Drawn pages come
  out lettered: art, panels and balloons, drawn the way the Balloons screen
  draws them. PDFs keep panels and balloons vector, with balloon text as
  outlines, and get exact page boxes plus a TrimBox for print shops.

## Lettering (M4)

- **The font list** shows every installed font (system and "for me only"
  installs), each name drawn in its own face, with its cap height and the
  dialogue size it needs. Click the star to make it a favourite; **Favourites
  only** hides the rest. The search box searches fonts on this screen.
- **The preview** is a speech balloon at print size (100%) or zoomed, with
  your own text.
- **The advisor** takes the project's trim and the scale you draw at, and for
  each role (dialogue, caption, whisper, SFX) gives the size to use at print
  and the size to type in your canvas. Pick your own size and it tells you if
  the letters will read too small. **Save as preset** stores the font and
  size in the project.
- **Calibration sheet…** makes a PDF with up to three fonts at six sizes
  each. Print it at 100% ("Actual size"), check that the bar measures
  100 mm, pick the smallest sample that reads well at arm's length and type
  its code (like `A4`). That becomes the project's preset.

## Balloons (M5, in progress)

- Pick a page in **Pages**, then **Balloons** in the navigation pane.
- **Add balloon** adds a speech balloon; its arrow menu has the other four
  kinds (thought, shout, whisper, caption). Type the text in the inspector;
  Enter makes a line break of your own, other breaks are automatic.
- **Body and tail are separate:** drag inside a balloon to move the body,
  and the tail's tip stays on the speaker unless **Tip follows body** is on.
  The pink corners resize the body (the text re-wraps; **Fit to text** sizes
  it to the text again). The blue handles are the tail: the hollow one is
  where it leaves the body, the solid one is the tip.
- **Keyboard:** Tab switches body / tail, arrows nudge 0.5 mm (Shift: 5 mm),
  Delete removes.
- Each balloon takes its font and size from the Lettering preset for its
  text role, and the inspector shows the printed cap height with a warning
  below 1.5 mm.
- **Save letters** rewrites only the page's Letters layer: panels you
  reshaped in Illustrator and your own additions stay as they are.

## Script (M7)

- **Open script…** reads a .txt, .md, .docx, .odt or .pdf script and copies
  it into the project's `script/` folder. **Who's talking?** lists every
  "Label:" with a first guess; untick stage notes like "Background:".
- **Script page 1 is:** which project page the script starts on.
- **Make missing pages** adds a page for every script page that has none,
  with as many panels as the script asks for, in plain rows you can recut in
  the Page builder. Pages you already have are never changed.
- **Make balloons** puts each line in its panel, in reading order. Sound
  effects are listed for you to letter, not made into balloons.
- On **Pages**, each page shows its script page (hover for the panel notes),
  and ⚠ marks a page whose panel count differs from the script's: recut it,
  or the extra lines share the last panel.

## Drawn pages (M5)

- **Pages → Import drawn pages…** takes PNG, JPEG, WebP and PDF files. Each
  image, and each page of a PDF, becomes one page at its real size (the
  image's own resolution, or the one you set in the dialog).
- Tick **The art includes the bleed** if you painted past the trim; otherwise
  the art is the trim and the bleed around it stays white.
- The art is copied into the page's folder as `page_NN_art.png` and linked
  under the panels and letters, so page.svg stays small.
- Drawn pages open straight in **Balloons** (there are no panels to build).
- PDFs need pypdfium2, which `start_comic_hub.bat` installs with PySide6.

On Windows 11 the title bar is tinted pink natively (`winframe.py`), so snap
layouts and the rest of the window behaviour stay normal.

## Files

```
comic_hub/
    __main__.py     starts the app
    main_window.py  address bar, command bar, navigation, screens, status bar
    balloons_view.py  the Balloons screen: canvas with body/tail handles, inspector
    art_import.py   Import drawn pages dialog; pdf_art.py renders PDF pages (pypdfium2)
    views.py        All projects, Pages, Page builder, placeholders
    photoshop.py    Open in Photoshop: finds Photoshop, hands it the importer for a page
    export.py       draws lettered pages into PNG / PDF; exports_view.py is the screen
    lettering_view.py  Lettering: font list, preview, size advisor, calibration dialog
    calibration_pdf.py draws the calibration sheet to a real-size PDF
    dialogs.py      project wizard / settings, add page, batch, layout options
    widgets.py      UnitSpinBox (stores mm), page preview, thumbnails, toast
    theme.py        the pink Aero stylesheet and colour tokens
    icons.py        SVG icons and Inky the mascot
    winframe.py     pink title bar on Windows 11
    assets/         arrow images the stylesheet needs as files
```

Tests: `python -m pytest tests/test_hub.py` (they run headless and skip
themselves if PySide6 isn't installed).
