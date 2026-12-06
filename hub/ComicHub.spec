# PyInstaller recipe for ComicHub.exe. Build with hub\build_exe.bat
# (or: pyinstaller hub/ComicHub.spec from the repo root).
# It makes a folder, dist/ComicHub, with ComicHub.exe inside: a folder
# starts faster than a single-file exe and antivirus tools trust it more.
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))

a = Analysis(
    [os.path.join(ROOT, "hub", "ComicHub.py")],
    pathex=[os.path.join(ROOT, "core"), os.path.join(ROOT, "hub")],
    datas=[
        (os.path.join(ROOT, "hub", "comic_hub", "assets"), os.path.join("comic_hub", "assets")),
        (os.path.join(ROOT, "comicpagebuilder", "resources", "layouts", "*.json"), "layouts"),
        # Open in Photoshop hands this script to Photoshop (comic_hub/photoshop.py).
        (os.path.join(ROOT, "importers", "photoshop", "import_page.psjs"), os.path.join("importers", "photoshop")),
    ],
    # The hub only uses Widgets, Gui, Svg and the PDF writer; leaving the
    # rest out keeps the folder smaller.
    excludes=["tkinter", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtWebEngineCore"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="ComicHub",
    console=False,  # no black terminal window behind the app
    icon=os.path.join(ROOT, "hub", "comic_hub", "assets", "comic_hub.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="ComicHub")
