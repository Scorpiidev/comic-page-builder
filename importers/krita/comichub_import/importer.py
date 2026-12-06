"""
Comic Hub → Krita: build a page document from page_NN.svg, and update it later.

The layer stack, bottom to top:

    Paper                   locked
    Art                     drawn pages only: a file layer linked to page_NN_art
    Panels ▸ Panel N        the hub's outlines (clone sources for Borders)
    Comic Frames ▸ Frame N
        Mask                the panel filled white
        Sketch, Color, Ink  paint layers clipped to the Mask (inherit alpha)
        Borders             clone of Panel N, multiply
      Inset gap K           paper ring around the K-th inset, under its frames
    Letters                 the balloons as vector shapes
    Guides                  trim, safe area and crop marks; locked, hide before export

What came from the hub is remembered in a document annotation ("comichub"):
the page.svg path, each hub layer's unique id and a fingerprint of what the
hub drew. **Update page from Comic Hub** compares fingerprints and only
rebuilds what changed. Sketch, Color and Ink are never removed: a panel that
left the page keeps its frame, hidden and renamed.

Krita's Shape.remove() crashes the 5.4 pre-alpha, so changed layers are
rebuilt whole and the old one removed, never edited shape by shape.
"""

from __future__ import annotations

import json
import os

from krita import Extension, Krita
from PyQt5.QtCore import QByteArray, QUuid
from PyQt5.QtWidgets import QFileDialog, QMessageBox

from .page_layers import PageLayers, fp, mm_to_px, read_page_layers

ANNOTATION = "comichub"
SETTINGS = "ComicHubImport"
FRAME_COLORS = [1, 2, 3, 4, 5, 6, 7, 8]   # Krita's colour labels, 0 is "none"


