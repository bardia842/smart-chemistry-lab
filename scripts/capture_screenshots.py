import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.styles.theme import apply_theme


class FakeProvider:
    name = "screenshot-fake"

    def complete(self, messages, temperature=0.2, **kwargs):
        return "{}"


def capture(window, app, path: Path):
    window.show()
    app.processEvents()
    app.processEvents()
    path.parent.mkdir(parents=True, exist_ok=True)
    pixmap = window.grab()
    pixmap.save(str(path))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Smart Chemistry Lab")
    font_path = os.environ.get("SCIENTIFIC_LAB_FONT_PATH", "")
    if font_path and Path(font_path).exists():
        QFontDatabase.addApplicationFont(font_path)
    apply_theme(app, "dark")
    db_path = str(Path(tempfile.mkdtemp(prefix="smart-chemistry-lab-")) / "screenshots.db")
    window = MainWindow(db_path=db_path, provider=FakeProvider())
    window.resize(1400, 920)
    dark_path = Path("docs/screenshots/main_window_dark.png")
    light_path = Path("docs/screenshots/main_window_light.png")
    capture(window, app, dark_path)
    apply_theme(app, "light")
    app.processEvents()
    capture(window, app, light_path)
    window.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
