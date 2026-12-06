"""
The script and the project's pages, side by side (M7).

Script page N belongs to project page N + first_page - 1 (the Script
screen's "Script page 1 is: page …"). From that link:

- ``make_pages`` adds a page for every script page that has none yet, with
  as many panels as the script asks for, so a whole chapter can be set up in
  one go instead of page by page;
- ``check_page`` says where a page and its script page disagree (the script
  wants 5 panels, the page has 4), because Make balloons puts each line in
  its panel by number.

New pages get a plain layout of rows, made as a hand-cut page: it's a
starting point to recut with the knife, not a design. Random layouts are
never the default (Ivón's call, 2026-11-25).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Optional

from ..layouts.cells import Cell
from .reader import Script, ScriptPage

LAYOUTS = {"rows": "Rows, one per beat", "blank": "One blank panel to cut"}


def rows_cells(panels: int) -> list[Cell]:
    """``panels`` panels in plain rows: up to 3 stacked full width, then two to a row.

    More than eight panels go three to a row so a row never gets too thin.
    Extra panels fill the top rows first, the way most pages are read.
    """
    n = max(1, panels)
    if n <= 3:
        counts = [1] * n
    else:
        rows = min(math.ceil(n / 2), 4)
        base, extra = divmod(n, rows)
        counts = [base + (1 if i < extra else 0) for i in range(rows)]
    cells, h = [], 1.0 / len(counts)
    for r, count in enumerate(counts):
        w = 1.0 / count
        cells.extend(Cell(c * w, r * h, w, h) for c in range(count))
    return cells


def rows_layout(panels: int) -> dict:
    """The rows as a cut tree, so the builder's knife and merge work on them."""
    from ..layouts.knife import empty, from_cells
    return from_cells(rows_cells(panels)) or empty()


def script_page_for(script: Script, page_number: int, first_page: int = 1) -> Optional[ScriptPage]:
    return script.page(page_number - first_page + 1)


def page_panels(page) -> int:
    """How many panels a page has (0 for a drawn page)."""
    return 0 if page.is_art else len(page.panels())


def check_page(script_page: Optional[ScriptPage], page) -> list[str]:
    """Where the page and its script page disagree, in words. Empty when they agree."""
    if script_page is None or page.is_art:
        return []
    want, have = len(script_page.panels), page_panels(page)
    if want and want != have:
        return [f"the script has {want} panel{'s' if want != 1 else ''}, the page has {have}"]
    return []


@dataclass
class MadePages:
    pages: list[int] = field(default_factory=list)      # project pages added
    existing: list[int] = field(default_factory=list)   # script pages that already had one


def make_pages(project, script: Script, *, first_page: int = 1, layout: str = "rows", status: str = "thumbs",
               progress: Optional[Callable[[int, int], None]] = None) -> MadePages:
    """Add a project page for each script page that has none. Existing pages are never touched."""
    from ..build import page_manual
    if layout not in LAYOUTS:
        raise ValueError(f"layout must be one of: {', '.join(LAYOUTS)}")
    have = {e.number for e in project.pages}
    todo, out = [], MadePages()
    for sp in script.pages:
        target = sp.number + first_page - 1
        if target < 1:
            continue
        if target in have:
            out.existing.append(target)
        else:
            todo.append((target, sp))
    for i, (target, sp) in enumerate(todo, 1):
        recipe = rows_layout(len(sp.panels)) if layout == "rows" else None
        page = page_manual(target, project.size, recipe, gutter=project.gutter, reading=project.reading,
                           style=project.style)
        project.save_page(page, status)
        out.pages.append(target)
        if progress:
            progress(i, len(todo))
    return out
