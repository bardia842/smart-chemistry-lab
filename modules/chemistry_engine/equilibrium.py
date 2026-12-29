import math


def ka_from_pka(pka: float) -> float:
    return 10.0 ** (-pka)


def pka_from_ka(ka: float) -> float:
    if ka <= 0:
        raise ValueError("ka must be positive")
    return -math.log10(ka)


def henderson_hasselbalch(pka: float, acid_concentration: float, conjugate_base_concentration: float) -> float:
    if acid_concentration <= 0 or conjugate_base_concentration <= 0:
        raise ValueError("concentrations must be positive")
    return pka + math.log10(conjugate_base_concentration / acid_concentration)


def dissociation_ratio(pka: float, ph: float) -> float:
    return 10.0 ** (ph - pka)


def buffer_capacity_approx(acid_concentration: float, conjugate_base_concentration: float) -> float:
    total = acid_concentration + conjugate_base_concentration
    if total <= 0:
        return 0.0
    frac = (acid_concentration / total) * (conjugate_base_concentration / total)
    return 2.303 * total * frac


def reaction_quotient(activities: dict, stoichiometry: dict) -> float:
    q = 1.0
    for species, coeff in stoichiometry.items():
        a = activities.get(species, 0.0)
        if coeff > 0:
            q *= a ** coeff
        else:
            q /= a ** (-coeff) if a > 0 else 1.0
    return q


def equilibrium_shift(q: float, k: float) -> str:
    if q < k:
        return "forward"
    if q > k:
        return "reverse"
    return "equilibrium"


def solubility_product_threshold(q: float, ksp: float) -> bool:
    return q > ksp
