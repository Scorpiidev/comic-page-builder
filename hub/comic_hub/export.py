"""
Export finished pages as PNG or PDF, without Photoshop or Illustrator.

A page is drawn the way the Balloons screen draws it, so the file looks like
the screen: a drawn page's art, then the panels from page.svg, then the
balloons painted by balloons_view.draw_balloon. Guides never go in.

- PNG: one image per page at the chosen dpi, with the dpi written into the
  file so other apps open it at print size.
- PDF: the panels and balloons stay vector, and the art goes in at its own
  resolution. Balloon text goes in as outlines, not as a font. Some indie
  fonts' licences don't allow embedding, and outlines also look the same
  everywhere.

The trim area is what the reader sees. The bleed area adds the extra edge
that printers ask for.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, replace
from typing import Callable, Iterable, Optional

from PySide6.QtCore import QByteArray, QMarginsF, QRectF, QSizeF, Qt
from PySide6.QtGui import QColor, QImage, QImageReader, QPageLayout, QPageSize, QPainter, QPdfWriter
from PySide6.QtSvg import QSvgRenderer

from cpb_core.model import Page
from cpb_core.project import Project

from .balloons_view import draw_balloon
from .widgets import page_svg

AREAS = {"trim": "Trim (what readers see)", "bleed": "With bleed (for the printer)"}
FORMATS = {"png": "PNG images", "pdf": "PDF, one file", "pdfs": "PDF, one per page"}
MM_PER_INCH = 25.4


@dataclass(frozen=True)
class ExportOptions:
    fmt: str = "pdf"        # a FORMATS key
    area: str = "trim"      # an AREAS key
    dpi: int = 300          # for PNG pages and the art inside PDFs; PDF vectors don't need one
    name: str = "export"    # file name for the one-file PDF, without .pdf


def area_rect(page: Page, area: str) -> QRectF:
    """The part of the canvas to export, in page mm (the canvas includes the bleed)."""
    s = page.size
    if area == "bleed":
        return QRectF(0, 0, s.canvas_w, s.canvas_h)
    return QRectF(s.bleed, s.bleed, s.trim_w, s.trim_h)


def paint_page(p: QPainter, page: Page, folder: str, k: float, area: QRectF) -> None:
    """
    Draw the lettered page with ``area``'s top-left at the painter's origin.

    ``k`` is device pixels per mm. ``folder`` is the page's folder, where its art lives.
    """
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.setClipRect(QRectF(0, 0, area.width() * k, area.height() * k))
    p.translate(-area.x() * k, -area.y() * k)
    s = page.size
    canvas = QRectF(0, 0, s.canvas_w * k, s.canvas_h * k)
    p.fillRect(canvas, QColor("#ffffff"))
    if page.art is not None:
        # Full resolution here: the screen's art cache is shrunk to screen size.
        reader = QImageReader(os.path.join(folder, *page.art.href.split("/")))
        reader.setAutoTransform(True)
        img = reader.read()
        if img.isNull():
            raise ValueError(f"page_{page.number:02d}'s art is missing ({page.art.href})")
        a = page.art.rect
        p.drawImage(QRectF(a.x * k, a.y * k, a.w * k, a.h * k), img)
    # Paper is hidden because it would cover the art. Balloons are left out of
    # the SVG and painted below, the same way the Balloons screen paints them.
    svg = page_svg(replace(page, balloons=()), guides=False, paper=False)
    QSvgRenderer(QByteArray(svg.encode("utf-8"))).render(p, canvas)
    p.scale(k, k)
    for b in page.balloons or ():
        draw_balloon(p, b)
    p.restore()


def export_png(page: Page, folder: str, path: str, area: str, dpi: int) -> None:
    r = area_rect(page, area)
    k = dpi / MM_PER_INCH
    img = QImage(round(r.width() * k), round(r.height() * k), QImage.Format_RGB32)
    img.fill(QColor("#ffffff"))
    dpm = round(dpi / 0.0254)  # PNG stores dots per metre
    img.setDotsPerMeterX(dpm); img.setDotsPerMeterY(dpm)
    p = QPainter(img)
    paint_page(p, page, folder, k, r)
    p.end()
    if not img.save(path, "PNG"):
        raise OSError(f"couldn't write {path}")


def _pdf_layout(r: QRectF) -> QPageLayout:
    size = QPageSize(QSizeF(r.width(), r.height()), QPageSize.Millimeter, "", QPageSize.ExactMatch)
    return QPageLayout(size, QPageLayout.Portrait, QMarginsF(0, 0, 0, 0))


def export_pdf(pages: list[tuple[Page, str]], path: str, area: str, dpi: int, title: str = "") -> None:
    """Pages (each with its folder) into one PDF; each PDF page takes its comic page's own size."""
    writer = QPdfWriter(path)
    writer.setResolution(dpi)
    writer.setTitle(title)
    writer.setCreator("Comic Hub")
    p: Optional[QPainter] = None
    try:
        for i, (page, folder) in enumerate(pages):
            r = area_rect(page, area)
            writer.setPageLayout(_pdf_layout(r))
            if p is None:
                p = QPainter(writer)  # begins the first page with the layout just set
            elif not writer.newPage():
                raise OSError(f"couldn't add page {i + 1} to {path}")
            paint_page(p, page, folder, dpi / MM_PER_INCH, r)
    finally:
        if p is not None:
            p.end()
    _exact_boxes(path, [(page, area) for page, _ in pages])


