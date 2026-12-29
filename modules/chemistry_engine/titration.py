import math

from .constants import WATER_KW_25C
from .ph_calculator import ph_from_h


def _average_negative_charge(h: float, stepwise_kas) -> float:
    denom = 1.0
    prod = 1.0
    total = 0.0
    for i in range(1, len(stepwise_kas) + 1):
        prod *= stepwise_kas[i - 1]
        term = prod / (h ** i)
        denom += term
        total += i * term
    if denom == 0:
        return 0.0
    return total / denom


def _bisect(f, lo, hi, xtol=1e-12, max_iter=200):
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        raise ValueError("root not bracketed")
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if fm == 0 or (hi - lo) <= xtol * max(mid, 1e-14):
            return mid
        if flo * fm < 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return 0.5 * (lo + hi)


def solve_mixture_ph(cation_conc: float, anion_conc: float, weak_acids, kw: float = WATER_KW_25C) -> float:
    c_cat = max(cation_conc, 0.0)
    c_an = max(anion_conc, 0.0)
    systems = [(max(c, 0.0), list(kas)) for c, kas in weak_acids]

    def f(h):
        charge_acids = sum(c * _average_negative_charge(h, kas) for c, kas in systems)
        return h + c_cat - kw / h - c_an - charge_acids

    hi = c_cat + c_an + sum(c for c, _ in systems) + 1.0
    return _bisect(f, 1e-14, hi)


class Titration:
    def __init__(self, acid_type, acid_conc, acid_volume_ml, base_conc,
                 stepwise_kas=None, kw=WATER_KW_25C):
        self.acid_type = acid_type
        self.ca = acid_conc
        self.va_ml = acid_volume_ml
        self.cb = base_conc
        self.kas = stepwise_kas or []
        self.kw = kw
        self.va_l = acid_volume_ml / 1000.0
        self.n_protons = max(1, len(self.kas))
        self.equivalence_ml = (self.ca * self.va_l * self.n_protons) / self.cb * 1000.0

    def _state_at(self, vb_ml):
        vb_l = vb_ml / 1000.0
        vt_l = self.va_l + vb_l
        c_cat = self.cb * vb_l / vt_l
        if self.acid_type == "strong":
            c_an = self.ca * self.va_l / vt_l
            weak = []
        elif self.acid_type in ("weak", "polyprotic"):
            c_an = 0.0
            weak = [(self.ca * self.va_l / vt_l, self.kas)]
        else:
            c_an = 0.0
            weak = []
        h = solve_mixture_ph(c_cat, c_an, weak, self.kw)
        return ph_from_h(h), h

    def curve(self, vb_max_ml=None, points=240):
        if vb_max_ml is None:
            vb_max_ml = self.equivalence_ml * 2.0
        vb = [vb_max_ml * i / (points - 1) for i in range(points)]
        ph = []
        for v in vb:
            p, _ = self._state_at(v)
            ph.append(p)
        return vb, ph

    def equivalence_point_ph(self):
        p, _ = self._state_at(self.equivalence_ml)
        return p

    def half_equivalence_ph(self):
        if not self.kas:
            return None
        from .equilibrium import pka_from_ka
        return pka_from_ka(self.kas[0])


def titration_curve(acid_spec: dict, base_conc: float, vb_max_ml=None, points=240, kw=WATER_KW_25C):
    acid_type = acid_spec.get("type", "weak")
    ca = acid_spec["concentration"]
    va = acid_spec["volume_ml"]
    kas = acid_spec.get("kas")
    t = Titration(acid_type, ca, va, base_conc, stepwise_kas=kas, kw=kw)
    vb, ph = t.curve(vb_max_ml, points)
    return {
        "volume_added_ml": vb,
        "ph": ph,
        "equivalence_ml": t.equivalence_ml,
        "equivalence_ph": t.equivalence_point_ph(),
        "half_equivalence_ph": t.half_equivalence_ph(),
    }
