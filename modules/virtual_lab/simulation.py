import math
import re
from dataclasses import dataclass, field

from ..chemistry_engine.constants import STANDARD_TEMPERATURE_K, WATER_KW_25C
from ..chemistry_engine.ph_calculator import ph_from_h
from .equipment import Hotplate, MagneticStirrer, PHMeter
from .glassware import Beaker, Burette


def kw_at_temperature(temperature_c: float) -> float:
    temp_c = max(0.0, min(100.0, float(temperature_c)))
    temp_k = temp_c + 273.15
    delta_h = 55800.0
    exponent = -(delta_h / 8.314462618) * (1.0 / temp_k - 1.0 / STANDARD_TEMPERATURE_K)
    return WATER_KW_25C * math.exp(exponent)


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


def _bisect(f, lo, hi, xtol=1e-13, max_iter=240):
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


def solve_acid_base_ph(acid_total: float, base_total: float, acid_kind: str = "strong",
                       acid_kas=None, base_kind: str = "strong", base_kb: float = None,
                       kw: float = WATER_KW_25C) -> float:
    if acid_kind in ("weak", "polyprotic") and not acid_kas:
        raise ValueError("Ka values are required for weak or polyprotic acids")
    ka_conj = None
    if base_kind == "weak":
        if base_kb is None or base_kb <= 0:
            raise ValueError("Kb is required for weak bases")
        ka_conj = kw / base_kb

    def f(h):
        positive = h
        if base_kind == "strong":
            positive += base_total
        elif base_kind == "weak":
            positive += base_total * h / (h + ka_conj)
        negative = kw / h
        if acid_kind == "strong":
            negative += acid_total
        elif len(acid_kas or []) > 0:
            negative += acid_total * _average_negative_charge(h, list(acid_kas))
        return positive - negative

    hi = max(acid_total + base_total, 1e-6) + 1.0
    return ph_from_h(_bisect(f, 1e-14, hi))


def _hex_to_rgb(value: str):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def indicator_color(ph: float, indicator: str = "universal") -> str:
    key = (indicator or "universal").lower()
    if key in ("none", "no_indicator"):
        return "#38bdf8"
    if key == "phenolphthalein":
        return "#f1f3f5" if ph < 8.2 else "#f783ac"
    if key == "methyl_orange":
        if ph < 3.1:
            return "#e03131"
        if ph < 4.4:
            return "#f08c00"
        return "#ffd43b"
    if key == "bromothymol_blue":
        if ph < 6.0:
            return "#fab005"
        if ph < 7.6:
            return "#94d3a2"
        return "#1971c2"
    if key == "litmus":
        if ph < 4.5:
            return "#e03131"
        if ph > 8.3:
            return "#1971c2"
        return "#9775fa"
    stops = [
        (0.0, "#e03131"), (3.0, "#f76707"), (5.0, "#fab005"), (7.0, "#51cf66"),
        (9.0, "#339af0"), (11.0, "#9775fa"), (14.0, "#862e9c"),
    ]
    if ph <= stops[0][0]:
        return stops[0][1]
    if ph >= stops[-1][0]:
        return stops[-1][1]
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        if p0 <= ph <= p1:
            t = (ph - p0) / (p1 - p0)
            r0, g0, b0 = _hex_to_rgb(c0)
            r1, g1, b1 = _hex_to_rgb(c1)
            return _rgb_to_hex((r0 + (r1 - r0) * t, g0 + (g1 - g0) * t, b0 + (b1 - b0) * t))
    return "#ffffff"



def _normalize_question_text(text: str) -> str:
    """Make Persian questions regex-friendly.

    The zero-width non-joiner (نیم‌فاصله, U+200C) is NOT matched by the whitespace pattern,
    so a «میلی‌لیتر» amount used to slip past the delta parser and the assistant
    answered "exact pH unavailable" for the most common question shape.
    Normalize ZWNJ to a space and Arabic-script variants to Persian.
    """
    text = text.replace("\u200c", " ").replace("\u0640", "")
    text = text.translate(str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه"}))
    text = text.replace("٫", ".").replace("٬", "")
    return text


def parse_delta_ml(question) -> float | None:
    if not question:
        return None
    text = str(question)
    digit_map = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    text = _normalize_question_text(text.translate(digit_map))
    word_numbers = {
        "یک": "1",
        "دو": "2",
        "سه": "3",
        "چهار": "4",
        "پنج": "5",
        "شش": "6",
        "هفت": "7",
        "هشت": "8",
        "نه": "9",
        "ده": "10",
        "one": "1",
        "two": "2",
        "three": "3",
        "four": "4",
        "five": "5",
        "six": "6",
        "seven": "7",
        "eight": "8",
        "nine": "9",
        "ten": "10",
    }
    for word, digit in word_numbers.items():
        text = re.sub(rf"\b{re.escape(word)}\b|(?<=\s){re.escape(word)}(?=\s)", digit, text)
    lowered = text.lower()
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:میلی\s*لیتر|میلیلیتر|ml\b)", lowered)
    if not match:
        match = re.search(r"(?:add|اضافه|بیشتر)\s*(\d+(?:\.\d+)?)", lowered)
    if not match:
        return None
    value = float(match.group(1))
    negative_words = ("کمتر", "کم کن", "حذف کن", "بردار", "less", "remove", "decrease")
    if any(word in lowered for word in negative_words):
        return -value
    return value


