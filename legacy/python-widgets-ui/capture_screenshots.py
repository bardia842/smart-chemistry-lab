import faulthandler
import os
import sys
import tempfile
import time
from pathlib import Path

faulthandler.enable()

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint
from PySide6.QtGui import QFontDatabase, QPainter
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.styles.theme import apply_theme
from app.widgets import animations as animations_module
from modules.chemical_database.models import Chemical
from modules.visualization.molecular_view import Atom, Bond, Molecule


class FakeProvider:
    name = "screenshot-fake"

    def complete(self, messages, temperature=0.2, **kwargs):
        return "{}"


def demo_molecule() -> Molecule:
    atoms = [
        Atom("C", -1.25, 0.0, 0.0, 0),
        Atom("C", -0.10, 0.45, 0.0, 1),
        Atom("O", 1.05, -0.35, 0.0, 2),
        Atom("H", -1.80, -0.75, 0.35, 3),
        Atom("H", -1.55, 0.80, -0.35, 4),
        Atom("H", -0.95, 0.65, 0.85, 5),
        Atom("H", -0.25, 1.50, -0.35, 6),
        Atom("H", 1.35, -1.25, 0.40, 7),
        Atom("H", 1.55, 0.30, -0.60, 8),
    ]
    bonds = [
        Bond(0, 1, 1), Bond(1, 2, 1), Bond(0, 3, 1), Bond(0, 4, 1),
        Bond(0, 5, 1), Bond(1, 6, 1), Bond(2, 7, 1), Bond(2, 8, 1),
    ]
    return Molecule(title="Ethanol — demo preview", atoms=atoms, bonds=bonds)


def demo_chemical() -> Chemical:
    return Chemical(
        cid=887,
        name="Methanol",
        molecular_formula="CH4O",
        molecular_weight=32.042,
        iupac_name="methanol",
        canonical_smiles="CO",
        isomeric_smiles="CO",
        inchi_key="OKKJLVSBKKSRGO-UHFFFAOYSA-N",
        exact_mass=32.0262,
        monoisotopic_mass=32.0262,
        tpsa=20.2,
        cas_number="67-56-1",
        synonyms=["Methanol", "methyl alcohol", "67-56-1"],
        source="PubChem",
        confidence="verified",
        safety={"hazards": ["Flammable liquid and vapor", "Toxic if swallowed"], "ghs": [], "available": True},
    )


def seed_preview_state(window: MainWindow):
    chem = demo_chemical()
    window.pubchem_panel.set_results([chem])
    window.pubchem_panel.set_safety(chem.safety)
    try:
        added = window.controller.add_material_from_chemical(chem, category="solvent")
        loaded = window.controller.db.get_material(added.id) if added.id else None
        print(
            "[capture] seeded material:",
            vars(added),
            "| loaded:",
            vars(loaded) if loaded else None,
            flush=True,
        )
    except Exception as exc:
        print(f"[capture] seed material failed: {exc!r}", flush=True)
    window.refresh_materials()
    try:
        window.controller.save_experiment("آزمایش نمایشی پیش‌نمایش")
    except Exception:
        pass
    window.molecule_panel.set_molecule(
        demo_molecule(), "مولکول نمایشی — پیش‌نمایش رابط کاربری",
        formula="CH4O", cid=887,
    )
    window.ai_panel.append_user("واکنش را با معادله موازنه‌شده توضیح بده")
    window.ai_panel.append_result(
        {
            "ok": True,
            "parsed": {
                "topic": "acid_base_neutralization",
                "status": "complete",
                "reactants": ["HA", "B"],
                "reaction": {
                    "balanced_equation": "HA + B -> salt + water",
                    "net_ionic_equation": "H+ + OH- -> H2O",
                    "type": "neutralization",
                },
                "products": ["salt", "water"],
                "limiting_reactant": "HA",
                "explanation_fa": "این پاسخ نمایشی فقط برای بررسی چیدمان صفحه دستیار در اسکرین‌شات است.",
                "calculation_policy": {"ph_source": "chemistry_engine", "ph_calculated_by_model": False},
                "assumptions": ["محلول ایده‌آل در 25 درجه سلسیوس"],
                "warnings": [],
            },
            "internal_computation": {"ph": 1.0, "source": "chemistry_engine"},
            "validation": {"ok": True, "errors": []},
        }
    )


