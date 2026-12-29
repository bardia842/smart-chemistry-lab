import { useMemo } from "react";
import type { MoleculeData } from "../types";

export interface MoleculePreset {
  id: string;
  nameFa: string;
  nameEn: string;
  formula: string;
  molecule: MoleculeData;
}

export const MOLECULE_PRESETS: MoleculePreset[] = [
  {
    id: "water",
    nameFa: "آب",
    nameEn: "Water",
    formula: "H2O",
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
