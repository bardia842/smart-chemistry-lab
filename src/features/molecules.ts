import { useMemo } from "react";
import type { MoleculeData } from "../types";

export interface MoleculePreset {
  id: string;
  nameFa: string;
  nameEn: string;
  formula: string;
  cid: number;
  molarMass: number;
  molecule: MoleculeData;
}

export const MOLECULE_PRESETS: MoleculePreset[] = [
  {
    id: "water",
    nameFa: "آب",
    nameEn: "Water",
    formula: "H2O",
    cid: 962,
    molarMass: 18.015,
    molecule: {
      title: "Water",
      atoms: [
        { element: "O", x: 0, y: 0.25, z: 0 },
        { element: "H", x: -0.78, y: -0.35, z: 0 },
        { element: "H", x: 0.78, y: -0.35, z: 0 },
      ],
      bonds: [
        { a: 0, b: 1, order: 1 },
        { a: 0, b: 2, order: 1 },
      ],
    },
  },
  {
    id: "methane",
    nameFa: "متان",
    nameEn: "Methane",
    formula: "CH4",
    cid: 297,
    molarMass: 16.043,
    molecule: {
      title: "Methane",
      atoms: [
        { element: "C", x: 0, y: 0, z: 0 },
        { element: "H", x: 0.65, y: 0.65, z: 0.65 },
        { element: "H", x: 0.65, y: -0.65, z: -0.65 },
        { element: "H", x: -0.65, y: 0.65, z: -0.65 },
        { element: "H", x: -0.65, y: -0.65, z: 0.65 },
      ],
      bonds: [
        { a: 0, b: 1, order: 1 },
        { a: 0, b: 2, order: 1 },
        { a: 0, b: 3, order: 1 },
        { a: 0, b: 4, order: 1 },
      ],
    },
  },
  {
    id: "ammonia",
    nameFa: "آمونیاک",
    nameEn: "Ammonia",
    formula: "NH3",
    cid: 222,
    molarMass: 17.031,
    molecule: {
      title: "Ammonia",
      atoms: [
        { element: "N", x: 0, y: 0.55, z: 0 },
        { element: "H", x: -0.95, y: -0.3, z: 0.35 },
        { element: "H", x: 0.95, y: -0.3, z: 0.35 },
        { element: "H", x: 0, y: -0.3, z: -0.9 },
      ],
      bonds: [
        { a: 0, b: 1, order: 1 },
        { a: 0, b: 2, order: 1 },
        { a: 0, b: 3, order: 1 },
      ],
    },
  },
  {
    id: "carbon-dioxide",
    nameFa: "کربن دی‌اکسید",
    nameEn: "Carbon dioxide",
    formula: "CO2",
    cid: 280,
    molarMass: 44.01,
    molecule: {
      title: "Carbon dioxide",
      atoms: [
        { element: "O", x: -1.3, y: 0, z: 0 },
        { element: "C", x: 0, y: 0, z: 0 },
        { element: "O", x: 1.3, y: 0, z: 0 },
      ],
      bonds: [
        { a: 0, b: 1, order: 2 },
        { a: 1, b: 2, order: 2 },
      ],
    },
  },
  {
    id: "methanol",
    nameFa: "متانول",
    nameEn: "Methanol",
    formula: "CH4O",
    cid: 887,
    molarMass: 32.042,
    molecule: {
      title: "Methanol",
      atoms: [
        { element: "C", x: -1.1, y: -0.2, z: 0 },
        { element: "O", x: 0.35, y: 0.35, z: 0 },
        { element: "H", x: -1.65, y: 0.55, z: 0.4 },
        { element: "H", x: -1.55, y: -0.85, z: -0.45 },
        { element: "H", x: -0.55, y: -0.65, z: 0.8 },
        { element: "H", x: 0.95, y: -0.35, z: 0.35 },
      ],
      bonds: [
        { a: 0, b: 1, order: 1 },
        { a: 0, b: 2, order: 1 },
        { a: 0, b: 3, order: 1 },
        { a: 0, b: 4, order: 1 },
        { a: 1, b: 5, order: 1 },
      ],
    },
  },
  {
    id: "sulfuric-acid",
    nameFa: "سولفوریک اسید",
    nameEn: "Sulfuric acid",
    formula: "H2SO4",
    cid: 1118,
    molarMass: 98.079,
    molecule: {
      title: "Sulfuric acid",
      atoms: [
        { element: "S", x: 0, y: 0, z: 0 },
        { element: "O", x: 0.95, y: 0.95, z: 0.55 },
        { element: "O", x: -0.95, y: 0.95, z: -0.55 },
        { element: "O", x: 0.95, y: -0.95, z: -0.55 },
        { element: "O", x: -0.95, y: -0.95, z: 0.55 },
        { element: "H", x: 1.7, y: -1.55, z: -0.9 },
        { element: "H", x: -1.7, y: -1.55, z: 0.9 },
      ],
      bonds: [
        { a: 0, b: 1, order: 2 },
        { a: 0, b: 2, order: 2 },
        { a: 0, b: 3, order: 1 },
        { a: 0, b: 4, order: 1 },
        { a: 3, b: 5, order: 1 },
        { a: 4, b: 6, order: 1 },
      ],
    },
  },
  {
    id: "ethanol",
    nameFa: "اتانول",
    nameEn: "Ethanol",
    formula: "C2H6O",
    cid: 702,
    molarMass: 46.069,
    molecule: {
      title: "Ethanol",
      atoms: [
        { element: "C", x: -1.25, y: -0.35, z: 0 },
        { element: "C", x: 0, y: 0.35, z: 0 },
        { element: "O", x: 1.2, y: -0.3, z: 0 },
        { element: "H", x: -1.8, y: 0.5, z: 0.5 },
        { element: "H", x: -1.6, y: -0.9, z: -0.55 },
        { element: "H", x: -0.45, y: 1.05, z: -0.55 },
        { element: "H", x: -0.2, y: 0.75, z: 0.85 },
        { element: "H", x: 1.85, y: 0.35, z: 0.35 },
      ],
      bonds: [
        { a: 0, b: 1, order: 1 },
        { a: 1, b: 2, order: 1 },
        { a: 0, b: 3, order: 1 },
        { a: 0, b: 4, order: 1 },
        { a: 1, b: 5, order: 1 },
        { a: 1, b: 6, order: 1 },
        { a: 2, b: 7, order: 1 },
      ],
    },
  },
];

