"""
Open in Photoshop: hand a page to the Photoshop importer without menus.

Opening page.svg with Photoshop's File > Open flattens it into one pixel
layer, guides and all. The importer (importers/photoshop/import_page.psjs)
builds vector frames and real guides instead, but it lives three menus deep.

So the hub writes a copy of the importer with the page's path filled in
(its HUB_PAGE line) and gives that copy to Photoshop, which runs scripts it
is handed, even when it's already open. The importer then opens and updates
the page's PSD, or builds it and saves it next to the page.
"""

from __future__ import annotations

import glob
import json
import os
import subprocess
import sys
import tempfile

SCRIPT = os.path.join("importers", "photoshop", "import_page.psjs")
HUB_LINE = "const HUB_PAGE = null;"


def importer_path() -> str:
    """The importer script: packed next to ComicHub.exe, or in the repository."""
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, SCRIPT)
    return os.path.join(os.path.dirname(__file__), "..", "..", SCRIPT)


def script_for(svg_path: str, source: str | None = None) -> str:
    """The importer's text with the page filled in. Raises ValueError if the importer has no HUB_PAGE line."""
    if source is None:
        with open(importer_path(), encoding="utf-8") as f:
            source = f.read()
    if source.count(HUB_LINE) != 1:
        raise ValueError("the Photoshop importer has no HUB_PAGE line to fill in")
    # Forward slashes and JSON quoting make a JavaScript string that survives
    # backslashes, quotes and accents in the path.
    path = os.path.abspath(svg_path).replace("\\", "/")
    return source.replace(HUB_LINE, f"const HUB_PAGE = {json.dumps(path, ensure_ascii=False)};")


def find_photoshop() -> str | None:
    """Photoshop.exe: from the .psjs file association, else the newest in Program Files."""
    if sys.platform != "win32":
        return None
    try:
        import winreg
        kind = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, ".psjs")
        command = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, kind + r"\shell\open\command")
        exe = command.split('"')[1] if command.startswith('"') else command.split(" ")[0]
        if os.path.exists(exe):
            return exe
    except (OSError, IndexError):
        pass
    found = []
    for drive in "CDEFG":
        found += glob.glob(f"{drive}:\\Program Files\\Adobe\\Adobe Photoshop *\\Photoshop.exe")
    return sorted(found)[-1] if found else None


def open_in_photoshop(svg_path: str, exe: str | None = None) -> str:
    """Start the importer on ``svg_path`` in Photoshop. Returns the script it ran.

    Raises ValueError with a reason to show when Photoshop isn't found.
    """
    exe = exe or find_photoshop()
    if not exe:
        raise ValueError("couldn't find Photoshop on this PC. You can still import by hand: in Photoshop, "
                         "File > Scripts > Browse… and pick importers\\photoshop\\import_page.psjs")
    folder = os.path.join(tempfile.gettempdir(), "comic_hub")
    os.makedirs(folder, exist_ok=True)
    name = os.path.splitext(os.path.basename(svg_path))[0]
    script = os.path.join(folder, f"import_{name}.psjs")
    with open(script, "w", encoding="utf-8", newline="\n") as f:
        f.write(script_for(svg_path))
    subprocess.Popen([exe, script], close_fds=True)
    return script
