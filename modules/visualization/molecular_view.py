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
    charge: int = 0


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
    cid: Optional[int] = None
    formula: Optional[str] = None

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


ELEMENT_BY_Z = {
    1: "H", 2: "He", 3: "Li", 4: "Be", 5: "B", 6: "C", 7: "N", 8: "O", 9: "F",
    10: "Ne", 11: "Na", 12: "Mg", 13: "Al", 14: "Si", 15: "P", 16: "S", 17: "Cl",
    18: "Ar", 19: "K", 20: "Ca", 26: "Fe", 29: "Cu", 30: "Zn", 35: "Br", 36: "Kr",
    47: "Ag", 53: "I", 74: "W", 78: "Pt", 79: "Au", 80: "Hg", 82: "Pb",
}


def parse_pubchem_json(payload) -> Optional[Molecule]:
    """Parse a PubChem PUG REST JSON record (PC_Compound) into a Molecule."""
    if not isinstance(payload, dict):
        return None
    compounds = payload.get("PC_Compounds") or []
    if not compounds:
        return None
    rec = compounds[0]
    atoms_block = rec.get("atoms") or {}
    aids = atoms_block.get("aid") or []
    elements = atoms_block.get("element") or []
    if not aids or len(aids) != len(elements):
        return None
    coords_block = (rec.get("coords") or [{}])[0]
    coord_aids = coords_block.get("aid") or aids
    conformers = coords_block.get("conformers") or []
    conf = conformers[0] if conformers else {}
    xs = conf.get("x") or []
    ys = conf.get("y") or []
    zs = conf.get("z") or []
    pos = {}
    for i, aid in enumerate(coord_aids):
        pos[int(aid)] = (
            float(xs[i]) if i < len(xs) else 0.0,
            float(ys[i]) if i < len(ys) else 0.0,
            float(zs[i]) if i < len(zs) else 0.0,
        )
    charges = {}
    for item in rec.get("charge") or []:
        try:
            charges[int(item["aid"])] = int(item.get("value") or 0)
        except Exception:
            pass
    cid = None
    try:
        cid = int(rec["id"]["id"]["cid"])
    except Exception:
        cid = None
    mol = Molecule(title=str(cid) if cid else "", cid=cid)
    aid_to_index = {}
    for aid, znum in zip(aids, elements):
        aid_to_index[int(aid)] = len(mol.atoms)
        x, y, zc = pos.get(int(aid), (0.0, 0.0, 0.0))
        mol.atoms.append(Atom(
            element=ELEMENT_BY_Z.get(int(znum), "C"), x=x, y=y, z=zc,
            index=len(mol.atoms), charge=charges.get(int(aid), 0),
        ))
    bonds_block = rec.get("bonds") or {}
    for a1, a2, order in zip(
        bonds_block.get("aid1") or [], bonds_block.get("aid2") or [], bonds_block.get("order") or []
    ):
        a = aid_to_index.get(int(a1))
        b = aid_to_index.get(int(a2))
        if a is not None and b is not None:
            mol.bonds.append(Bond(a=a, b=b, order=int(order) or 1))
    return mol
