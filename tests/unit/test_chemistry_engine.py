import pytest

from modules.chemistry_engine.equilibrium import henderson_hasselbalch, pka_from_ka
from modules.chemistry_engine.ph_calculator import (
    ph_of_strong_acid,
    ph_of_strong_base,
    ph_of_weak_acid,
    ph_of_weak_base,
)
from modules.chemistry_engine.reactions import equivalence_volume, limiting_reagent, percent_yield
from modules.chemistry_engine.titration import Titration
from modules.chemistry_engine.units import celsius_to_kelvin, ml_to_l, moles_from_mass


def test_unit_conversions():
    assert ml_to_l(2500) == pytest.approx(2.5)
    assert celsius_to_kelvin(25) == pytest.approx(298.15)
    assert moles_from_mass(18.015, 18.015) == pytest.approx(1.0)


def test_strong_acid_and_base_ph():
    assert ph_of_strong_acid(0.1) == pytest.approx(1.0, abs=0.02)
    assert ph_of_strong_base(0.1) == pytest.approx(13.0, abs=0.02)


def test_weak_acid_base_and_buffer_relationships():
    assert ph_of_weak_acid(0.1, 1.75e-5) == pytest.approx(2.88, abs=0.03)
    assert ph_of_weak_base(0.1, 1.8e-5) == pytest.approx(11.13, abs=0.05)
    assert pka_from_ka(1.75e-5) == pytest.approx(4.756, abs=0.01)
    assert henderson_hasselbalch(4.756, 0.05, 0.05) == pytest.approx(4.756, abs=1e-9)


def test_stoichiometry_helpers():
    assert equivalence_volume(0.1, 0.025, 0.1) == pytest.approx(25.0)
    assert limiting_reagent({"A": 1, "B": 2}, {"A": 3.0, "B": 4.0}) == "B"
    assert percent_yield(8.0, 10.0) == pytest.approx(80.0)


def test_strong_titration_equivalence_is_neutral():
    titration = Titration("strong", 0.1, 25.0, 0.1)
    assert titration.equivalence_ml == pytest.approx(25.0)
    assert titration.equivalence_point_ph() == pytest.approx(7.0, abs=0.05)


def test_weak_acid_titration_equivalence_is_basic():
    titration = Titration("weak", 0.1, 25.0, 0.1, stepwise_kas=[1.75e-5])
    assert titration.equivalence_ml == pytest.approx(25.0)
    assert titration.equivalence_point_ph() > 8.0
    assert titration.half_equivalence_ph() == pytest.approx(4.756, abs=0.01)
