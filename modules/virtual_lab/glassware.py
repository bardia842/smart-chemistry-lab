from dataclasses import dataclass, field


@dataclass
class Glassware:
    name: str = "glassware"
    capacity_ml: float = 100.0
    current_volume_ml: float = 0.0
    liquid_color: str = "#4aa3ff"
    height: float = 1.0
    radius: float = 0.5

    def fill_fraction(self) -> float:
        if self.capacity_ml <= 0:
            return 0.0
        return min(1.0, self.current_volume_ml / self.capacity_ml)

    def add(self, volume_ml: float, color: str = None) -> float:
        if color:
            self.liquid_color = color
        space = self.capacity_ml - self.current_volume_ml
        added = min(volume_ml, space)
        self.current_volume_ml += added
        return added

    def empty(self):
        self.current_volume_ml = 0.0


class Beaker(Glassware):
    def __init__(self, capacity_ml=250.0):
        super().__init__(name="بشر (Beaker)", capacity_ml=capacity_ml, height=1.0, radius=0.45)


class ErlenmeyerFlask(Glassware):
    def __init__(self, capacity_ml=250.0):
        super().__init__(name="بالن ژوژه (Erlenmeyer)", capacity_ml=capacity_ml, height=1.2, radius=0.35)


class VolumetricFlask(Glassware):
    def __init__(self, capacity_ml=100.0):
        super().__init__(name="بالن حجم‌سنجی", capacity_ml=capacity_ml, height=1.4, radius=0.3)


class Burette(Glassware):
    def __init__(self, capacity_ml=50.0):
        super().__init__(name="بورت (Burette)", capacity_ml=capacity_ml, height=2.0, radius=0.08)

    def dispense(self, volume_ml: float) -> float:
        released = min(volume_ml, self.current_volume_ml)
        self.current_volume_ml -= released
        return released
