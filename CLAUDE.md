# Notes for Claude

This repo is Antares's (Ivón's) solo comic pipeline. It started as a Krita
plugin (Comic Page Builder 0.13, in `comicpagebuilder/`) and is being rebuilt
as a pure-Python core + a pink Windows-7-style hub app + importers for
Photoshop, Illustrator and Krita. The plan and every decision live in
`docs/DESIGN.md`. Read its section 1 (decisions D1–D9) and section 14
(milestones) before changing anything.

## Where things stand (2026-11-19)

- **M0 done:** `core/cpb_core/`: units, page geometry, layouts (gutter-free
  cells, seeded BSP, presets, grid).
- **M1 done:** `core/cpb_core/svg/` writes and reads `page.svg`; CLI is
  `python -m cpb_core build | batch | info | papers | borders`.
- **M2 done 2026-11-18** in the local session: PS and AI import work (two
  PS fixes). CSP keeps the PSD's groups and clipping but rasterizes borders,
  so `python -m cpb_core borders page.svg` now writes a borders-only SVG for
  CSP's File → Import → Vector (tested, rounded corners too). Details are in
  `importers/M2_RESULTS.md`.
  The original brief for that test follows. The import scripts were written but
  had never run in the real apps:
  - `importers/photoshop/import_page.psjs` (UXP script, Photoshop 27.4)
  - `importers/illustrator/import_page.jsx` (ExtendScript, Illustrator 30.2)
  - Clip Studio Paint EX 4.0.3 only gets tested by opening the saved PSD.
- **Photoshop re-import done 2026-11-18.** Running `import_page.psjs` with a
  PSD it made as the active document updates the frames in place:
  - the hub's layers are found by XMP tags;
  - art layers are never touched;
  - one history step.

  The test results are in `importers/M2_RESULTS.md`, under "After M2".
- **Illustrator re-import done 2026-11-18**, the same idea:
  - hub items carry a `Comic Page Builder: …` note;
  - updates leave lettering and the user's own items alone.

  Illustrator can't undo a script in one step, so File → Revert is the way
  back (the script asks before updating unsaved work).