# ---------------------------------------------------------------- memory ----
def load_state(doc) -> dict | None:
    if ANNOTATION not in doc.annotationTypes():
        return None
    try:
        state = json.loads(bytes(doc.annotation(ANNOTATION)).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    return state if state.get("format") == "comichub-krita" else None


def save_state(doc, state: dict) -> None:
    doc.setAnnotation(ANNOTATION, "Comic Hub page this document was built from",
                      QByteArray(json.dumps(state, sort_keys=True).encode("utf-8")))


def node_for(doc, state: dict, key: str):
    """The layer remembered under ``key``, or None if it was deleted."""
    uid = state["nodes"].get(key)
    return doc.nodeByUniqueID(QUuid(uid)) if uid else None


def remember(state: dict, key: str, node) -> None:
    state["nodes"][key] = node.uniqueId().toString()


def put_below(parent, new, node) -> None:
    """Insert ``new`` right under ``node`` (Krita's addChildNode only knows "above")."""
    siblings = parent.childNodes()
    ids = [c.uniqueId() for c in siblings]
    i = ids.index(node.uniqueId()) if node is not None and node.uniqueId() in ids else len(ids)
    if i > 0:
        parent.addChildNode(new, siblings[i - 1])
    else:
        parent.addChildNode(new, None)
        parent.setChildNodes([new] + siblings)


def layer_svg_fp(node) -> str:
    """What a vector layer holds now, to tell later whether it was edited in Krita.

    Built from each shape's kind and bounding box, not from toSvg(): Krita
    writes the SVG differently after a save and reopen, which would make
    every layer look edited. Moving, resizing or retyping a balloon changes
    its box, so that's what counts as an edit.
    """
    try:
        parts = []
        for s in node.shapes():
            bb = s.boundingBox()
            parts.append(f"{s.type()} {bb.x():.1f} {bb.y():.1f} {bb.width():.1f} {bb.height():.1f}")
        return fp("|".join(parts))
    except Exception:
        return ""


# --------------------------------------------------------------- building ----
class _Builder:
    def __init__(self, doc, pl: PageLayers, state: dict):
        self.doc, self.pl, self.state = doc, pl, state

    def vector(self, name: str, svg: str, key: str | None = None, locked: bool = False):
        layer = self.doc.createVectorLayer(name)
        layer.addShapesFromSvg(svg)
        layer.setLocked(locked)
        if key:
            remember(self.state, key, layer)
        return layer

    def art(self):
        a = self.pl.art
        # The art keeps its own resolution. If it isn't the page's, Krita
        # scales it by the two PPIs, which needs the dpi stored in the file.
        art_dpi = a.px_w / (a.w / 25.4) if a.w else self.pl.dpi
        method = "None" if abs(art_dpi - self.pl.dpi) / self.pl.dpi < 0.005 else "ToImagePPI"
        layer = self.doc.createFileLayer("Art", a.path, method, "Bicubic")
        remember(self.state, "art", layer)
        return layer

    def place_art(self, layer) -> None:
        # A file layer starts at the top-left corner; move it to the art's rectangle.
        a = self.pl.art
        layer.move(mm_to_px(a.x, self.pl.dpi), mm_to_px(a.y, self.pl.dpi))
        layer.setLocked(True)

    def frame(self, panel, panel_layer):
        """Frame N: Mask, Sketch, Color, Ink and a Borders clone of Panel N."""
        n = panel.index
        group = self.doc.createGroupLayer(f"Frame {n}")
        group.setColorLabel(FRAME_COLORS[(n - 1) % len(FRAME_COLORS)])
        mask = self.vector("Mask", panel.mask_svg, f"mask-{n}")
        group.addChildNode(mask, None)
        for name in ("Sketch", "Color", "Ink"):
            paint = self.doc.createNode(name, "paintlayer")
            paint.setInheritAlpha(True)       # clipped to the Mask below
            group.addChildNode(paint, None)
        group.addChildNode(self.borders(n, panel_layer), None)
        remember(self.state, f"frame-{n}", group)
        return group

    def borders(self, n: int, panel_layer):
        # Multiply keeps the line on top of the art while white turns clear.
        clone = self.doc.createCloneLayer("Borders", panel_layer)
        clone.setBlendingMode("multiply")
        clone.setLocked(True)
        remember(self.state, f"borders-{n}", clone)
        return clone

    def gap(self, k: int):
        return self.vector(f"Inset gap {k}", self.pl.gaps[k], f"gap-{k}", locked=True)


def import_page(svg_path: str):
    """A new Krita document for the page. Raises ValueError for a page it can't read."""
    pl = read_page_layers(svg_path)
    app = Krita.instance()
    doc = app.createDocument(pl.px_w, pl.px_h, f"page_{pl.number:02d}", "RGBA", "U8", "", float(pl.dpi))
    if doc is None:
        raise ValueError("Krita couldn't create the document")
    root = doc.rootNode()
    krita_default = root.childNodes()       # the blank Background Krita adds
    state = {"format": "comichub-krita", "version": 1, "svg": pl.path, "page": pl.number,
             "px": [pl.px_w, pl.px_h], "nodes": {}, "fp": {}, "krita": {}}
    b = _Builder(doc, pl, state)

    # addChildNode(node, None) puts the node on top, so this goes bottom to top.
    root.addChildNode(b.vector("Paper", pl.paper_svg, "paper", locked=True), None)
    if pl.art:
        art = b.art()
        root.addChildNode(art, None)
        b.place_art(art)
    if pl.panels:
        panels_group = doc.createGroupLayer("Panels")
        remember(state, "panels", panels_group)
        root.addChildNode(panels_group, None)
        frames = doc.createGroupLayer("Comic Frames")
        remember(state, "frames", frames)
        root.addChildNode(frames, None)
        for p in pl.panels:
            layer = b.vector(f"Panel {p.index}", p.border_svg, f"panel-{p.index}")
            panels_group.addChildNode(layer, None)
            if p.inset and f"gap-{p.inset}" not in state["nodes"] and p.inset in pl.gaps:
                frames.addChildNode(b.gap(p.inset), None)
            frames.addChildNode(b.frame(p, layer), None)
    if pl.letters_svg:
        letters = b.vector("Letters", pl.letters_svg, "letters")
        root.addChildNode(letters, None)
    if pl.guides_svg:
        root.addChildNode(b.vector("Guides", pl.guides_svg, "guides", locked=True), None)
    for node in krita_default:
        node.remove()

    state["fp"] = pl.fingerprints()
    if pl.letters_svg:
        state["krita"]["letters"] = layer_svg_fp(node_for(doc, state, "letters"))
    save_state(doc, state)
    doc.setFileName(os.path.splitext(pl.path)[0] + ".kra")
    doc.refreshProjection()
    return doc


def update_document(doc, svg_path: str | None = None) -> list[str]:
    """Bring a document made by import_page up to date with its page.svg.

    Returns what changed, in words. Raises ValueError when the document
    wasn't made from a hub page or the page size changed.
    """
    state = load_state(doc)
    if state is None:
        raise ValueError("this document wasn't made by Import comic page")
    pl = read_page_layers(svg_path or state["svg"])
    if [pl.px_w, pl.px_h] != [doc.width(), doc.height()]:
        raise ValueError(f"the page is now {pl.px_w} × {pl.px_h} px and the document is "
                         f"{doc.width()} × {doc.height()} px. Changing the page size in the hub "
                         "needs a new import")
    new_fp, old_fp = pl.fingerprints(), state["fp"]
    b = _Builder(doc, pl, state)
    root = doc.rootNode()
    done: list[str] = []

    def replace(key: str, name: str, svg: str, locked: bool):
        """Rebuild one hub-owned vector layer in the same place."""
        old = node_for(doc, state, key)
        new = b.vector(name, svg, key, locked)
        if old is not None:
            old.parentNode().addChildNode(new, old)
            old.remove()
        return new, old is not None

    for key, name in (("paper", "Paper"), ("guides", "Guides")):
        svg = pl.paper_svg if key == "paper" else pl.guides_svg
        if svg and new_fp.get(key) != old_fp.get(key):
            new, existed = replace(key, name, svg, locked=True)
            if not existed:
                if key == "guides":
                    root.addChildNode(new, None)
                else:
                    put_below(root, new, root.childNodes()[0])
            done.append(f"{name.lower()} redrawn")

    if pl.art and new_fp.get("art") != old_fp.get("art"):
        old = node_for(doc, state, "art")
        art = b.art()
        if old is not None:
            old.parentNode().addChildNode(art, old)
            old.setVisible(False)
            old.setName("Art (before update)")
        else:
            root.addChildNode(art, node_for(doc, state, "paper"))
        b.place_art(art)
        done.append("art replaced (the old one is kept, hidden)")

    if pl.panels or any(k.startswith("panel-") for k in old_fp):
        done += _update_panels(doc, pl, state, b, new_fp, old_fp)

    if new_fp.get("letters") != old_fp.get("letters"):
        old = node_for(doc, state, "letters")
        edited = old is not None and layer_svg_fp(old) != state["krita"].get("letters")
        new = b.vector("Letters", pl.letters_svg, "letters") if pl.letters_svg else None
        if new is not None:
            if old is not None:
                old.parentNode().addChildNode(new, old)
            else:
                guides = node_for(doc, state, "guides")
                if guides is not None:
                    put_below(root, new, guides)
                else:
                    root.addChildNode(new, None)
            state["krita"]["letters"] = layer_svg_fp(new)
        else:
            state["nodes"].pop("letters", None)
        if old is not None:
            if edited:
                # Text changed in Krita: keep it, the way the PS and AI importers do.
                old.setVisible(False)
                old.setName("Letters (edited in Krita, before update)")
            else:
                old.remove()
        done.append("letters updated" + (" (your edited copy is kept, hidden)" if edited else ""))

    state["fp"] = new_fp
    state["svg"] = pl.path
    save_state(doc, state)
    doc.refreshProjection()
    return done


def _update_panels(doc, pl, state, b, new_fp, old_fp) -> list[str]:
    done = []
    panels_group = node_for(doc, state, "panels")
    frames = node_for(doc, state, "frames")
    if panels_group is None or frames is None:
        root = doc.rootNode()
        if panels_group is None:
            panels_group = doc.createGroupLayer("Panels")
            remember(state, "panels", panels_group)
            root.addChildNode(panels_group, node_for(doc, state, "art") or node_for(doc, state, "paper"))
        if frames is None:
            frames = doc.createGroupLayer("Comic Frames")
            remember(state, "frames", frames)
            root.addChildNode(frames, panels_group)

    # Inset gaps are rebuilt every time: they're cheap, and where they go
    # depends on which frames exist now.
    for key in [k for k in state["nodes"] if k.startswith("gap-")]:
        node = node_for(doc, state, key)
        if node is not None:
            node.remove()
        del state["nodes"][key]

    changed, added = [], []
    wanted = {p.index for p in pl.panels}
    for p in pl.panels:
        n = p.index
        key = f"panel-{n}"
        layer = node_for(doc, state, key)
        frame = node_for(doc, state, f"frame-{n}")
        if layer is not None and frame is not None and new_fp[key] == old_fp.get(key):
            if not frame.visible() and frame.name().endswith("(not on the page)"):
                frame.setVisible(True); frame.setName(f"Frame {n}")
                layer.setVisible(True); layer.setName(f"Panel {n}")
            continue
        new_layer = b.vector(f"Panel {n}", p.border_svg, key)
        if layer is not None:
            layer.parentNode().addChildNode(new_layer, layer)
        else:
            panels_group.addChildNode(new_layer, None)
        if frame is not None:
            # Keep the frame and its paint layers; swap only Mask and Borders.
            for part, make in (("mask", lambda: b.vector("Mask", p.mask_svg, f"mask-{n}")),
                               ("borders", lambda: b.borders(n, new_layer))):
                old_part = node_for(doc, state, f"{part}-{n}")
                new_part = make()
                if old_part is not None:
                    frame.addChildNode(new_part, old_part)
                    old_part.remove()
                elif part == "mask":   # a Mask belongs at the bottom of the frame
                    kids = frame.childNodes()
                    put_below(frame, new_part, kids[0] if kids else None)
                else:
                    frame.addChildNode(new_part, None)
            if not frame.visible():
                frame.setVisible(True); frame.setName(f"Frame {n}")
            changed.append(n)
        else:
            frames.addChildNode(b.frame(p, new_layer), None)
            added.append(n)
        if layer is not None:
            layer.remove()

    gone = []
    for key in [k for k in old_fp if k.startswith("panel-")]:
        n = int(key.split("-")[1])
        if n in wanted:
            continue
        frame, layer = node_for(doc, state, f"frame-{n}"), node_for(doc, state, key)
        for node, name in ((frame, f"Frame {n}"), (layer, f"Panel {n}")):
            if node is not None and node.visible():
                node.setVisible(False)
                node.setName(f"{name} (not on the page)")
        gone.append(n)

    for k in sorted(pl.gaps):
        first = next((p.index for p in pl.panels if p.inset == k), None)
        below = node_for(doc, state, f"frame-{first}") if first else None
        gap = b.gap(k)
        if below is not None:
            put_below(frames, gap, below)
        else:
            frames.addChildNode(gap, None)

    def say(nums, what):
        if nums:
            done.append(f"{what} {', '.join(map(str, nums))}")
    say(changed, "reshaped panel" + ("s" if len(changed) > 1 else ""))
    say(added, "new panel" + ("s" if len(added) > 1 else ""))
    say(gone, "hid panel" + ("s" if len(gone) > 1 else "") + " no longer on the page:")
    return done


# ------------------------------------------------------------------ menu ----
class ComicHubImport(Extension):
    def setup(self):
        pass

    def createActions(self, window):
        a = window.createAction("comichub_import_page", "Import comic page (Comic Hub)…", "tools/scripts")
        a.triggered.connect(self.import_dialog)
        u = window.createAction("comichub_update_page", "Update page from Comic Hub", "tools/scripts")
        u.triggered.connect(self.update_active)

    def _parent(self):
        win = Krita.instance().activeWindow()
        return win.qwindow() if win else None

    def import_dialog(self):
        app = Krita.instance()
        start = app.readSetting(SETTINGS, "last_dir", os.path.expanduser("~"))
        path, _ = QFileDialog.getOpenFileName(self._parent(), "Import comic page", start,
                                              "Comic Hub pages (page_*.svg);;SVG (*.svg)")
        if not path:
            return
        app.writeSetting(SETTINGS, "last_dir", os.path.dirname(os.path.dirname(path)))
        kra = os.path.splitext(path)[0] + ".kra"
        if os.path.exists(kra):
            # Never build a second document over the page you already paint in.
            ask = QMessageBox.question(
                self._parent(), "Page already in Krita",
                f"{os.path.basename(kra)} already exists next to this page.\n\n"
                "Open it and update it from the hub instead? Your paint layers stay as they are.",
                QMessageBox.Open | QMessageBox.Cancel)
            if ask == QMessageBox.Open:
                doc = app.openDocument(kra)
                if doc is not None:
                    app.activeWindow().addView(doc)
                    self._update(doc, path)
            return
        try:
            doc = import_page(path)
        except ValueError as e:
            QMessageBox.warning(self._parent(), "Couldn't import the page", str(e).capitalize() + ".")
            return
        app.activeWindow().addView(doc)

    def update_active(self):
        doc = Krita.instance().activeDocument()
        if doc is None or load_state(doc) is None:
            QMessageBox.information(self._parent(), "Update page from Comic Hub",
                                    "Open a page you imported with Import comic page (Comic Hub) first.")
            return
        if doc.modified():
            ask = QMessageBox.question(
                self._parent(), "Update page from Comic Hub",
                "This rebuilds the hub's layers (panels, masks, borders, letters, guides). Sketch, Color "
                "and Ink stay as they are. Undo may take several steps, so saving first is a good idea.\n\n"
                "Update now?", QMessageBox.Yes | QMessageBox.Cancel)
            if ask != QMessageBox.Yes:
                return
        self._update(doc)

    def _update(self, doc, path: str | None = None):
        try:
            done = update_document(doc, path)
        except ValueError as e:
            QMessageBox.warning(self._parent(), "Couldn't update the page", str(e).capitalize() + ".")
            return
        msg = "Already up to date." if not done else "Updated: " + "; ".join(done) + "."
        view = Krita.instance().activeWindow().activeView()
        if view is not None:
            view.showFloatingMessage(msg, Krita.instance().icon("dialog-information"), 4000, 1)


def setup():
    Krita.instance().addExtension(ComicHubImport(Krita.instance()))
