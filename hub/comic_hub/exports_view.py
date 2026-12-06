"""
The Exports screen: finished pages as PNG or PDF, straight from the hub.

Pages with art (D7) and balloons come out lettered, without Photoshop or
Illustrator. For pages you paint in Photoshop, export from Photoshop: the
hub never sees that art.
"""

from __future__ import annotations

import os

from PySide6.QtCore import QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFormLayout, QFrame, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QProgressDialog, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

from cpb_core.project import Project

from .export import AREAS, FORMATS, ExportOptions, export_pages


class ExportsView(QWidget):
    exported = Signal(list)   # the files written
    status_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project: Project | None = None
        lay = QHBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)

        left = QWidget(); ll = QVBoxLayout(left); ll.setContentsMargins(12, 8, 12, 12)
        head = QHBoxLayout()
        title = QLabel("Pages to export"); title.setObjectName("GroupTitle")
        self.all_btn = QPushButton("All"); self.none_btn = QPushButton("None")
        self.letters_btn = QPushButton("Letters and Done")
        self.letters_btn.setToolTip("Tick the pages whose status is Letters or Done")
        head.addWidget(title); head.addStretch(); head.addWidget(self.letters_btn); head.addWidget(self.all_btn); head.addWidget(self.none_btn)
        self.pages = QListWidget(); self.pages.setFrameShape(QFrame.NoFrame); self.pages.setAlternatingRowColors(True)
        ll.addLayout(head); ll.addWidget(self.pages, 1)
        lay.addWidget(left, 1)

        side = QScrollArea(); side.setWidgetResizable(True); side.setFrameShape(QFrame.NoFrame); side.setFixedWidth(300)
        props = QWidget(); props.setObjectName("DetailsPane"); props.setAttribute(Qt.WA_StyledBackground, True)
        pl = QVBoxLayout(props); pl.setContentsMargins(12, 8, 12, 12)
        side.setWidget(props)
        lay.addWidget(side)

        box = QGroupBox("Export as"); f = QFormLayout(box)
        self.fmt = QComboBox()
        for key, label in FORMATS.items():
            self.fmt.addItem(label, key)
        self.area = QComboBox()
        for key, label in AREAS.items():
            self.area.addItem(label, key)
        self.dpi = QSpinBox(); self.dpi.setRange(72, 1200); self.dpi.setSingleStep(50); self.dpi.setSuffix(" dpi")
        self.name = QLineEdit()
        self.name.setToolTip("The PDF's file name, without .pdf")
        f.addRow("Format:", self.fmt); f.addRow("Area:", self.area); f.addRow("Resolution:", self.dpi)
        f.addRow("File name:", self.name)
        self.note = QLabel(); self.note.setObjectName("Hint"); self.note.setWordWrap(True)
        f.addRow(self.note)
        pl.addWidget(box)

        self.export_btn = QPushButton("Export"); self.export_btn.setProperty("primary", True)
        self.open_btn = QPushButton("Open exports folder")
        pl.addWidget(self.export_btn); pl.addWidget(self.open_btn)
        hint = QLabel("Balloon text goes into PDFs as outlines, so the file looks the same anywhere and "
                      "no font licence is broken. Guides never go in. Pages you paint in Photoshop or "
                      "Illustrator are best exported from there: only art imported into the hub comes along.")
        hint.setObjectName("Hint"); hint.setWordWrap(True)
        pl.addWidget(hint)
        self.result = QLabel(); self.result.setObjectName("Hint"); self.result.setWordWrap(True)
        self.result.setTextInteractionFlags(Qt.TextSelectableByMouse)
        pl.addWidget(self.result)
        pl.addStretch()

        self.all_btn.clicked.connect(lambda: self._tick(lambda e: True))
        self.none_btn.clicked.connect(lambda: self._tick(lambda e: False))
        self.letters_btn.clicked.connect(lambda: self._tick(lambda e: e.status in ("letters", "done")))
        self.fmt.currentIndexChanged.connect(self._update_note)
        self.pages.itemChanged.connect(lambda _: self.status_changed.emit())
        self.export_btn.clicked.connect(self.export)
        self.open_btn.clicked.connect(self.open_folder)
        self._update_note()

    # ---------- state ----------
    def set_project(self, project: Project | None, selected: int | None = None) -> None:
        keep = set(self.chosen()) if project is self.project else {selected} if selected else set()
        self.project = project
        self.pages.blockSignals(True)
        self.pages.clear()
        if project:
            self.dpi.setValue(project.size.dpi if project.size.dpi <= 600 else 600)
            if not self.name.text():
                self.name.setText(project.name)
            for e in project.pages:
                it = QListWidgetItem(f"page_{e.number:02d}    ·    {e.status}")
                it.setData(Qt.UserRole, e.number)
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(Qt.Checked if e.number in keep else Qt.Unchecked)
                self.pages.addItem(it)
        self.pages.blockSignals(False)
        self.status_changed.emit()

    def chosen(self) -> list[int]:
        return [self.pages.item(i).data(Qt.UserRole) for i in range(self.pages.count())
                if self.pages.item(i).checkState() == Qt.Checked]

    def options(self) -> ExportOptions:
        return ExportOptions(fmt=self.fmt.currentData(), area=self.area.currentData(), dpi=self.dpi.value(),
                             name=_safe_name(self.name.text()) or "export")

    def out_dir(self) -> str:
        sub = "exports" if self.project and "exports" in self.project.folders else ""
        return os.path.join(self.project.folder, sub) if self.project else ""

    def status_text(self) -> str:
        n = len(self.chosen())
        return f"{n} page{'s' if n != 1 else ''} ticked · files go to {self.out_dir()}"

    def _tick(self, want) -> None:
        if not self.project:
            return
        status = {e.number: e for e in self.project.pages}
        for i in range(self.pages.count()):
            it = self.pages.item(i)
            it.setCheckState(Qt.Checked if want(status[it.data(Qt.UserRole)]) else Qt.Unchecked)

    def _update_note(self) -> None:
        fmt = self.fmt.currentData()
        self.name.setEnabled(fmt == "pdf")
        self.note.setText({
            "png": "One image per page, page_NN.png. The dpi is stored in the file, so it opens at print size.",
            "pdf": "All ticked pages in one PDF, each at its own size. The resolution only applies to the art.",
            "pdfs": "One PDF per page, page_NN.pdf. The resolution only applies to the art.",
        }[fmt])

    # ---------- actions ----------
    def export(self) -> list[str]:
        if not self.project:
            return []
        numbers = self.chosen()
        if not numbers:
            QMessageBox.information(self, "Nothing ticked", "Tick the pages to export first.")
            return []
        busy = QProgressDialog("Exporting…", "", 0, len(numbers), self)
        busy.setCancelButton(None); busy.setWindowModality(Qt.WindowModal); busy.setMinimumDuration(300)

        def progress(done, total):
            busy.setMaximum(total); busy.setValue(done); QApplication.processEvents()

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            files = export_pages(self.project, numbers, self.out_dir(), self.options(), progress)
        except (ValueError, OSError) as e:
            QMessageBox.warning(self, "Couldn't export", str(e).capitalize() + ".")
            return []
        finally:
            QApplication.restoreOverrideCursor()
            busy.close()
        names = ", ".join(os.path.basename(f) for f in files[:4]) + (" …" if len(files) > 4 else "")
        self.result.setText(f"Wrote {len(files)} file{'s' if len(files) != 1 else ''}: {names}")
        self.exported.emit(files)
        return files

    def open_folder(self) -> None:
        if self.project:
            os.makedirs(self.out_dir(), exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.out_dir()))


def _safe_name(text: str) -> str:
    """A file name Windows accepts: drops \\ / : * ? " < > | and trailing dots or spaces."""
    return "".join(c for c in text.strip() if c not in '\\/:*?"<>|').rstrip(". ")
