# Importers

Scripts that turn a hub `page.svg` into native layers in each app. They only
read the file; they never compute geometry (every panel carries its final
rectangle in `cpb:rect`, and a hand-cut panel also its outline in `d`).

Make a test page first, from the repository root:

```
PYTHONPATH=core python -m cpb_core build test/page_07.svg --panels 6 --seed 48213
```

(On Windows PowerShell: `$env:PYTHONPATH="core"; python -m cpb_core build test/page_07.svg --panels 6 --seed 48213`.)

## Photoshop (2023 or newer, written for 27.4)

**From the hub:** select a page on the Pages board and click **Open in
Photoshop**. The hub hands Photoshop a copy of this script with the page
filled in (its `HUB_PAGE` line), so there's no file picker: the first time it
builds the page and saves it as `page_07.psd` beside `page_07.svg`; after
that it opens that PSD (or switches to it) and updates it. Photoshop may ask
once whether to allow the script. Opening page.svg with File → Open instead
flattens everything, guides included, into one pixel layer.

**By hand:**

1. **File → Scripts → Browse…** and choose `photoshop/import_page.psjs`.
2. Pick `page_07.svg`.

You get a new document at the page's real size and resolution: a
**Comic Frames** group with one **Frame N** group per panel, guides at the
trim and safe area, and a white Background.

Inside each frame: **Border N** (shape layer, editable stroke), **Ink**,
**Color** and **Sketch** (clipped to the mask), and **Mask N** (white panel
shape).

Drawn pages bring their image in as **Art** under everything: an embedded
smart object in Photoshop, a linked image on a locked layer in Illustrator.

Balloons go in a **Letters** group on top: one **Balloon N** group each,
with live text (the preset's font, size and leading, centred, the hub's line
breaks) over a shape layer.

Hand-cut panels (slanted cuts, rounded corners) come in as real polygon shape
layers, editable with the Direct Selection tool. Each inset gets an
**Inset N** group above the other frames: its frames, and under them an
**Inset gap** shape, the paper-coloured band that keeps the panels behind
from touching it.

### Updating a page you've already drawn on

Change the layout in the hub and write `page.svg` again. Then, with the PSD
active, run the script again and pick the same file. It:
- moves and redraws the **Border** and **Mask** layers;
- adds frames for new panels;
- hides frames whose panel is gone (it never deletes them);
- leaves Sketch, Color, Ink and any layers of your own alone.

One Ctrl+Z undoes the whole update.

Limits:
- It only updates a PSD that this script made for the same page number.
  Anything else gets a new document, including PSDs made before re-import
  existed.
- If the page size changed, it refuses and changes nothing.
- Frames follow panel **numbers**. If the new layout renumbers the panels,
  Frame 4's art stays in Frame 4, wherever panel 4 ends up.

## Illustrator (written for 30.2)

1. **File → Scripts → Other Script…** and choose `illustrator/import_page.jsx`.
2. Pick `page_07.svg`.

The page opens with layers **Guides** (locked, non-printing), **Letters**,
**Panels** (named Panel 1, Panel 2…) and **Paper** (locked).

**Save it as an .ai file** (File → Save As) before you letter. The document
still is `page.svg`, and a plain Save would write Illustrator's SVG over the
hub's file.

### Updating a page you've already lettered

Write `page.svg` again from the hub. Then, with the `.ai` active, run the
script again and pick the same file. It:
- redraws the panels, guides and paper that changed;
- adds new panels;
- hides panels that left the layout (it never deletes them);
- leaves your lettering and your own items alone.

Names, locks and clip groups you made with a panel are kept.

Illustrator can't undo a script in one step (Ctrl+Z goes back one change at a
time), so **save before updating**: File → Revert is then the way back. The
script asks first if there are unsaved changes.

As in Photoshop, it only updates a document it made for the same page number,
and it refuses a page whose size changed.

## Krita (tested with 5.4.0-prealpha)

A Python plugin in `importers/krita/`. It sits beside the 0.13 Comic Page
Builder plugin rather than replacing it, so the old one keeps working.

**Install:** close Krita, double-click `importers\krita\install_krita_plugin.bat`,
then (first time only) Settings → Configure Krita → Python Plugin Manager →
tick **Comic Hub Import** and restart Krita. Run the .bat again after pulling
a new version.

**Import:** Tools → Scripts → **Import comic page (Comic Hub)…**, pick a
`page_NN.svg`. You get a new document at the page's size and dpi:

