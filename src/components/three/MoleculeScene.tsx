import { OrbitControls } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import * as THREE from "three";
import type { Atom3D, Bond3D, MoleculeData } from "../../types";

export type MoleculeRepresentation = "ball-stick" | "spacefill" | "stick";

const ELEMENT_COLORS: Record<string, string> = {
  H: "#f8fafc",
  C: "#334155",
  N: "#2563eb",
  O: "#dc2626",
  S: "#eab308",
  P: "#f97316",
  Cl: "#22c55e",
  Br: "#991b1b",
  F: "#65a30d",
  I: "#7c3aed",
  Na: "#8b5cf6",
  K: "#9333ea",
  Ca: "#64748b",
  Fe: "#ea580c",
  Zn: "#3b82f6",
};

const COVALENT_RADII: Record<string, number> = {
  H: 0.31,
  C: 0.76,
  N: 0.71,
  O: 0.66,
  S: 1.05,
  P: 1.07,
  Cl: 1.02,
  Br: 1.2,
  F: 0.57,
  I: 1.39,
};

const VDW_RADII: Record<string, number> = {
  H: 1.09,
  C: 1.7,
  N: 1.55,
  O: 1.52,
  S: 1.8,
  P: 1.8,
  Cl: 1.75,
  Br: 1.85,
  F: 1.47,
  I: 1.98,
};

function atomRadius(atom: Atom3D, representation: MoleculeRepresentation): number {
  if (representation === "spacefill") return Math.max(0.42, (VDW_RADII[atom.element] ?? 1.5) * 0.52);
  if (representation === "stick") return 0.19;
  return Math.max(0.24, (COVALENT_RADII[atom.element] ?? 0.77) * 0.62);
}

function bondTransforms(atoms: Atom3D[], bond: Bond3D) {
  const a = atoms[bond.a];
  const b = atoms[bond.b];
  if (!a || !b) return [];
  const va = new THREE.Vector3(a.x, a.y, a.z);
  const vb = new THREE.Vector3(b.x, b.y, b.z);
  const mid = va.clone().add(vb).multiplyScalar(0.5);
  const direction = vb.clone().sub(va);
  const length = Math.max(0.001, direction.length());
  const quaternion = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), direction.clone().normalize());
  const offsets = bond.order >= 3 ? [-0.09, 0, 0.09] : bond.order === 2 ? [-0.07, 0.07] : [0];
  let side = new THREE.Vector3(1, 0, 0);
  if (Math.abs(direction.clone().normalize().dot(side)) > 0.85) side = new THREE.Vector3(0, 0, 1);
  const perpendicular = new THREE.Vector3().crossVectors(direction.clone().normalize(), side).normalize();
  return offsets.map((offset) => ({
    position: mid.clone().add(perpendicular.clone().multiplyScalar(offset)),
    quaternion,
    length,
  }));
}

function normalizeAtoms(atoms: Atom3D[]): Atom3D[] {
  if (atoms.length === 0) return atoms;
  const center = atoms.reduce(
    (acc, atom) => ({ x: acc.x + atom.x / atoms.length, y: acc.y + atom.y / atoms.length, z: acc.z + atom.z / atoms.length }),
    { x: 0, y: 0, z: 0 },
  );
  const centered = atoms.map((atom) => ({ ...atom, x: atom.x - center.x, y: atom.y - center.y, z: atom.z - center.z }));
  const maxAbs = Math.max(0.001, ...centered.flatMap((atom) => [Math.abs(atom.x), Math.abs(atom.y), Math.abs(atom.z)]));
  const scale = 1.65 / maxAbs;
  return centered.map((atom) => ({ ...atom, x: atom.x * scale, y: atom.y * scale, z: atom.z * scale }));
}

export function MoleculeModel({
  molecule,
  representation,
  autoRotate,
}: {
  molecule: MoleculeData;
  representation: MoleculeRepresentation;
  autoRotate: boolean;
}) {
  const group = useRef<THREE.Group | null>(null);
  const atoms = useMemo(() => normalizeAtoms(molecule.atoms), [molecule.atoms]);
  const bonds = useMemo(() => molecule.bonds.flatMap((bond) => bondTransforms(atoms, bond)), [atoms, molecule.bonds]);

  useFrame((_, delta) => {
    if (group.current && autoRotate) group.current.rotation.y += delta * 0.55;
  });

  return (
    <group ref={group}>
      {atoms.map((atom, index) => (
        <mesh key={index} position={[atom.x, atom.y, atom.z]}>
          <sphereGeometry args={[atomRadius(atom, representation), 36, 24]} />
          <meshStandardMaterial
            color={ELEMENT_COLORS[atom.element] ?? "#94a3b8"}
            roughness={atom.element === "H" ? 0.45 : 0.28}
            metalness={0.05}
          />
        </mesh>
      ))}
      {representation !== "spacefill"
        ? bonds.map((bond, index) => (
            <mesh key={index} position={bond.position} quaternion={bond.quaternion}>
              <cylinderGeometry args={[representation === "stick" ? 0.15 : 0.085, representation === "stick" ? 0.15 : 0.085, bond.length, 14]} />
              <meshStandardMaterial color="#cbd5e1" roughness={0.35} metalness={0.15} />
            </mesh>
          ))
        : null}
    </group>
  );
}

export function MoleculeScene({
  molecule,
  representation,
  autoRotate,
}: {
  molecule: MoleculeData;
  representation: MoleculeRepresentation;
  autoRotate: boolean;
}) {
  return (
    <>
      <ambientLight intensity={0.85} />
      <directionalLight position={[4, 5, 4]} intensity={1.7} />
      <directionalLight position={[-4, 2, -4]} intensity={0.6} />
      <pointLight position={[0, 2, 3]} intensity={8} />
      <OrbitControls makeDefault enableDamping dampingFactor={0.08} minDistance={2.2} maxDistance={12} />
      <MoleculeModel molecule={molecule} representation={representation} autoRotate={autoRotate} />
    </>
  );
}

export function elementLegend(): Array<{ element: string; color: string }> {
  return Object.entries(ELEMENT_COLORS).map(([element, color]) => ({ element, color }));
}