PT_PER_MM = 72 / MM_PER_INCH


def _exact_boxes(path: str, pages: list[tuple[Page, str]]) -> None:
    """
    Set each PDF page to its exact size, and mark the trim inside a bleed.

    Qt rounds a PDF page to whole points, so 168 mm comes out as 167.9 mm.
    The drawing is the right size, but the page box isn't. pypdfium2 (already
    used to read PDFs) rewrites the boxes. A bleed export also gets a TrimBox,
    which is where print shops look for the cut line. Without pypdfium2 the
    PDF stays as Qt wrote it, which is still usable.
    """
    try:
        import pypdfium2 as pdfium
    except ImportError:
        return
    pdf = pdfium.PdfDocument(path)
    try:
        for i, (page, area) in enumerate(pages):
            pg = pdf[i]
            top = pg.get_mediabox()[3]  # Qt draws from the top edge down, so keep the top where it is
            r = area_rect(page, area)
            w, bottom = r.width() * PT_PER_MM, top - r.height() * PT_PER_MM
            for setter in (pg.set_mediabox, pg.set_cropbox, pg.set_bleedbox):
                setter(0, bottom, w, top)
            b = page.size.bleed * PT_PER_MM if area == "bleed" else 0.0
            pg.set_trimbox(b, bottom + b, w - b, top - b)
        tmp = path + ".tmp"
        pdf.save(tmp)
    finally:
        pdf.close()
    os.replace(tmp, path)


def export_pages(project: Project, numbers: Iterable[int], out_dir: str, opts: ExportOptions,
                 progress: Optional[Callable[[int, int], None]] = None) -> list[str]:
    """Export pages into ``out_dir``. Returns the files written."""
    numbers = list(numbers)
    if not numbers:
        raise ValueError("pick at least one page to export")
    os.makedirs(out_dir, exist_ok=True)
    loaded = [(project.load_page(n), os.path.dirname(project.page_path(n))) for n in numbers]
    written = []
    if opts.fmt == "pdf":
        path = os.path.join(out_dir, f"{opts.name}.pdf")
        export_pdf(loaded, path, opts.area, opts.dpi, title=project.name)
        written.append(path)
        if progress:
            progress(len(loaded), len(loaded))
        return written
    for i, (page, folder) in enumerate(loaded):
        stem = os.path.join(out_dir, f"page_{page.number:02d}")
        if opts.fmt == "png":
            export_png(page, folder, stem + ".png", opts.area, opts.dpi)
            written.append(stem + ".png")
        else:
            export_pdf([(page, folder)], stem + ".pdf", opts.area, opts.dpi, title=f"{project.name} page {page.number}")
            written.append(stem + ".pdf")
        if progress:
            progress(i + 1, len(loaded))
    return written
