from dataclasses import dataclass, field


@dataclass
class Equipment:
    name: str = "equipment"
    powered: bool = False
    setting: float = 0.0

    def turn_on(self):
        self.powered = True

    def turn_off(self):
        self.powered = False

    def status(self) -> str:
        return "روشن" if self.powered else "خاموش"


class Hotplate(Equipment):
    def __init__(self):
        super().__init__(name="هیتر/پلیت گرم‌کننده")
        self.temperature_c: float = 25.0

    def set_temperature(self, value: float):
        self.temperature_c = value


class MagneticStirrer(Equipment):
    def __init__(self):
        super().__init__(name="همزن مغناطیسی")
        self.rpm: int = 0

    def set_speed(self, rpm: int):
        self.rpm = max(0, int(rpm))


class PHMeter(Equipment):
    def __init__(self):
        super().__init__(name="پی‌اچ‌سنج")

    def read(self, ph_value: float) -> float:
        return round(ph_value, 3)


class AnalyticalBalance(Equipment):
    def __init__(self):
        super().__init__(name="ترازوی تحلیلی")

    def measure(self, mass_g: float) -> float:
        return round(mass_g, 4)


class BunsenBurner(Equipment):
    def __init__(self):
        super().__init__(name="مشعل بنزن")

    def flame_status(self) -> str:
        return "شعله فعال" if self.powered else "خاموش"