export function useMoleculePresets(): MoleculePreset[] {
  return useMemo(() => MOLECULE_PRESETS, []);
}

export const ELEMENT_MASSES: Record<string, number> = {
  H: 1.008, Li: 6.94, B: 10.81, C: 12.011, N: 14.007, O: 15.999, F: 18.998,
  Na: 22.99, Mg: 24.305, Si: 28.085, P: 30.974, S: 32.06, Cl: 35.45, K: 39.098,
  Ca: 40.078, Fe: 55.845, Zn: 65.38, Br: 79.904, I: 126.904,
};

export function massFromFormula(formula: string | null | undefined): number | null {
  if (!formula) return null;
  const clean = formula.replace(/[^A-Za-z0-9]/g, "");
  if (!clean) return null;
  const matches = [...clean.matchAll(/([A-Z][a-z]?)(\d*)/g)];
  if (matches.map((m) => m[0]).join("") !== clean) return null;
  let total = 0;
  for (const match of matches) {
    const mass = ELEMENT_MASSES[match[1]];
    if (mass === undefined) return null;
    total += mass * (match[2] ? Number(match[2]) : 1);
  }
  return total;
}

export function formulaFromAtoms(atoms: MoleculeData["atoms"]): string {
  const counts = new Map<string, number>();
  for (const atom of atoms) counts.set(atom.element, (counts.get(atom.element) ?? 0) + 1);
  const order = ["C", "H"].filter((el) => counts.has(el));
  const rest = [...counts.keys()].filter((el) => !order.includes(el)).sort();
  return [...order, ...rest].map((el) => `${el}${counts.get(el)! > 1 ? counts.get(el) : ""}`).join("");
}

