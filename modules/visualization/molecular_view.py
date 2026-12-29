from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from ..chemistry_engine.constants import ELEMENT_COLORS, ELEMENT_RADII


@dataclass
class Atom:
    element: str
    x: float
    y: float
    z: float
    index: int


@dataclass
class Bond:
    a: int
    b: int
    order: int


@dataclass
class Molecule:
    title: str = ""
    atoms: List[Atom] = field(default_factory=list)
    bonds: List[Bond] = field(default_factory=list)

    def center(self) -> Tuple[float, float, float]:
        if not self.atoms:
            return (0.0, 0.0, 0.0)
        xs = [a.x for a in self.atoms]
        ys = [a.y for a in self.atoms]
        zs = [a.z for a in self.atoms]
        return (sum(xs) / len(xs), sum(ys) / len(ys), sum(zs) / len(zs))

    def bounds(self) -> float:
        c = self.center()
        return max(((a.x - c[0]) ** 2 + (a.y - c[1]) ** 2 + (a.z - c[2]) ** 2) ** 0.5 for a in self.atoms) or 1.0


def parse_sdf(text: str) -> Optional[Molecule]:
    if not text:
        return None
    lines = text.splitlines()
    if not lines:
        return None
    mol = Molecule(title=lines[0].strip() if lines else "")
    idx = 0
    while idx < len(lines) and not lines[idx].strip().startswith("M  END"):
        idx += 1
    head = lines[:idx]
    counts_line = None
    for line in head[3:]:
        parts = line.split()
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            counts_line = line
            break
    if counts_line is None:
        return None
    cp = counts_line.split()
    n_atoms = int(cp[0])
    n_bonds = int(cp[1])
    base = head.index(counts_line) + 1
    for i in range(n_atoms):
        line = head[base + i]
        sp = line.split()
        if len(sp) < 4:
            continue
        try:
            x, y, z = float(sp[0]), float(sp[1]), float(sp[2])
        except ValueError:
            continue
        element = sp[3].strip()
        mol.atoms.append(Atom(element=element, x=x, y=y, z=z, index=len(mol.atoms)))
    for j in range(n_bonds):
        line = head[base + n_atoms + j]
        sp = line.split()
        if len(sp) < 3:
            continue
        try:
            a, b, order = int(sp[0]) - 1, int(sp[1]) - 1, int(sp[2])
        except ValueError:
            continue
        if 0 <= a < n_atoms and 0 <= b < n_atoms:
            mol.bonds.append(Bond(a=a, b=b, order=order))
    return mol


def atoms_with_render(molecule: Molecule, style: str = "ball_and_stick"):
    c = molecule.center()
    scale = 1.0 if style != "space_filling" else 1.0
    out = []
    for atom in molecule.atoms:
        color = ELEMENT_COLORS.get(atom.element, (0.7, 0.7, 0.7))
        radius = ELEMENT_RADII.get(atom.element, 0.7)
        if style == "space_filling":
            radius = radius * 1.6
        elif style == "stick":
            radius = radius * 0.25
        out.append({
            "element": atom.element,
            "pos": (atom.x - c[0], atom.y - c[1], atom.z - c[2]),
            "color": color,
            "radius": radius,
        })
    bonds = [{"a": b.a, "b": b.b, "order": b.order} for b in molecule.bonds]
    return {"atoms": out, "bonds": bonds, "bounds": molecule.bounds()}


def bonds_for_line(molecule: Molecule) -> List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]]:
    c = molecule.center()
    segs = []
    for bond in molecule.bonds:
        a = molecule.atoms[bond.a]
        b = molecule.atoms[bond.b]
        segs.append(
            ((a.x - c[0], a.y - c[1], a.z - c[2]), (b.x - c[0], b.y - c[1], b.z - c[2]))
        )
    return segs
