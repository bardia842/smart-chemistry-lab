"""In-process protocol tests for the JSON-lines Python engine.

These run on CI without any Qt/GUI stack: the engine handler is exercised
directly against a temporary SQLite database.
"""

import json

import pytest

from engine.engine_main import Engine


@pytest.fixture()
def engine(tmp_path):
    eng = Engine(str(tmp_path / "engine.db"))
    try:
        yield eng
    finally:
        eng.close()


class FakeProvider:
    name = "fake"

    def complete(self, messages, temperature=0.2, **kwargs):
        payload = {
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
            "explanation_fa": "پاسخ آزمایشی موتور",
            "calculation_policy": {"ph_source": "chemistry_engine", "ph_calculated_by_model": False},
            "assumptions": ["محلول ایده‌آل"],
            "warnings": [],
        }
        return json.dumps(payload, ensure_ascii=False)


def test_ping_and_lab_reset(engine):
    ping = engine.handle("ping")
    assert ping["engine"] == "python"
    assert ping["version"]

    result = engine.handle(
        "lab.reset",
        {
            "acid": {"name": "HCl", "concentration": 0.1, "volume_ml": 25.0, "kind": "strong"},
            "base": {"name": "NaOH", "concentration": 0.1, "kind": "strong"},
            "indicator": "universal",
        },
    )
    assert result["state"]["ph"] == pytest.approx(1.0, abs=0.05)
    assert result["curve"]["equivalence_ml"] == pytest.approx(25.0, abs=0.05)
    assert len(result["curve"]["volumes"]) > 10

    after = engine.handle("lab.addBase", {"volume_ml": 25.0})
    assert after["state"]["ph"] == pytest.approx(7.0, abs=0.2)


def test_qa_seed_materials_and_history(engine, tmp_path):
    seeded = engine.handle("qa.seed")
    assert seeded["chemical"]["formula"] == "CH4O"
    assert seeded["chemical"]["molar_mass_g_mol"] == pytest.approx(32.042)

    materials = engine.handle("materials.list")["materials"]
    assert len(materials) == 1
    material = materials[0]
    assert material["name"] == "Methanol"
    assert material["formula"] == "CH4O"
    assert material["molar_mass"] == pytest.approx(32.042)
    assert material["category"] == "solvent"

    history = engine.handle("history.list")["experiments"]
    assert len(history) >= 1
    assert history[0]["context"]["acid_name"]

    out = tmp_path / "materials.json"
    exported = engine.handle("materials.export", {"path": str(out)})
    assert exported["count"] == 1
    rows = json.loads(out.read_text(encoding="utf-8"))
    assert rows[0]["formula"] == "CH4O"

    report_out = tmp_path / "report.json"
    engine.handle("reports.export", {"kind": "json", "path": str(report_out)})
    record = json.loads(report_out.read_text(encoding="utf-8"))
    assert record["experiment"]["equivalence_volume_ml"]


def test_ai_ask_with_fake_provider(tmp_path):
    eng = Engine(str(tmp_path / "ai.db"), provider=FakeProvider())
    try:
        eng.handle(
            "lab.reset",
            {
                "acid": {"name": "HCl", "concentration": 0.1, "volume_ml": 25.0, "kind": "strong"},
                "base": {"name": "NaOH", "concentration": 0.1, "kind": "strong"},
                "indicator": "universal",
            },
        )
        result = eng.handle("ai.ask", {"question": "توضیح بده"})
        assert result["ok"] is True
        assert result["internal_computation"]["ph"] == pytest.approx(1.0, abs=0.05)
        assert "نتیجه محاسبات" in result["markdown"]
        assert "HA + B" in result["markdown"]
    finally:
        eng.close()


def test_unknown_method_raises(engine):
    with pytest.raises(ValueError):
        engine.handle("does.not.exist")