def parse_target_volume_ml(question) -> float | None:
    """Absolute target phrasing: «حجم باز را به ۱۰ میلی‌لیتر برسان».

    Without this, the number is misread as a delta (current + 10) and the
    predicted pH is wrong whenever some titrant was already added.
    """
    if not question:
        return None
    text = str(question)
    digit_map = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    text = _normalize_question_text(text.translate(digit_map))
    word_numbers = {"یک": "1", "دو": "2", "سه": "3", "چهار": "4", "پنج": "5",
                    "شش": "6", "هفت": "7", "هشت": "8", "نه": "9", "ده": "10"}
    for word, digit in word_numbers.items():
        text = re.sub(rf"(?<=\s){re.escape(word)}(?=\s)", digit, text)
    lowered = text.lower()
    reach_words = ("برس", "برسان", "رسید", "برسه", "reach", "bring")
    if not any(w in lowered for w in reach_words):
        return None
    match = re.search(r"(?:به|تا)\s*(\d+(?:\.\d+)?)\s*(?:میلی\s*لیتر|میلیلیتر|ml\b)", lowered)
    if not match:
        return None
    return float(match.group(1))


def curve_derivative(points):
    cleaned = []
    for point in points or []:
        if isinstance(point, dict):
            volume = float(point.get("volume_ml", 0.0))
            ph = float(point.get("ph", 0.0))
        else:
            volume = float(point[0])
            ph = float(point[1])
        cleaned.append((volume, ph))
    if len(cleaned) < 2:
        return []
    derivative = []
    for index, (volume, ph) in enumerate(cleaned):
        if index == 0:
            next_volume, next_ph = cleaned[1]
            slope = (next_ph - ph) / (next_volume - volume) if next_volume != volume else 0.0
        elif index == len(cleaned) - 1:
            prev_volume, prev_ph = cleaned[index - 1]
            slope = (ph - prev_ph) / (volume - prev_volume) if volume != prev_volume else 0.0
        else:
            prev_volume, prev_ph = cleaned[index - 1]
            next_volume, next_ph = cleaned[index + 1]
            slope = (next_ph - prev_ph) / (next_volume - prev_volume) if next_volume != prev_volume else 0.0
        derivative.append((volume, slope))
    return derivative


def max_slope_point(points):
    derivative = curve_derivative(points)
    if not derivative:
        return {}
    volume, slope = max(derivative, key=lambda item: item[1])
    ph = None
    for point in points or []:
        current_volume = float(point.get("volume_ml", 0.0)) if isinstance(point, dict) else float(point[0])
        if abs(current_volume - volume) < 1e-9:
            ph = float(point.get("ph", 0.0)) if isinstance(point, dict) else float(point[1])
            break
    return {"volume_ml": volume, "ph": ph, "slope": slope}


@dataclass
class AcidSpec:
    name: str = ""
    concentration_mol_l: float = 0.1
    volume_ml: float = 25.0
    kind: str = "strong"
    kas: list = field(default_factory=list)
    protons: int = 1


@dataclass
class BaseSpec:
    name: str = ""
    concentration_mol_l: float = 0.1
    kind: str = "strong"
    kb: float = None
    hydroxides: int = 1


