import pytest

from modules.chemistry_engine.constants import H2SO4_KA1
from modules.virtual_lab.simulation import AcidSpec, BaseSpec, LabSimulation


def test_diprotic_acid_equivalence_volume_uses_two_protons():
    acid = AcidSpec(
        name="diprotic acid",
        concentration_mol_l=0.05,
        volume_ml=25.0,
        kind="polyprotic",
        kas=[H2SO4_KA1, 1.2e-2],
        protons=2,
    )
    base = BaseSpec(name="strong base", concentration_mol_l=0.1, kind="strong")
    sim = LabSimulation(acid, base)
    assert sim.equivalence_ml == pytest.approx(25.0)
    assert sim.ph_at(0.0) < 1.6


def test_weak_base_titrant_equivalence():
    acid = AcidSpec(name="strong acid", concentration_mol_l=0.1, volume_ml=20.0, kind="strong")
    base = BaseSpec(name="weak base", concentration_mol_l=0.1, kind="weak", kb=1.8e-5)
    sim = LabSimulation(acid, base)
    assert sim.equivalence_ml == pytest.approx(20.0)
    assert sim.equivalence_ph() < 7.0
