"""The entry point PyInstaller packs into ComicHub.exe (see build_exe.bat)."""

import sys

from comic_hub.__main__ import main

sys.exit(main())
