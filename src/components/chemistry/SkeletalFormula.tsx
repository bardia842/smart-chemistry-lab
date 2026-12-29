import { memo } from "react";
import type { MoleculeData } from "../../types";

const ELEMENT_TEXT_COLORS: Record<string, string> = {
  H: "#e2e8f0",
  C: "#9ae6cf",
  N: "#60a5fa",
  O: "#fb7185",
  S: "#fbbf24",
  P: "#fb923c",
  Cl: "#4ade80",
  F: "#a3e635",
  Br: "#f87171",
  I: "#c084fc",
};

const BOND_STROKE = "#9ae6cf";
const POLAR_PARTNERS = new Set(["O", "N", "S", "P"]);

/** Renders a chemical formula with proper subscript numerals, e.g. H₂SO₄. */
export function ChemicalFormula({ formula, className }: { formula: string; className?: string }) {
  const parts = formula.split(/(\d+)/).filter(Boolean);
  return (
    <span className={className} dir="ltr">
      {parts.map((part, index) =>
        /^\d+$/.test(part) ? <sub key={index}>{part}</sub> : <span key={index}>{part}</span>,
      )}
    </span>
  );
}

interface Point {
  x: number;
  y: number;
}

/**
 * Standard skeletal (line-angle) structural formula, following the usual
 * chemistry conventions used by PubChem/RDKit depictions:
 *  - carbon skeleton is drawn as bond lines meeting at unlabeled vertices;
 *  - hydrogens bound to carbon are implicit and are NOT drawn (no C–H clutter);
 *  - heteroatoms (O, N, S, …) and polar hydrogens (O–H, N–H) are labeled;
 *  - single-heavy-atom molecules (H₂O, NH₃, CH₄) draw every atom explicitly.
 * Coordinates come from the official PubChem 2D conformer (PUG REST JSON,
 * `record_type=2d`) when available.
 */
export const SkeletalFormula = memo(function SkeletalFormula({
  molecule,
  className,
}: {
  molecule: MoleculeData;
  className?: string;
}) {
  const { atoms, bonds } = molecule;
  if (atoms.length === 0) {
    return <div className="skeletal-empty">—</div>;
  }

  const neighbors: number[][] = atoms.map(() => []);
  for (const bond of bonds) {
    if (atoms[bond.a] && atoms[bond.b]) {
      neighbors[bond.a].push(bond.b);
      neighbors[bond.b].push(bond.a);
    }
  }
  const heavyCount = atoms.filter((atom) => atom.element !== "H").length;
  const singleHeavy = heavyCount <= 1;

  const drawn = atoms.map((atom, index) => {
    if (singleHeavy) return true;
    if (atom.element !== "H") return true;
    return neighbors[index].some((n) => POLAR_PARTNERS.has(atoms[n].element));
  });

  const labelFor = (index: number): string | null => {
    if (!drawn[index]) return null;
    const element = atoms[index].element;
    if (element === "C") return singleHeavy ? "C" : null;
    return element;
  };

  const points: Array<Point | null> = atoms.map((atom, index) =>
    drawn[index] ? { x: atom.x, y: -atom.y } : null,
  );
  const visiblePoints = points.filter((point): point is Point => point !== null);
  if (visiblePoints.length === 0) {
    return <div className="skeletal-empty">—</div>;
  }

  const pad = 0.85;
  const minX = Math.min(...visiblePoints.map((p) => p.x)) - pad;
  const maxX = Math.max(...visiblePoints.map((p) => p.x)) + pad;
  const minY = Math.min(...visiblePoints.map((p) => p.y)) - pad;
  const maxY = Math.max(...visiblePoints.map((p) => p.y)) + pad;

  const bondLines: Array<{ x1: number; y1: number; x2: number; y2: number; key: string }> = [];
  bonds.forEach((bond, bondIndex) => {
    const p1 = points[bond.a];
    const p2 = points[bond.b];
    if (!p1 || !p2) return;
    const dx = p2.x - p1.x;
    const dy = p2.y - p1.y;
    const len = Math.hypot(dx, dy) || 1;
    const ux = dx / len;
    const uy = dy / len;
    const px = -uy;
    const py = ux;
    const order = Math.max(1, Math.min(3, bond.order || 1));
    const offsets = order === 3 ? [-0.14, 0, 0.14] : order === 2 ? [-0.09, 0.09] : [0];
    const baseShrink = order === 1 ? 0.03 : 0.1;
    const shrinkA = Math.min(len * 0.35, (labelFor(bond.a) ? 0.3 : baseShrink * len));
    const shrinkB = Math.min(len * 0.35, (labelFor(bond.b) ? 0.3 : baseShrink * len));
    for (const offset of offsets) {
      bondLines.push({
        key: `${bondIndex}-${offset}`,
        x1: p1.x + ux * shrinkA + px * offset,
        y1: p1.y + uy * shrinkA + py * offset,
        x2: p2.x - ux * shrinkB + px * offset,
        y2: p2.y - uy * shrinkB + py * offset,
      });
    }
  });

  return (
    <svg
      className={`skeletal-svg ${className ?? ""}`}
      viewBox={`${minX} ${minY} ${maxX - minX} ${maxY - minY}`}
      preserveAspectRatio="xMidYMid meet"
      role="img"
      aria-label={molecule.title}
      style={{ width: "100%", height: "100%", display: "block" }}
    >
      {bondLines.map((line) => (
        <line
          key={line.key}
          x1={line.x1}
          y1={line.y1}
          x2={line.x2}
          y2={line.y2}
          stroke={BOND_STROKE}
          strokeWidth={0.085}
          strokeLinecap="round"
        />
      ))}
      {atoms.map((atom, index) => {
        const point = points[index];
        if (!point) return null;
        const label = labelFor(index);
        if (!label) {
          return <circle key={index} cx={point.x} cy={point.y} r={0.075} fill={BOND_STROKE} />;
        }
        const color = ELEMENT_TEXT_COLORS[atom.element] ?? "#e2e8f0";
        const isHydrogen = atom.element === "H";
        return (
          <g key={index}>
            <circle
              cx={point.x}
              cy={point.y}
              r={isHydrogen ? 0.24 : 0.3}
              fill="rgba(4, 18, 14, 0.94)"
              stroke={color}
              strokeWidth={0.045}
            />
            <text
              x={point.x}
              y={point.y + 0.02}
              textAnchor="middle"
              dominantBaseline="central"
              fill={color}
              fontSize={isHydrogen ? 0.34 : atom.element.length > 1 ? 0.34 : 0.42}
              fontWeight={700}
              fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
            >
              {label}
              {atom.charge ? (
                <tspan dy="-0.22em" fontSize="0.55em">
                  {atom.charge > 0 ? `+${atom.charge > 1 ? atom.charge : ""}` : atom.charge === -1 ? "−" : `${atom.charge}`}
                </tspan>
              ) : null}
            </text>
          </g>
        );
      })}
    </svg>
  );
});
