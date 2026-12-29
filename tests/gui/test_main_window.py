import json

from app.main_window import MainWindow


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
    qtbot.waitUntil(lambda: window.lab_panel.ph_label.text().startswith("pH"), timeout=5000)
    assert "1.00" in window.lab_panel.ph_label.text()
    window.lab_panel.drop_button.click()
    qtbot.waitUntil(lambda: "0.05" in window.lab_panel.added_label.text(), timeout=5000)
    assert "0.05" in window.lab_panel.added_label.text()
    window.close()
