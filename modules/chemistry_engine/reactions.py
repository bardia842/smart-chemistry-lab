from dataclasses import dataclass, field


@dataclass
class Stoichiometry:
    coefficients: dict
    units: str = "mol"


def moles_from_concentration(concentration_mol_per_l: float, volume_l: float) -> float:
    return concentration_mol_per_l * volume_l


def equivalence_volume(acid_conc, acid_volume_l, base_conc, acid_protons=1, base_hydroxides=1) -> float:
    if base_conc <= 0:
        raise ValueError("base concentration must be positive")
    return (acid_conc * acid_volume_l * acid_protons) / (base_conc * base_hydroxides) * 1000.0


def limiting_reagent(equation: dict, available_moles: dict) -> str:
    if not equation:
        raise ValueError("empty equation")
    ratio = {}
    for species, coeff in equation.items():
        if species not in available_moles:
            raise ValueError(f"missing amount for {species}")
        ratio[species] = available_moles[species] / coeff
    return min(ratio, key=ratio.get)


def theoretical_yield_moles(equation: dict, available_moles: dict, target: str) -> float:
    if target not in equation:
        raise ValueError(f"target {target} not in equation")
    limiting = limiting_reagent(equation, available_moles)
    limiting_amount = available_moles[limiting]
    return limiting_amount * (equation[target] / equation[limiting])


def percent_yield(actual_moles: float, theoretical_moles: float) -> float:
    if theoretical_moles <= 0:
        return 0.0
    return (actual_moles / theoretical_moles) * 100.0


def neutralization_summary(acid_moles: float, base_moles: float, acid_protons=1, base_hydroxides=1):
    stoichiometric_ratio = acid_protons / base_hydroxides
    reacted = min(acid_moles, base_moles / stoichiometric_ratio)
    excess_acid = max(0.0, acid_moles - reacted)
    excess_base = max(0.0, base_moles - reacted * stoichiometric_ratio)
    return {
        "reacted_acid_moles": reacted,
        "reacted_base_moles": reacted * stoichiometric_ratio,
        "excess_acid_moles": excess_acid,
        "excess_base_moles": excess_base,
        "is_neutral": abs(excess_acid) < 1e-12 and abs(excess_base) < 1e-12,
    }


def ion_combination(cation: str, anion: str, cation_charge: int, anion_charge: int) -> str:
    if cation_charge <= 0 or anion_charge >= 0:
        raise ValueError("invalid ion charges")
    a = abs(anion_charge)
    c = cation_charge
    g = math_gcd(a, c)
    a //= g
    c //= g
    cat = cation if c == 1 else f"{cation}{c}"
    an = anion if a == 1 else f"{anion}{a}"
    return f"{cat}{an}"


def math_gcd(x: int, y: int) -> int:
    while y:
        x, y = y, x % y
    return x
