import json

from PySide6.QtGui import QFontDatabase

from app.main_window import MainWindow
from modules.visualization.molecular_view import Atom, Bond, Molecule


class FakeProvider:
    name = "fake"

    def complete(self, messages, temperature=0.2, **kwargs):
        payload = {
            "topic": "acid_base_neutralization",
            "status": "complete",
            "reactants": [],
            "reaction": {"balanced_equation": "HA + B -> salt + water", "net_ionic_equation": "", "type": "neutralization"},
            "products": [],
            "limiting_reactant": "",
            "explanation_fa": "پاسخ آزمایشی",
            "calculation_policy": {"ph_source": "chemistry_engine", "ph_calculated_by_model": False},
            "assumptions": [],
            "warnings": [],
        }
        return json.dumps(payload, ensure_ascii=False)


def test_main_window_starts_and_drop_updates_state(qtbot, tmp_path):
    window = MainWindow(db_path=str(tmp_path / "gui.db"), provider=FakeProvider())
    qtbot.addWidget(window)
    window.show()
    assert "Vazirmatn" in QFontDatabase.families()
    assert hasattr(window.lab_panel.chart, "plot_widget")
    qtbot.waitUntil(lambda: window.lab_panel.ph_label.text().startswith("pH"), timeout=5000)
    assert "1.00" in window.lab_panel.ph_label.text()
    window.lab_panel.drop_button.click()
    qtbot.waitUntil(lambda: "0.05" in window.lab_panel.added_label.text(), timeout=5000)
    assert "0.05" in window.lab_panel.added_label.text()
    window.close()


def test_all_pages_switch_and_molecule_render_state(qtbot, tmp_path):
    window = MainWindow(db_path=str(tmp_path / "gui_pages.db"), provider=FakeProvider())
    qtbot.addWidget(window)
    window.show()
    from app.main_window import PAGES

    assert len(PAGES) == 9
    for index in range(9):
        window.show_page(index)
        assert window.page_stack.currentIndex() == index
    molecule = Molecule(
        title="Demo",
        atoms=[Atom("O", 0.0, 0.0, 0.0, 0), Atom("H", 0.8, 0.3, 0.0, 1), Atom("H", -0.8, 0.3, 0.0, 2)],
        bonds=[Bond(0, 1, 1), Bond(0, 2, 1)],
    )
    window.molecule_panel.set_molecule(molecule, "Demo")
    assert window.molecule_panel.viewer.molecule is molecule
    window.close()
