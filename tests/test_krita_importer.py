"""The Krita importer's pure half: page.svg → one small SVG per layer.

The Krita half needs Krita itself; it was tested in Krita 5.4 (see
importers/M2_RESULTS.md, "M6").
"""

import importlib.util
import os
import sys
import xml.etree.ElementTree as ET
from dataclasses import replace

from cpb_core.build import page_manual
from cpb_core.geometry import PageSize
from cpb_core.layouts import knife
from cpb_core.svg import write_page

HERE = os.path.dirname(__file__)
# Loaded by path: the plugin's __init__ imports krita, which only exists inside Krita.
_spec = importlib.util.spec_from_file_location(
    "comichub_page_layers", os.path.join(HERE, "..", "importers", "krita", "comichub_import", "page_layers.py"))
pl = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = pl
_spec.loader.exec_module(pl)

SIZE = PageSize(trim_w=170, trim_h=260, bleed=3, safe=5, margin=8, dpi=300)


def _inset_page():
    layout = knife.add_inset(knife.cut(knife.empty(), (0, 0.5), (1, 0.5)), 0.55, 0.35, 0.35, 0.3)
    return page_manual(4, SIZE, layout)


def test_layers_of_a_hand_cut_page_with_an_inset(tmp_path):
    path = tmp_path / "page_04.svg"
    write_page(_inset_page(), str(path))
    layers = pl.read_page_layers(str(path))
    assert layers.number == 4 and layers.dpi == 300
    assert (layers.canvas_w, layers.canvas_h) == (176, 266)
    assert (layers.px_w, layers.px_h) == (2079, 3142)
    assert [p.inset for p in layers.panels] == [0, 0, 1]   # the inset comes last, on top
    assert list(layers.gaps) == [1]
    assert layers.letters_svg is None and layers.guides_svg
    root = ET.fromstring(layers.panels[0].border_svg)
    # Sized in mm so Krita places it at print size; no hub attributes left over.
    assert root.get("width") == "176mm" and root.get("viewBox") == "0 0 176 266"
    assert "cpb" not in layers.panels[0].border_svg.replace("cpb-panel", "")
    mask = ET.fromstring(layers.panels[0].mask_svg)[0]
    assert mask.get("fill") == "#ffffff" and mask.get("stroke") == "none"
    assert mask.get("d") == root[0].get("d")   # same outline, never recomputed


def test_fingerprints_change_only_where_the_page_changed(tmp_path):
    path = tmp_path / "page_04.svg"
    page = _inset_page()
    write_page(page, str(path))
    layers = pl.read_page_layers(str(path))
    before = layers.fingerprints()
    inset = next(p.index for p in layers.panels if p.inset)   # numbered in reading order
    moved = knife.set_inset_rect(page.layout, 0, 0.5, 0.35, 0.35, 0.3)
    write_page(replace(page_manual(4, SIZE, moved)), str(path))
    after = pl.read_page_layers(str(path)).fingerprints()
    changed = {k for k in after if after[k] != before.get(k)}
    assert changed == {f"panel-{inset}", "gap-1"}


def test_refuses_svgs_the_hub_did_not_write(tmp_path):
    path = tmp_path / "other.svg"
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"/>', encoding="utf-8")
    try:
        pl.read_page_layers(str(path))
    except ValueError as e:
        assert "Comic Hub" in str(e)
    else:
        raise AssertionError("expected ValueError")
