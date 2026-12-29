from dataclasses import dataclass

AVOGADRO = 6.02214076e23

R_GAS = 8.314462618

STANDARD_TEMPERATURE_K = 298.15

WATER_KW_25C = 1.0e-14
WATER_PKW_25C = 14.0

H2SO4_KA1 = 1.0e3
H2SO4_KA2 = 1.2e-2

HCl_KA = 1.0e7
HNO3_KA = 2.4e1
CH3COOH_KA = 1.75e-5
HCOOH_KA = 1.77e-4
H2CO3_KA1 = 4.3e-7
H2CO3_KA2 = 5.6e-11
H3PO4_KA1 = 7.1e-3
H3PO4_KA2 = 6.3e-8
H3PO4_KA3 = 4.2e-13

NaOH_KB = 1.0e7
KOH_KB = 1.0e7
NH3_KB = 1.8e-5
CH3COO_KB_FROM_KA = CH3COOH_KA

ELEMENT_COLORS = {
    "H": (0.90, 0.90, 0.90),
    "C": (0.30, 0.30, 0.30),
    "N": (0.20, 0.30, 0.85),
    "O": (0.85, 0.15, 0.15),
    "S": (0.85, 0.75, 0.15),
    "Cl": (0.15, 0.80, 0.15),
    "Na": (0.55, 0.25, 0.80),
    "K": (0.45, 0.20, 0.85),
    "P": (1.00, 0.55, 0.0),
    "F": (0.30, 0.85, 0.40),
    "Br": (0.55, 0.10, 0.05),
    "I": (0.40, 0.0, 0.55),
}

ELEMENT_RADII = {
    "H": 0.31, "C": 0.76, "N": 0.71, "O": 0.66, "S": 1.05,
    "Cl": 1.02, "Na": 1.66, "K": 2.03, "P": 1.07, "F": 0.57,
    "Br": 1.20, "I": 1.39,
}

MOLAR_MASSES = {
    "H": 1.008, "He": 4.0026, "Li": 6.94, "Be": 9.0122, "B": 10.81,
    "C": 12.011, "N": 14.007, "O": 15.999, "F": 18.998, "Ne": 20.180,
    "Na": 22.990, "Mg": 24.305, "Al": 26.982, "Si": 28.085, "P": 30.974,
    "S": 32.06, "Cl": 35.45, "Ar": 39.948, "K": 39.098, "Ca": 40.078,
    "Fe": 55.845, "Cu": 63.546, "Zn": 65.38, "Br": 79.904, "I": 126.90,
}


@dataclass
class Element:
    symbol: str
    atomic_number: int