class LabSimulation:
    def __init__(self, acid: AcidSpec = None, base: BaseSpec = None, indicator: str = "universal"):
        self.acid = acid or AcidSpec()
        self.base = base or BaseSpec()
        self.indicator = indicator
        self.beaker = Beaker()
        self.burette = Burette()
        self.hotplate = Hotplate()
        self.stirrer = MagneticStirrer()
        self.ph_meter = PHMeter()
        self.temperature_c = 25.0
        self.added_ml = 0.0
        self.measurements = []
        self.reset()

    @property
    def kw(self) -> float:
        return kw_at_temperature(self.temperature_c)

    def reset(self, acid: AcidSpec = None, base: BaseSpec = None):
        if acid is not None:
            self.acid = acid
        if base is not None:
            self.base = base
        self.added_ml = 0.0
        self.measurements = []
        self.beaker.capacity_ml = max(self.acid.volume_ml * 3.0, 100.0)
        self.beaker.current_volume_ml = 0.0
        self.beaker.add(self.acid.volume_ml)
        self.burette.current_volume_ml = self.burette.capacity_ml
        self._sync_liquid_color()
        self.record_measurement()
        return self.state()

    def _sync_liquid_color(self):
        try:
            self.beaker.liquid_color = indicator_color(self.current_ph(), self.indicator)
        except Exception:
            self.beaker.liquid_color = "#4aa3ff"

    def totals_at(self, added_ml: float):
        total_l = (self.acid.volume_ml + added_ml) / 1000.0
        if total_l <= 0:
            return 0.0, 0.0
        acid_total = self.acid.concentration_mol_l * (self.acid.volume_ml / 1000.0) / total_l
        base_total = self.base.concentration_mol_l * (added_ml / 1000.0) / total_l
        return acid_total, base_total

    def ph_at(self, added_ml: float) -> float:
        acid_total, base_total = self.totals_at(added_ml)
        return solve_acid_base_ph(
            acid_total,
            base_total,
            acid_kind=self.acid.kind,
            acid_kas=self.acid.kas,
            base_kind=self.base.kind,
            base_kb=self.base.kb,
            kw=self.kw,
        )

    def current_ph(self) -> float:
        return self.ph_at(self.added_ml)

    def ph_if_added(self, extra_ml: float) -> float:
        return self.ph_at(max(0.0, self.added_ml + float(extra_ml)))

    def agent_snapshot(self, question: str = "") -> dict:
        curve = self.curve(points=120)
        points = list(zip(curve.get("volume_added_ml", []), curve.get("ph", [])))
        target_ml = parse_target_volume_ml(question)
        delta = parse_delta_ml(question)
        prediction = None
        if target_ml is not None:
            after_ml = max(0.0, float(target_ml))
            prediction = {
                "extra_ml": float(after_ml - self.added_ml),
                "volume_before_ml": float(self.added_ml),
                "volume_after_ml": float(after_ml),
                "ph_before": float(self.current_ph()),
                "ph_after": float(self.ph_at(after_ml)),
                "equivalence_ml": float(self.equivalence_ml),
                "absolute": True,
            }
        elif delta is not None:
            after_ml = max(0.0, self.added_ml + delta)
            prediction = {
                "extra_ml": delta,
                "volume_before_ml": float(self.added_ml),
                "volume_after_ml": float(after_ml),
                "ph_before": float(self.current_ph()),
                "ph_after": float(self.ph_at(after_ml)),
                "equivalence_ml": float(self.equivalence_ml),
                "absolute": False,
            }
        # Exact engine scenarios for the most-asked hypotheticals ("اگر ۲
        # میلی‌لیتر بیشتر اضافه کنم…؟") so the model never has to guess or
        # refuse: pH values are computed by the chemistry engine itself.
        remaining = max(0.0, float(self.equivalence_ml) - float(self.added_ml))
        scenarios = []
        for extra in (0.5, 1.0, 2.0, 5.0, 10.0):
            vol = float(self.added_ml) + extra
            scenarios.append({
                "extra_ml": extra,
                "volume_ml": vol,
                "ph": float(self.ph_at(vol)),
            })
        if remaining > 0 and all(abs(s["extra_ml"] - remaining) > 1e-9 for s in scenarios):
            scenarios.append({
                "extra_ml": round(remaining, 4),
                "volume_ml": float(self.equivalence_ml),
                "ph": float(self.ph_at(float(self.equivalence_ml))),
            })
        if remaining >= 5:
            suggested_next = 2.0
        elif remaining >= 2:
            suggested_next = 1.0
        elif remaining >= 0.5:
            suggested_next = 0.5
        else:
            suggested_next = round(remaining, 4)
        return {
            "experiment": self.experiment_context(),
            "measured_points_recent": list(self.measurements[-20:]),
            "curve_sample": [[round(float(v), 4), round(float(ph), 4)] for v, ph in points[::10]],
            "max_slope": max_slope_point(points),
            "prediction": prediction,
            "ph_scenarios": scenarios,
            "equivalence_ml": float(self.equivalence_ml),
            "equivalence_ph": float(self.equivalence_ph()),
            "remaining_to_equivalence_ml": round(remaining, 4),
            "excess_species": (
                "acid" if float(self.added_ml) < float(self.equivalence_ml) - 1e-9
                else "base" if float(self.added_ml) > float(self.equivalence_ml) + 1e-9
                else "none"
            ),
            "suggested_next_ml": suggested_next,
        }

    @property
    def equivalence_ml(self) -> float:
        if self.base.concentration_mol_l <= 0:
            return 0.0
        acid_moles = self.acid.concentration_mol_l * self.acid.volume_ml / 1000.0
        return acid_moles * self.acid.protons / (self.base.concentration_mol_l * self.base.hydroxides) * 1000.0

    def equivalence_ph(self) -> float:
        return self.ph_at(self.equivalence_ml)

    def record_measurement(self):
        item = {"volume_ml": round(float(self.added_ml), 4), "ph": float(self.current_ph())}
        if self.measurements and abs(self.measurements[-1]["volume_ml"] - item["volume_ml"]) < 1e-9:
            self.measurements[-1] = item
        else:
            self.measurements.append(item)
        return item

    def add_base(self, volume_ml: float, record: bool = True):
        requested = max(0.0, float(volume_ml))
        dispensed = self.burette.dispense(requested)
        if dispensed <= 0 and requested > 0:
            dispensed = 0.0
        self.added_ml += dispensed
        self.beaker.add(dispensed)
        self._sync_liquid_color()
        if record:
            self.record_measurement()
        return self.state()

    def add_drops(self, drops: int = 1, drop_ml: float = 0.05):
        return self.add_base(drops * drop_ml)

    def add_to_equivalence(self):
        remaining = self.equivalence_ml - self.added_ml
        if remaining <= 0:
            return self.state()
        return self.add_base(remaining)

    def fill_burette(self):
        self.burette.current_volume_ml = self.burette.capacity_ml
        return self.state()

    def empty_beaker(self):
        self.beaker.empty()
        self.measurements = []
        self.added_ml = 0.0
        return self.state()

    def set_indicator(self, indicator: str):
        self.indicator = indicator
        self._sync_liquid_color()
        return self.state()

    def set_temperature(self, temperature_c: float):
        self.temperature_c = max(0.0, min(100.0, float(temperature_c)))
        if self.hotplate.powered:
            self.hotplate.set_temperature(self.temperature_c)
        self._sync_liquid_color()
        return self.state()

    def set_stirrer(self, on: bool, rpm: int = 300):
        self.stirrer.powered = bool(on)
        self.stirrer.set_speed(rpm if on else 0)
        return self.state()

    def set_hotplate(self, on: bool, temperature_c: float = None):
        self.hotplate.powered = bool(on)
        if temperature_c is not None:
            self.hotplate.set_temperature(float(temperature_c))
            if on:
                self.temperature_c = max(0.0, min(100.0, float(temperature_c)))
        self._sync_liquid_color()
        return self.state()

    def curve(self, max_ml: float = None, points: int = 220):
        if max_ml is None:
            max_ml = max(self.equivalence_ml * 2.0, self.added_ml, 1.0)
        volumes = [max_ml * i / (points - 1) for i in range(points)]
        ph_values = [self.ph_at(v) for v in volumes]
        return {
            "volume_added_ml": volumes,
            "ph": ph_values,
            "equivalence_ml": self.equivalence_ml,
            "equivalence_ph": self.equivalence_ph(),
        }

    def state(self) -> dict:
        ph = self.current_ph()
        return {
            "ph": ph,
            "ph_display": self.ph_meter.read(ph),
            "added_ml": float(self.added_ml),
            "equivalence_ml": float(self.equivalence_ml),
            "equivalence_ph": float(self.equivalence_ph()),
            "acid_name": self.acid.name,
            "base_name": self.base.name,
            "liquid_color": self.beaker.liquid_color,
            "indicator_color": indicator_color(ph, self.indicator),
            "beaker_fill_fraction": self.beaker.fill_fraction(),
            "beaker_volume_ml": float(self.beaker.current_volume_ml),
            "burette_remaining_ml": float(self.burette.current_volume_ml),
            "temperature_c": float(self.temperature_c),
            "stirrer_on": bool(self.stirrer.powered),
            "stirrer_rpm": int(self.stirrer.rpm),
            "hotplate_on": bool(self.hotplate.powered),
            "hotplate_temperature_c": float(self.hotplate.temperature_c),
            "indicator": self.indicator,
            "measurements": list(self.measurements),
        }

    def experiment_context(self, extra: dict = None) -> dict:
        context = {
            "acid_name": self.acid.name,
            "acid_concentration": self.acid.concentration_mol_l,
            "acid_volume_ml": self.acid.volume_ml,
            "acid_kind": self.acid.kind,
            "acid_kas": list(self.acid.kas),
            "acid_protons": self.acid.protons,
            "base_name": self.base.name,
            "base_concentration": self.base.concentration_mol_l,
            "base_volume_ml": float(self.added_ml),
            "base_kind": self.base.kind,
            "base_kb": self.base.kb,
            "base_hydroxides": self.base.hydroxides,
            "temperature_c": float(self.temperature_c),
            "indicator": self.indicator,
            "measured_ph": self.current_ph(),
            "equivalence_volume_ml": float(self.equivalence_ml),
        }
        if extra:
            context.update(extra)
        return context
