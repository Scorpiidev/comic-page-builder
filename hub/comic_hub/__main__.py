import sys

from PySide6.QtWidgets import QApplication

from . import theme
from .icons import mascot
from .main_window import MainWindow
from .winframe import tint_new_windows


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Comic Hub")
    app.setOrganizationName("Antares")
    app.setWindowIcon(mascot(64))
    theme.apply(app)
    tint_new_windows(app)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":  # python -m comic_hub; ComicHub.exe starts from hub/ComicHub.py
    sys.exit(main())
