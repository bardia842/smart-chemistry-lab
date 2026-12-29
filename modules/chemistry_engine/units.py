import math

LITER_PER_MILLILITER = 1.0 / 1000.0
MILLILITER_PER_LITER = 1000.0


def ml_to_l(volume_ml: float) -> float:
    return volume_ml * LITER_PER_MILLILITER


def l_to_ml(volume_l: float) -> float:
    return volume_l * MILLILITER_PER_LITER


def molarity_to_mol_per_l(molarity: float) -> float:
    return float(molarity)


def moles_from_concentration(concentration_mol_per_l: float, volume_l: float) -> float:
    return concentration_mol_per_l * volume_l


def concentration_from_moles(moles: float, volume_l: float) -> float:
    if volume_l <= 0:
        raise ValueError("volume must be positive")
    return moles / volume_l


def mass_from_moles(moles: float, molar_mass_g_per_mol: float) -> float:
    return moles * molar_mass_g_per_mol


def moles_from_mass(mass_g: float, molar_mass_g_per_mol: float) -> float:
    if molar_mass_g_per_mol <= 0:
        raise ValueError("molar mass must be positive")
    return mass_g / molar_mass_g_per_mol


def ph_to_hydrogen_activity(ph: float) -> float:
    return 10.0 ** (-ph)


def hydrogen_activity_to_ph(h: float) -> float:
    if h <= 0:
        raise ValueError("hydrogen activity must be positive")
    return -math.log10(h)


def poh_to_oh(oh: float) -> float:
    return 10.0 ** (-oh)


def kelvin_to_celsius(k: float) -> float:
    return k - 273.15


def celsius_to_kelvin(c: float) -> float:
    return c + 273.15


def percent_to_fraction(percent: float) -> float:
    return percent / 100.0


def fraction_to_percent(fraction: float) -> float:
    return fraction * 100.0


def ppm_to_mol_fraction(ppm: float) -> float:
    return ppm / 1_000_000.0
