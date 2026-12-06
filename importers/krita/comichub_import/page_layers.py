"""
page.svg → the pieces Krita needs, one small SVG per layer.

No Krita and no Qt in here, so the tests run it with plain Python. The
Krita side (importer.py) only creates layers and feeds them these strings.

Importers never compute geometry: every outline is the hub's own `d`,
copied as it is. This file only regroups elements and wraps each group in
an <svg> sized in mm, which Krita's vector layers read at the right scale.
"""

from __future__ import annotations

import hashlib
import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
CPB = "https://github.com/Scorpiidev/comic-page-builder/ns/1"


def q(ns: str, tag: str) -> str:
    return f"{{{ns}}}{tag}"


@dataclass
class Art:
    path: str            # absolute path of the image
    x: float             # mm, on the canvas
    y: float
    w: float
    h: float
    px_w: int
    px_h: int
    fp: str              # fingerprint: changes when the art or its place changes


@dataclass
class Panel:
    index: int
    inset: int           # 0 for a normal panel, k for the k-th inset
    border_svg: str      # the outline as the hub draws it (stroke, maybe fill)
    mask_svg: str        # the same outline filled white, for the frame's Mask
    fp: str


@dataclass
class PageLayers:
    path: str
    number: int
    canvas_w: float      # mm
    canvas_h: float
    dpi: int
    paper_svg: str
    art: Art | None
    panels: list[Panel] = field(default_factory=list)
    gaps: dict[int, str] = field(default_factory=dict)   # inset k → its paper-coloured gap
    letters_svg: str | None = None                       # None: the page has no balloons
    guides_svg: str | None = None

    @property
    def px_w(self) -> int:
        return mm_to_px(self.canvas_w, self.dpi)

    @property
    def px_h(self) -> int:
        return mm_to_px(self.canvas_h, self.dpi)

    def fingerprints(self) -> dict[str, str]:
        """One hash per hub-owned layer, so an update knows what changed."""
        fps = {"paper": fp(self.paper_svg)}
        if self.art:
            fps["art"] = self.art.fp
        for p in self.panels:
            fps[f"panel-{p.index}"] = p.fp
        for k, svg in self.gaps.items():
            fps[f"gap-{k}"] = fp(svg)
        if self.letters_svg:
            fps["letters"] = fp(self.letters_svg)
        if self.guides_svg:
            fps["guides"] = fp(self.guides_svg)
        return fps


def mm_to_px(mm: float, dpi: int) -> int:
    return max(1, round(mm / 25.4 * dpi))


def fp(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def _num(v: float) -> str:
    return f"{v:.4f}".rstrip("0").rstrip(".")


def _clean(el: ET.Element) -> ET.Element:
    """A copy without the hub's cpb:/inkscape: attributes.

    Krita doesn't need them, and keeping the layer SVG plain SVG means
    nothing in them can trip its parser.
    """
    out = ET.Element(el.tag, {k: v for k, v in el.attrib.items() if not k.startswith("{") or k.startswith(f"{{{XLINK}}}")})
    out.text, out.tail = el.text, el.tail
    for child in el:
        out.append(_clean(child))
    return out


def wrap(elements: list[ET.Element], w: float, h: float) -> str:
    """Elements → a whole <svg> document the size of the canvas, in mm."""
    ET.register_namespace("", SVG)
    ET.register_namespace("xlink", XLINK)
    root = ET.Element(q(SVG, "svg"), {"width": f"{_num(w)}mm", "height": f"{_num(h)}mm",
                                       "viewBox": f"0 0 {_num(w)} {_num(h)}"})
    for el in elements:
        c = _clean(el)
        c.tail = None
        root.append(c)
    return ET.tostring(root, encoding="unicode")


def _layer(root: ET.Element, layer_id: str) -> ET.Element | None:
    for g in root.findall(q(SVG, "g")):
        if g.get("id") == layer_id:
            return g
    return None


def read_page_layers(path: str) -> PageLayers:
    """Read a page.svg written by the hub. Raises ValueError for anything else."""
    path = os.path.abspath(path)
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as e:
        raise ValueError(f"couldn't read {os.path.basename(path)}: {e}") from e
    if root.get(q(CPB, "format")) != "cpb-page":
        raise ValueError(f"{os.path.basename(path)} wasn't made by the Comic Hub")
    try:
        vb = [float(v) for v in root.get("viewBox", "").split()]
        w, h = vb[2], vb[3]
        number = int(root.get(q(CPB, "page"), "0"))
        dpi = int(float(root.get(q(CPB, "dpi"), "300")))
    except (ValueError, IndexError) as e:
        raise ValueError(f"{os.path.basename(path)} has no usable page size") from e

    paper = _layer(root, "cpb-paper")
    paper_svg = wrap(list(paper) if paper is not None else [], w, h)

    art = None
    art_g = _layer(root, "cpb-art")
    image = art_g.find(q(SVG, "image")) if art_g is not None else None
    if image is not None:
        href = image.get(q(XLINK, "href")) or image.get("href") or ""
        art_path = os.path.normpath(os.path.join(os.path.dirname(path), href))
        px = (image.get(q(CPB, "px")) or "0 0").split()
        rect = [float(image.get(k, "0")) for k in ("x", "y", "width", "height")]
        try:
            stamp = str(os.path.getmtime(art_path))
        except OSError:
            stamp = "missing"
        art = Art(art_path, *rect, int(px[0]), int(px[1]),
                  fp(" ".join([art_path, stamp] + [_num(v) for v in rect])))

    panels, gaps = [], {}
    panels_g = _layer(root, "cpb-panels")
    for el in (list(panels_g) if panels_g is not None else []):
        el_id = el.get("id", "")
        if el_id.startswith("cpb-inset-gap-"):
            gaps[int(el_id.rsplit("-", 1)[1])] = wrap([el], w, h)
        elif el_id.startswith("cpb-panel-"):
            index = int(el.get(q(CPB, "index")) or el_id.rsplit("-", 1)[1])
            border = wrap([el], w, h)
            mask_el = ET.Element(q(SVG, "path"), {"d": el.get("d", ""), "fill": "#ffffff", "stroke": "none"})
            panels.append(Panel(index, int(el.get(q(CPB, "inset"), "0")), border, wrap([mask_el], w, h), fp(border)))

    letters = _layer(root, "cpb-letters")
    letters_svg = wrap(list(letters), w, h) if letters is not None and len(letters) else None
    guides = _layer(root, "cpb-guides")
    guides_svg = wrap(list(guides), w, h) if guides is not None and len(guides) else None

    return PageLayers(path, number, w, h, dpi, paper_svg, art, panels, gaps, letters_svg, guides_svg)