def _image_has_content(image) -> bool:
    if image.isNull() or image.width() <= 0 or image.height() <= 0:
        return False
    colors = set()
    step_x = max(1, image.width() // 24)
    step_y = max(1, image.height() // 24)
    for y in range(0, image.height(), step_y):
        for x in range(0, image.width(), step_x):
            color = image.pixelColor(x, y)
            colors.add((color.red(), color.green(), color.blue()))
            if len(colors) > 6:
                return True
    return len(colors) > 2


def _render_scene_offscreen_gl(scene):
    """Render the OpenGL lab scene into a QImage via an offscreen surface.

    The Qt offscreen platform on the Windows runner cannot create a context
    for QOpenGLWidget itself (initializeGL is never called), so the capture
    script creates its own QOffscreenSurface/QOpenGLContext, initializes the
    scene there, draws one frame into a framebuffer object and returns the
    image. The scene's GL state is reset afterwards so normal widget painting
    (the painter fallback) keeps working for the remaining captures.
    """
    from PySide6.QtGui import QOffscreenSurface, QOpenGLContext, QSurfaceFormat
    from PySide6.QtOpenGL import QOpenGLFramebufferObject

    fmt = QSurfaceFormat()
    fmt.setVersion(3, 3)
    fmt.setProfile(QSurfaceFormat.CoreProfile)
    fmt.setDepthBufferSize(24)
    surface = QOffscreenSurface()
    surface.setFormat(fmt)
    surface.create()
    if not surface.isValid():
        raise RuntimeError("offscreen surface is invalid")
    context = QOpenGLContext()
    context.setFormat(fmt)
    if not context.create():
        raise RuntimeError("offscreen OpenGL context creation failed")
    if not context.makeCurrent(surface):
        raise RuntimeError("could not make offscreen OpenGL context current")
    try:
        scene.initializeGL()
        if not getattr(scene, "_prepared", False):
            raise RuntimeError(getattr(scene, "_gl_error", "") or "scene GL not prepared")
        width = max(1, scene.width())
        height = max(1, scene.height())
        fbo = QOpenGLFramebufferObject(width, height, QOpenGLFramebufferObject.CombinedDepthStencil)
        if not fbo.isValid():
            raise RuntimeError("framebuffer object is invalid")
        fbo.bind()
        scene.paintGL()
        image = fbo.toImage()
        fbo.release()
        return image
    finally:
        try:
            context.doneCurrent()
        finally:
            scene._prepared = False
            scene._program = None
            scene._meshes = {}


def shoot(window: MainWindow, app, page_index: int, path: Path, size=(1600, 900), dark=True):
    apply_theme(app, "dark" if dark else "light")
    window.lab_panel.set_theme_mode(dark)
    window.resize(*size)
    window.show_page(page_index, announce=False)
    window.show()
    window.raise_()
    try:
        # On the real Windows platform the window manager clamps a visible
        # window to the runner's screen; forcing the geometry keeps the
        # requested capture size (grab() renders the full widget rect).
        window.setGeometry(-80, -80, size[0], size[1])
    except Exception:
        pass
    for _ in range(5):
        app.processEvents()
    window.lab_panel.scene.update()
    for _ in range(3):
        app.processEvents()
    time.sleep(0.7 if sys.platform.startswith("win") else 0.1)
    for _ in range(3):
        app.processEvents()
    path.parent.mkdir(parents=True, exist_ok=True)
    pixmap = window.grab()
    scene = window.lab_panel.scene
    print(
        "[capture] platform="
        f"{os.environ.get('QT_QPA_PLATFORM')} scene_prepared={getattr(scene, '_prepared', None)} "
        f"gl_error={getattr(scene, '_gl_error', '')!r} window_size={window.width()}x{window.height()} "
        f"scene_size={scene.width()}x{scene.height()}",
        flush=True,
    )
    if page_index == 1:
        origin = scene.mapTo(window, QPoint(0, 0))
        composited = False
        for attempt in range(3):
            try:
                scene.update()
                for _ in range(3):
                    app.processEvents()
                framebuffer = scene.grabFramebuffer()
                has_content = _image_has_content(framebuffer) if not framebuffer.isNull() else False
                print(
                    f"[capture] framebuffer attempt={attempt} null={framebuffer.isNull()} "
                    f"has_content={has_content} prepared={getattr(scene, '_prepared', None)} "
                    f"size={framebuffer.width()}x{framebuffer.height()}",
                    flush=True,
                )
                if getattr(scene, "_prepared", False) and has_content:
                    painter = QPainter(pixmap)
                    painter.drawImage(origin, framebuffer)
                    painter.translate(origin)
                    scene._draw_overlay(painter)
                    painter.end()
                    composited = True
                    break
            except Exception as exc:
                print(f"[capture] framebuffer composite skipped: {type(exc).__name__}: {exc}", flush=True)
                break
        if not composited:
            try:
                painter = QPainter(pixmap)
                painter.translate(origin)
                scene._draw_fallback(painter)
                scene._draw_overlay(painter)
                painter.end()
                print(
                    "[capture] used painter fallback for lab scene "
                    "(GL framebuffer unavailable in this runner)",
                    flush=True,
                )
            except Exception as exc:
                print(f"fallback composite skipped: {exc}", flush=True)
    pixmap.save(str(path))
    print(f"saved {path} ({pixmap.width()}x{pixmap.height()})")


def main():
    print(f"[capture] starting platform_env={os.environ.get('QT_QPA_PLATFORM')!r}", flush=True)
    app = QApplication(sys.argv)
    try:
        print(f"[capture] QApplication created platform={app.platformName()!r}", flush=True)
    except Exception:
        pass
    app.setApplicationName("Smart Chemistry Lab")
    animations_module.set_enabled(False)
    apply_theme(app, "dark")
    families = QFontDatabase.families()
    if "Vazirmatn" not in families:
        raise RuntimeError(f"Bundled Vazirmatn font was not registered. Families: {sorted(families)[:20]}")
    db_path = str(Path(tempfile.mkdtemp(prefix="smart-chemistry-lab-")) / "screenshots.db")
    window = MainWindow(db_path=db_path, provider=FakeProvider())
    seed_preview_state(window)
    out = Path("docs/screenshots")
    shoot(window, app, 0, out / "dashboard_dark.png", dark=True)
    shoot(window, app, 1, out / "main_window_dark.png", dark=True)
    shoot(window, app, 2, out / "pubchem_dark.png", dark=True)
    shoot(window, app, 3, out / "materials_dark.png", dark=True)
    shoot(window, app, 4, out / "molecule_dark.png", dark=True)
    shoot(window, app, 5, out / "ai_dark.png", dark=True)
    shoot(window, app, 6, out / "history_dark.png", dark=True)
    shoot(window, app, 7, out / "reports_dark.png", dark=True)
    shoot(window, app, 8, out / "settings_dark.png", dark=True)
    shoot(window, app, 1, out / "lab_1280x720.png", size=(1280, 720), dark=True)
    shoot(window, app, 1, out / "main_window_light.png", dark=False)
    shoot(window, app, 0, out / "dashboard_light.png", dark=False)
    window.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