- **M3 done 2026-11-18** in the cloud session: the hub app in `hub/`
  (start with `hub\start_comic_hub.bat`) and `core/cpb_core/project.py`
  (project.json, `pages/NNN/page_NN.svg`). Screens: All projects (wizard +
  settings), Pages (status groups, add, batch), Page builder (save keeps
  other apps' edits). It was only ever run headless on Linux, so **on
  Windows, please check**:
  - the title bar turns pink on Windows 11 (`hub/comic_hub/winframe.py`);
  - Segoe UI is used and nothing is clipped at 125% / 150% display scaling;
  - `start_comic_hub.bat` installs PySide6 on first run and starts the app;
  - a page saved in the hub imports into Photoshop and Illustrator as before.

  Write what you find to `hub/WINDOWS_CHECK.md`, fix small things, commit, push.
- **M3 Windows check done 2026-11-18** in the local session. All four points
  pass after five small fixes: dialogs' title bars, a forced light theme
  under Windows dark mode, the window fitting the screen at 125 % / 150 %,
  typing `3.5` under a comma locale, and the wizard's trim row. Scaling was
  emulated with `QT_SCALE_FACTOR`. Open questions are at the end of
  `hub/WINDOWS_CHECK.md`.
- **Page files renamed 2026-11-18** (Ivón's call): `pages/007/page_07.svg`
  instead of `pages/007/page.svg`, so Photoshop and Illustrator tabs show
  the page number. Old projects are renamed when they open.
- **M4 built 2026-11-19** in the cloud session, not finished yet. It has:
  - `core/cpb_core/lettering/`: a font reader, the size advisor and the
    calibration sheet layout;
  - the hub's Lettering screen (`hub/comic_hub/lettering_view.py`);
  - the calibration PDF (`calibration_pdf.py`);
  - presets in `project.json` under `"lettering"`.

  It only ran headless on Linux, with Linux fonts. **On Windows, please
  check** and write the results to `hub/WINDOWS_CHECK.md` under "M4":
  - The font list has Ivón's indie and Google fonts, including ones installed
    "for me only" (`%LOCALAPPDATA%\Microsoft\Windows\Fonts`). Each name is
    drawn in its own face, with the right style (Light vs Regular, Italic).
    Watch for families with many weights: Qt on Windows may name them
    differently from the font file. `font_for()` in `lettering_view.py`
    handles that.
  - A font marked "(measured)" gets a sensible cap height (about 0.65–0.75
    em for most fonts).
  - **Calibration sheet…** saves a PDF to `exports/`, opens it, and the PDF
    lists the fonts as embedded (in Acrobat: File → Properties → Fonts).
  - **The test print**, which is M4's done-when. Ask Ivón to:
    1. print the dialogue sheet at 100% / "Actual size";
    2. measure the 100 mm bar;
    3. type the code of the best sample.

    Check that `project.json` then has the preset. If the bar isn't 100 mm,
    the print dialog scaled the page. That's a settings issue, not a bug,
    but write it down.
  - Each preset's `ps_name` is the name Photoshop and Illustrator show for
    that font. Check one in each app. M5 balloons will rely on it.

  Then mark M4 ✅ in `docs/DESIGN.md` §14 and here.

- **M5 started 2026-11-25** in the local session, core first:
  - `core/cpb_core/balloons/`: `Balloon` and `Tail` as parameters (D6),
    outlines for all five kinds as one path (M/L/C/Z only, no arcs, so the
    Photoshop importer can map them), and text fitting with a pluggable
    `measure` (the hub should pass Qt's real widths; the core's
    `approx_measure` is a rough guess).
  - `core/cpb_core/svg/letters.py` writes and reads the Letters layer:
    one `cpb-balloon-N` group per balloon, parameters on the group, text
    pre-broken into positioned tspans.
  - `Page.balloons = None` means "leave the Letters layer alone", so the
    page builder's saves never wipe lettering.
  - **Watch out:** Qt's `QSvgRenderer` (SVG Tiny 1.2) ignores tspan x/y and
    runs a balloon's lines together. Previews flatten each tspan into its own
    `<text>` in memory first (the file keeps tspans for Illustrator). Also,
    `QT_QPA_PLATFORM=offscreen` on Windows has no fonts (text draws as
    boxes), so check text rendering with the normal platform.
  - **Balloons screen done 2026-11-25** (`hub/comic_hub/balloons_view.py`):
    canvas that paints balloons itself with Qt's real font widths, body
    handles (pink) and tail handles (blue), inspector, keyboard, size check.
    **Save letters** uses `Project.save_balloons`, which rewrites only the
    Letters layer. Checked on Windows with a real window screenshot.
  - Assumption to confirm with Ivón: page mm are print mm, so a balloon's
    font size is the preset's print size (work_scale isn't applied).
  - **Drawn pages (D7) done 2026-11-25:** `core/cpb_core/art.py` reads
    PNG/JPEG/WebP headers (size + dpi) with the stdlib; `Project.add_art_page`
    copies the image beside page.svg as `page_NN_art.<ext>` and links it from
    a `cpb-art` layer (`xlink:href`, under the panels). PDFs are rendered to
    PNG by the hub with **pypdfium2** (Ivón approved it; Apache/BSD, in
    `hub/requirements.txt`, imported lazily in `hub/comic_hub/pdf_art.py`).
    Drawn pages skip the builder and open in Balloons. The hub paints the art
    itself (`widgets.render_page`), since Qt can't follow page.svg's relative
    link when the SVG comes from memory.
    The PS and AI importers don't handle the art layer yet.
  - Balloon text on the canvas is drawn as outlines (`QPainterPath.addText`):
    `drawText` under a scaled painter got ClearType colour fringes on Windows.
  - **Decided 2026-11-25 (Ivón):** a manual layout builder is wanted, and
    the randomizer must not be the first tab or the default anywhere.
    Still open (she's thinking it over): the approach. Proposed: knife cuts
    at any angle on the split tree + inset/overlapping panels, replacing the
    0.13 click-the-gutter grid. Panels would become polygons; the PS
    importer would need polygon frames. Until then the hub still defaults to
    random layouts (Layout options' first tab, Add page, wizard pages).
  - **Layout builder prototype, branch `layout-builder-prototype`
    (2026-11-25), merged into main 2026-11-26:** `core/cpb_core/layouts/knife.py` (split tree
    with cuts at any angle, convex polygons, per-edge gutters, insets with a
    paper halo, presets/random layouts convert to a cut tree) and the Page
    builder's Select / Knife / Inset panel / Merge tools with undo
    (`hub/comic_hub/layout_canvas.py`). Round 2 (Ivón's feedback): Shift
    snaps to 15° steps and Ctrl centres a cut in its panel (like Maya's
    edge-loop centre; Ivón swapped them from the first try), gutters slide by dragging, insets have their own cut tree
    (in inset coordinates, so cuts move with them), Select moves/resizes
    insets with 8 handles, "Gap around insets" is a per-layout toggle. **Restore project
    defaults** in the builder's side panel puts size, style and gutter back
    to Project settings (one undo step; the layout stays). Blank pages and Add page now
    default to a blank hand-cut page; Layout options opens on Presets.
    **Merged into main 2026-11-26** (Ivón liked it). The Photoshop importer
    now builds polygon frames from each panel's `d` and puts insets in
    their own group with a paper-coloured gap shape (tested 2026-11-26, see
    `importers/M2_RESULTS.md`). Illustrator with hand-cut pages is still
    untested.
  - **Balloons in the importers done 2026-11-26** (local session, tested in
    Photoshop 27.4 and Illustrator 30.2.1): Photoshop gets a Letters group
    (Balloon N = live text over a shape layer; type sizes are scaled by
    dpi/72 because UXP assumes 72 dpi), Illustrator rebuilds each balloon's
    text as one centred point text in the `ps_name` face. Both keep text you
    edited in the app (hidden) when the hub changes that balloon. Hand-cut
    pages and insets checked in Illustrator too.
  - **Drawn pages in the importers done 2026-11-26:** Photoshop places the
    art as an embedded smart object (old art kept hidden on change),
    Illustrator keeps it linked on a locked Art layer and fixes its
    position (it came in 3 mm off). Details in `importers/M2_RESULTS.md`.
  - **Balloons screen polish 2026-11-26** (Ivón's feedback): zoom (Ctrl+wheel
    around the cursor, Ctrl+0 fits, wheel/middle-drag/Space pans) and undo
    (a drag, a stretch of typing or a run of nudges is one step); a dragged
    tail base swings toward the tip when the body moves past it (core:
    `tail_base_point`, also used for the rim handle); thought trails get 2–8
    bubbles by length; the Add balloon split button's arrow no longer turns
    black.
  - **Script to balloons (M7, started 2026-11-26, Ivón's idea):**
    `core/cpb_core/script/` reads a script (.txt/.md/.docx/.odt; PDFs via
    pypdfium2 in the hub) in the layouts seen in real scripts: Writing
    Bubbles' PDFs ("PAGE 1 - PANELS: 3", "CAPTION words"), DragonMaster's
    Google Docs ("Layer 1-2 Panel 1:", "Name:" then the words below, "No
    Bubble", "Starburst Bubble") and Ivón's own Markdown ("## PAGE 1: TITLE",
    "### Panel 1 (...)", "* **SFX (...):** *blubb*"). Every "Label:" is a
    *candidate* speaker: stage notes look the same ("Background: ..."), so
    the hub's Script screen lists them with a first guess (stage words
    unticked) and saves her choice in project.json under "script". Make
    balloons puts each line in its panel in reading order (rtl for manga),
    tail down, skips pages that already have balloons unless told to add.
    SFX are listed, not made into balloons. The script is copied into
    script/ and recopied when the original is newer.
    **Pages from the script (2026-12-06):** `script/pages.py`. The Script
    screen's **Make missing pages** adds a page for each script page with
    none, with the script's panel count, as plain rows on a hand-cut page
    (never random). The Pages board shows each page's script page (panel
    notes on hover) and marks a page ⚠ when its panel count differs from
    the script's. Done-when run: Skullkickers #1 (PDF), 22 pages, 125
    balloons, one PDF export, all from the hub. The run also found PDF
    line-end hyphens (pdfium's U+FFFE) breaking page.svg, and SFX blocks
    of several "(cue)" + sound pairs read as speakers; both fixed, checked
    against all 491 sample scripts.
    **Reader tuned on ~250 published scripts (2026-11-26)** from Ivón's
    E:\comicscripts and E:\Downloaded Comic Scripts: "PAGE ONE PANEL 1",
    "P1/", "1.1", "1)" / "[1]" panels, "PANEL A", balloon numbers ("1 SARA:",
    "JOHNNY 1:"), "DAVE;", running headers/footers and sheet numbers ("Page 3"
    at the foot of each typed sheet vs the story's "PAGE TWO"), outlines
    before the script, "NO DIALOGUE". About 200 of 255 read cleanly; the rest
    are plots, proposals, OCR junk or colon-less all-caps dialogue. Old .doc
    and DRM'd .epub aren't readable: save as .docx/.txt/.pdf.
  - Lettering drawn pages in the hub already works (D7).
  - **Exports screen done 2026-12-06** (local session, `hub/comic_hub/export.py`):
    PNG / one PDF / a PDF per page, trim or bleed, drawn with the Balloons
    screen's own painting code. PDF text is outlines. Qt rounds PDF pages to
    whole points (168 mm became 167.9), so pypdfium2 rewrites the boxes and
    adds a TrimBox.
- **M6 built 2026-12-06** (local session): `importers/krita/` is a new
  plugin, **Comic Hub Import**, beside the 0.13 one (left untouched).
  Tools → Scripts → Import comic page (Comic Hub)… builds the 0.13 frame
  stack (Frame N: Mask, Sketch/Color/Ink with inherit alpha, Borders clone)
  from page.svg, plus Paper, Art, inset gaps, Letters and Guides. **Update
  page from Comic Hub** rebuilds only what changed and never touches paint
  layers; the doc remembers its page in a "comichub" annotation. Installed
  and enabled on this PC. Krita 5.4 pre-alpha quirks: `Shape.remove()`
  crashes, `toSvg()` changes after a reopen, `kritarunner` can't load
  scripts (tests ran in the real window via a temporary plugin). Details in
  `importers/M2_RESULTS.md`.
  - **Open in Photoshop (2026-12-06):** a Pages board button
    (`hub/comic_hub/photoshop.py`) writes a copy of `import_page.psjs` with
    its `HUB_PAGE` line set to the page and runs `Photoshop.exe script`
    (found from the .psjs file association, else Program Files). The script
    then opens/updates `page_NN.psd` beside the page, or builds and saves
    it. Why: File → Open of page.svg rasterizes frames and guides into one
    layer. Checked by Ivón in Photoshop 27.4: the first click builds and
    saves the PSD, the second switches to it and reports it up to date with
    her sketch untouched. (UXP's showAlert always draws a red ✕ icon, even
    for good news.)
  - Next: Ivón paints a real page through the Krita importer; tries the
    Script screen on a real script; M4's test print when she has a printer.

The previous work was done in a cloud session that can't reach this PC's
apps. That's why you're here.

## The M2 test brief (done 2026-11-18, kept for re-testing)

1. Set up the testing MCPs (they're for testing only, not part of the product). Both need Node.js 20+:
   ```
   claude mcp add illustrator-mcp -- npx -y illustrator-mcp-server@latest
   claude mcp add photoshop -- npx -y @alisaitteke/photoshop-mcp
   ```
   - The Photoshop one has a small plugin to load inside Photoshop; follow its README.
   - Turn off its usage analytics, which are on by default.
   - Restart Claude Code afterwards so the tools load.
2. Make a test page (PowerShell, from the repo root):
   ```
   $env:PYTHONPATH="core"; python -m cpb_core build test/page_07.svg --panels 6 --seed 48213
   ```
3. Run each importer on it. Use the MCPs to run them and to inspect the result.
   If an MCP can't run a script file, ask Ivón to run it: Photoshop is
   File → Scripts → Browse, Illustrator is File → Scripts → Other Script.
4. Go through the checklist in `importers/README.md`, then ask Ivón to open the
   saved PSD in Clip Studio Paint and screenshot its Layers panel.
5. Write what you found to `importers/M2_RESULTS.md`:
   - for each app: what worked, what failed, exact error messages;
   - for CSP: whether Border layers arrive as vector or raster, and whether clipping and groups survive.

   Commit it with the fixes you made and push. The cloud session reads that file to plan the next step.

Fix bugs in the importers as you find them. Keep the fixes small and say
what changed in `M2_RESULTS.md`.

## Rules of the codebase

- The core is **standard-library Python only**: no Qt, no Krita, no Adobe imports. Python 3.10 is the minimum.
- Everything is in **millimetres**. page.svg uses mm user units.
- **Ownership rule:** the hub only rewrites SVG elements whose `id` starts
  with `cpb-`. Never delete anything else.
- **Importers never compute geometry.** Each panel carries its final rect
  in `cpb:rect`.
- Run `python -m pytest` before every commit (167 tests at last count; the hub tests need PySide6).
  Golden files regenerate only on purpose: `CPB_UPDATE_GOLDEN=1`.
- Don't touch `comicpagebuilder/` (the 0.13 plugin) until M6.
- Commit messages explain the why. Ivón is learning Python, so code comments
  should explain reasons, not restate the code.

## Working with Ivón

Peer-level, playful, direct; she likes pushback with reasons. Keep chat
messages short. She prefers free or open-source tools.