export function massFromAtoms(atoms: MoleculeData["atoms"]): number | null {
  let total = 0;
  for (const atom of atoms) {
    const mass = ELEMENT_MASSES[atom.element];
    if (mass === undefined) return null;
    total += mass;
  }
  return total;
}

export interface GraphMetrics {
  heavy: number;
  hetero: number;
  hbd: number;
  hba: number;
  rings: number;
  branches: number;
  bonds: number;
}

/** Real structural indices computed from the molecular graph itself. */
export function graphMetrics(molecule: MoleculeData): GraphMetrics {
  const { atoms, bonds } = molecule;
  const neighbors: number[][] = atoms.map(() => []);
  for (const bond of bonds) {
    if (atoms[bond.a] && atoms[bond.b]) {
      neighbors[bond.a].push(bond.b);
      neighbors[bond.b].push(bond.a);
    }
  }
  const heavyIdx = atoms.map((a, i) => (a.element !== "H" ? i : -1)).filter((i) => i >= 0);
  const hetero = heavyIdx.filter((i) => atoms[i].element !== "C").length;
  let hbd = 0;
  for (const atom of atoms) {
    const idx = atoms.indexOf(atom);
    if (atom.element === "H" && neighbors[idx].some((n) => atoms[n].element === "O" || atoms[n].element === "N")) hbd += 1;
  }
  const hba = heavyIdx.filter((i) => atoms[i].element === "O" || atoms[i].element === "N").length;
  const branches = heavyIdx.filter((i) => neighbors[i].filter((n) => atoms[n].element !== "H").length >= 3).length;
  const seen = new Set<number>();
  let components = 0;
  for (let i = 0; i < atoms.length; i += 1) {
    if (seen.has(i)) continue;
    components += 1;
    const stack = [i];
    seen.add(i);
    while (stack.length) {
      const cur = stack.pop() as number;
      for (const next of neighbors[cur]) {
        if (!seen.has(next)) { seen.add(next); stack.push(next); }
      }
    }
  }
  const rings = Math.max(0, bonds.length - atoms.length + components);
  return { heavy: heavyIdx.length, hetero, hbd, hba, rings, branches, bonds: bonds.length };
}

/** Parse a PubChem MOL/SDF (V2000) block into atoms + bonds (works for 2D and 3D records). */
export function parseSdf(text: string): MoleculeData | null {
  const lines = text.split(/\r?\n/);
  if (lines.length < 5) return null;
  const counts = lines[3];
  let atomCount = parseInt(counts.slice(0, 3), 10);
  let bondCount = parseInt(counts.slice(3, 6), 10);
  if (Number.isNaN(atomCount) || Number.isNaN(bondCount)) {
    const parts = counts.trim().split(/\s+/).map(Number);
    atomCount = parts[0] ?? 0;
    bondCount = parts[1] ?? 0;
  }
  if (!atomCount || lines.length < 4 + atomCount) return null;
  const atoms: MoleculeData["atoms"] = [];
  for (let i = 0; i < atomCount; i += 1) {
    const line = lines[4 + i];
    const x = parseFloat(line.slice(0, 10));
    const y = parseFloat(line.slice(10, 20));
    const z = parseFloat(line.slice(20, 30));
    const element = line.slice(31, 34).trim();
    if (!element || Number.isNaN(x) || Number.isNaN(y)) return null;
    atoms.push({ element, x, y, z: Number.isNaN(z) ? 0 : z });
  }
  const bonds: MoleculeData["bonds"] = [];
  for (let i = 0; i < bondCount; i += 1) {
    const line = lines[4 + atomCount + i] ?? "";
    const a = parseInt(line.slice(0, 3), 10) - 1;
    const b = parseInt(line.slice(3, 6), 10) - 1;
    const order = parseInt(line.slice(6, 9), 10) || 1;
    if (a >= 0 && b >= 0 && a < atomCount && b < atomCount) bonds.push({ a, b, order });
  }
  return { title: lines[0]?.trim() || "Molecule", atoms, bonds };
}
