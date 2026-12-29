import type { Atom3D, Bond3D, MoleculeData } from "../types";

export function parseSdf(text: string, title = ""): MoleculeData {
  const lines = text.split(/\r?\n/);
  const counts = lines.find((line) => /^\s*\d+\s+\d+\s+\d+/.test(line)) ?? "";
  const parts = counts.trim().split(/\s+/).map((v) => Number(v));
  const atomCount = parts[0] || 0;
  const start = lines.indexOf(counts);
  const atoms: Atom3D[] = [];
  for (let i = 0; i < atomCount; i += 1) {
    const line = lines[start + 1 + i] ?? "";
    const fields = line.trim().split(/\s+/);
    atoms.push({
      x: Number(fields[0]) || 0,
      y: Number(fields[1]) || 0,
      z: Number(fields[2]) || 0,
      element: fields[3] || "C",
    });
  }
  const bonds: Bond3D[] = [];
  for (let i = 0; i < atomCount + 24 && start + 1 + atomCount + i < lines.length; i += 1) {
    const line = lines[start + 1 + atomCount + i] ?? "";
    const fields = line.trim().split(/\s+/).map((v) => Number(v));
    if (fields.length < 3 || Number.isNaN(fields[0])) break;
    const a = fields[0] - 1;
    const b = fields[1] - 1;
    if (a < 0 || b < 0 || a >= atoms.length || b >= atoms.length) continue;
    bonds.push({ a, b, order: fields[2] || 1 });
  }
  return { title: title || lines[0]?.trim() || "PubChem", atoms, bonds };
}
