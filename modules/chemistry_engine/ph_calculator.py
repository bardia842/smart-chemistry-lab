import math

from .constants import WATER_KW_25C


def h_from_ph(ph: float) -> float:
    return 10.0 ** (-ph)


def ph_from_h(h: float) -> float:
    if h <= 0:
        raise ValueError("hydrogen activity must be positive")
    return -math.log10(h)


def _bisect(f, lo: float, hi: float, xtol: float = 1e-12, max_iter: int = 200):
    flo = f(lo)
    fhi = f(hi)
    if flo * fhi > 0:
        raise ValueError("root not bracketed")
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if fm == 0 or (hi - lo) <= xtol * max(mid, 1e-14):
            return mid
        if flo * fm < 0:
            hi = mid
            fhi = fm
        else:
            lo = mid
            flo = fm
    return 0.5 * (lo + hi)


def solve_strong_acid_activity(concentration: float, kw: float = WATER_KW_25C) -> float:
    if concentration < 0:
        raise ValueError("concentration must be non-negative")
    if concentration == 0:
        return math.sqrt(kw)
    return 0.5 * (concentration + math.sqrt(concentration * concentration + 4.0 * kw))


def solve_strong_base_activity(concentration: float, kw: float = WATER_KW_25C) -> float:
    if concentration < 0:
        raise ValueError("concentration must be non-negative")
    if concentration == 0:
        return math.sqrt(kw)
    return 0.5 * (-concentration + math.sqrt(concentration * concentration + 4.0 * kw))


def solve_weak_acid_activity(concentration: float, ka: float, kw: float = WATER_KW_25C) -> float:
    if concentration < 0 or ka <= 0:
        raise ValueError("concentration must be non-negative and ka must be positive")

    def f(h):
        return h - (concentration * ka / (h + ka)) - kw / h

    hi = max(concentration, 1e-6) + 1e-3
    return _bisect(f, 1e-14, hi)


def solve_weak_base_activity(concentration: float, kb: float, kw: float = WATER_KW_25C) -> float:
    if concentration < 0 or kb <= 0:
        raise ValueError("concentration must be non-negative and kb must be positive")

    def f(h):
        return (kw / h - h) - (kb * concentration) / (kb + kw / h)

    hi = max(math.sqrt(kb * concentration), 1e-6) + 1e-3
    return _bisect(f, 1e-14, hi)


def solve_polyprotic_acid_activity(concentration: float, stepwise_kas, kw: float = WATER_KW_25C) -> float:
    if concentration < 0:
        raise ValueError("concentration must be non-negative")
    kas = list(stepwise_kas)
    n = len(kas)

    def avg_negative_charge(h):
        denom = 1.0
        prod = 1.0
        total = 0.0
        for i in range(1, n + 1):
            prod *= kas[i - 1]
            term = prod / (h ** i)
            denom += term
            total += i * term
        return total / denom

    def f(h):
        return h - kw / h - concentration * avg_negative_charge(h)

    hi = max(concentration, 1e-6) + 1e-3
    return _bisect(f, 1e-14, hi)


def ph_of_strong_acid(concentration: float, kw: float = WATER_KW_25C) -> float:
    return ph_from_h(solve_strong_acid_activity(concentration, kw))


def ph_of_strong_base(concentration: float, kw: float = WATER_KW_25C) -> float:
    return ph_from_h(solve_strong_base_activity(concentration, kw))


def ph_of_weak_acid(concentration: float, ka: float, kw: float = WATER_KW_25C) -> float:
    return ph_from_h(solve_weak_acid_activity(concentration, ka, kw))


def ph_of_weak_base(concentration: float, kb: float, kw: float = WATER_KW_25C) -> float:
    return ph_from_h(solve_weak_base_activity(concentration, kb, kw))


def ph_of_polyprotic_acid(concentration: float, stepwise_kas, kw: float = WATER_KW_25C) -> float:
    return ph_from_h(solve_polyprotic_acid_activity(concentration, stepwise_kas, kw))


def neutralization_point_ph(acid_strength: str, base_strength: str, kw: float = WATER_KW_25C) -> float:
    if acid_strength == "strong" and base_strength == "strong":
        return ph_from_h(math.sqrt(kw))
    return None