```
Guides                 trim, safe area, crop marks (locked; hide before exporting)
Letters                the balloons, as vector shapes with real text
Comic Frames
  Frame N              colour-labelled
    Borders            clone of Panel N, multiply (locked)
    Ink, Color, Sketch paint layers, clipped to the Mask (inherit alpha)
    Mask               the panel filled white
  Inset gap K          paper ring around an inset, under its frames
Panels ▸ Panel N       the hub's outlines (the Borders clones follow them)
Art                    drawn pages only: file layer linked to page_NN_art.*
Paper                  locked
```

It's the 0.13 frame structure, so painting works the way it did. The
document is named `page_NN.kra` next to the page; Ctrl+S saves it there. If
that .kra already exists, the importer offers to open and update it instead
of making a second one.

### Updating a page you've already painted

Change the page in the hub, then in Krita, with the page open: Tools →
Scripts → **Update page from Comic Hub**. The document remembers its
page.svg (in a document annotation saved inside the .kra).

- Only what changed is rebuilt: a reshaped panel gets a new Panel N, Mask
  and Borders. **Sketch, Color and Ink are never touched**, so your paint is
  clipped to the new shape.
- A panel that left the page keeps its frame, hidden and named
  "Frame N (not on the page)". It comes back if the panel does.
- Letters you moved or retyped in Krita are kept, hidden, as
  "Letters (edited in Krita, before update)" next to the hub's new ones.
- A page whose size changed is refused: that needs a new import.
- Krita's Undo can take several steps for one update, so save first.

Panels are matched by number. If the hub renumbers them (say you delete
panel 2), Frame 3's paint now sits in what used to be panel 4's shape: move
it, or keep panel numbers stable while you're painting.

## Clip Studio Paint (tested with EX)

CSP has no scripting, so a page arrives in two steps:

1. Import the page into Photoshop (above) and save the PSD. Open the PSD in
   CSP: the Frame folders, the names and the clipping come through, but the
   Border layers arrive as raster.
2. For editable vector borders, write a borders-only SVG:

   ```
   PYTHONPATH=core python -m cpb_core borders test/page_07.svg
   ```

   That writes `test/page_07_borders.svg`. In CSP, select **Comic Frames**,
   then **File → Import → Vector…** and pick that file. You get one vector
   layer, `page_07_borders`, sitting exactly on the frames. Delete the raster
   **Border N** layers afterwards.

Why a separate file: CSP's vector import puts everything in a file on one
layer, so importing `page.svg` itself would bring the guides and paper along.

## M2 test: what to check and report back

Done on 2026-11-18. The results, with the fixes they led to, are in
[M2_RESULTS.md](M2_RESULTS.md). The checklist stays here for re-testing after
importer changes.

This milestone exists to find out what actually works. For each app, note:

**Photoshop**
- [ ] The script ran. If not, copy the error message.
- [ ] Document size and resolution match what the alert says.
- [ ] Border layers are real **shape layers**: double-click the stroke, can you change its width and colour?
- [ ] Painting on Sketch / Ink / Color stays inside the panel.
- [ ] Frame 1 is at the top, and the frames are in reading order.
- [ ] Guides sit on the trim and safe area.
- [ ] Save as PSD.
- [ ] Re-import: paint in a frame, rebuild the page with another seed, and run
      the script again with the PSD active. The frames move, the art keeps its
      pixels and clipping, and one Ctrl+Z undoes it.
- [ ] Re-import with the same file again: "Nothing changed".

**Illustrator**
- [ ] The script ran. Any "Couldn't find…" lines in the alert?
- [ ] Four layers, in the order Guides, Letters, Panels, Paper.
- [ ] Panels are editable paths with the right stroke.
- [ ] Guides don't print (File → Print preview).
- [ ] Re-import: letter something, save as .ai, rebuild the page with another
      seed, and run the script again. The panels move; the lettering, names,
      locks and clip groups stay.
- [ ] Re-import with the same file again: "Nothing changed".

**Clip Studio Paint (4.0.3)**: open the PSD you saved from Photoshop.
- [ ] Are the groups and the Frame N names kept?
- [ ] Do Border layers come in as **vector** layers or as raster?
- [ ] Is the clipping (Sketch / Ink / Color clipped to the mask) kept?

Screenshots of the Layers panel in each app are the most useful thing to send.
