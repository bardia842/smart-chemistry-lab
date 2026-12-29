import pytest

from modules.virtual_lab.simulation import AcidSpec, BaseSpec, LabSimulation, indicator_color


def make_simulation():
    acid = AcidSpec(name="strong acid", concentration_mol_l=0.1, volume_ml=25.0, kind="strong")
    base = BaseSpec(name="strong base", concentration_mol_l=0.1, kind="strong")
    return LabSimulation(acid, base, indicator="phenolphthalein")


def test_strong_acid_strong_base_reaches_neutral_at_equivalence():
    sim = make_simulation()
    state = sim.add_to_equivalence()
    assert state["added_ml"] == pytest.approx(25.0)
    assert state["ph"] == pytest.approx(7.0, abs=0.05)
    assert state["indicator_color"] == "#f1f3f5"
    excess_state = sim.add_base(1.0)
    assert excess_state["ph"] > 8.2
    assert excess_state["indicator_color"] == "#f783ac"


def test_simulation_records_measurements_and_updates_burette():
    sim = make_simulation()
    initial = sim.state()
    assert initial["ph"] == pytest.approx(1.0, abs=0.05)
    state = sim.add_drops(2, 0.05)
    assert state["added_ml"] == pytest.approx(0.10)
    assert state["burette_remaining_ml"] < initial["burette_remaining_ml"]
    assert sim.measurements[-1]["volume_ml"] == pytest.approx(0.10)


def test_curve_is_monotonic_for_strong_acid_titration():
    sim = make_simulation()
    curve = sim.curve(points=80)
    ph_values = curve["ph"]
    assert all(ph_values[i] <= ph_values[i + 1] + 1e-9 for i in range(len(ph_values) - 1))
    assert curve["equivalence_ml"] == pytest.approx(25.0)


def test_weak_acid_requires_ka():
    with pytest.raises(ValueError):
        LabSimulation(
            AcidSpec(concentration_mol_l=0.1, volume_ml=25.0, kind="weak", kas=[]),
            BaseSpec(concentration_mol_l=0.1, kind="strong"),
        )


def test_indicator_colors_change_with_ph():
    assert indicator_color(5.0, "phenolphthalein") == "#f1f3f5"
    assert indicator_color(10.0, "phenolphthalein") == "#f783ac"
    assert indicator_color(2.0, "methyl_orange") == "#e03131"
    assert indicator_color(12.0, "bromothymol_blue") == "#1971c2"
