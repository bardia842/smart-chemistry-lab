export type PageKey =
  | "dashboard"
  | "lab"
  | "pubchem"
  | "materials"
  | "molecule"
  | "assistant"
  | "history"
  | "reports"
  | "settings";

export type Lang = "fa" | "en";
export type ThemeMode = "dark" | "light" | "system";
export type ResolvedTheme = "dark" | "light";

export interface AppSettings {
  lang: Lang;
  theme: ThemeMode;
  aiMode: "engine" | "openai" | "local";
  aiUrl: string;
  aiModel: string;
  aiKey: string;
  pubchemBase: string;
}

export interface ChemicalRecord {
  cid?: number | null;
  name: string;
  formula?: string | null;
  molecular_formula?: string | null;
  molar_mass?: number | null;
  molecular_weight?: number | null;
  iupac_name?: string | null;
  smiles?: string | null;
  canonical_smiles?: string | null;
  isomeric_smiles?: string | null;
  inchi?: string | null;
  inchi_key?: string | null;
  inchikey?: string | null;
  cas?: string | null;
  cas_number?: string | null;
  exact_mass?: number | null;
  monoisotopic_mass?: number | null;
  tpsa?: number | null;
  complexity?: number | null;
  charge?: number | null;
  formal_charge?: number | null;
  h_bond_donors?: number | null;
  hbond_donor_count?: number | null;
  h_bond_acceptors?: number | null;
  hbond_acceptor_count?: number | null;
  heavy_atoms?: number | null;
  heavy_atom_count?: number | null;
  xlogp?: number | null;
  rotatable_bonds?: number | null;
  covalent_units?: number | null;
  isotope_atoms?: number | null;
  atom_stereo_count?: number | null;
  defined_atom_stereo_count?: number | null;
  undefined_atom_stereo_count?: number | null;
  bond_stereo_count?: number | null;
  defined_bond_stereo_count?: number | null;
  undefined_bond_stereo_count?: number | null;
  synonyms?: string[];
  source?: string;
  confidence?: string;
  safety?: Record<string, unknown>;
}

export interface MaterialRecord {
  id: number;
  name: string;
  formula: string;
  smiles: string;
  molar_mass: number | null;
  category: string;
  is_acid: boolean;
  is_base: boolean;
  ka: number | null;
  kb: number | null;
  color: string;
  hazard: string;
  source: string;
  confidence: string;
}

export interface LabSpecInput {
  name: string;
  concentration: number;
  volume_ml?: number;
  kind: string;
  kas: number[];
  protons: number;
  kb?: number | null;
  hydroxides?: number;
}

export interface LabState {
  ph: number;
  ph_display?: string;
  added_ml: number;
  equivalence_ml: number;
  equivalence_ph: number;
  acid_name: string;
  base_name: string;
  liquid_color: string;
  indicator_color: string;
  beaker_fill_fraction: number;
  beaker_volume_ml: number;
  burette_remaining_ml: number;
  temperature_c: number;
  stirrer_on: boolean;
  stirrer_rpm: number;
  hotplate_on: boolean;
  hotplate_temperature_c: number;
  indicator: string;
  measurements?: Array<{ volume_ml: number; ph: number }> | [number, number][];
}

export interface TitrationCurve {
  volumes: number[];
  ph: number[];
  equivalence_ml: number;
  equivalence_ph: number;
}

export interface LabResult {
  state: LabState;
  curve: TitrationCurve;
}

export interface ExperimentContext {
  acid_name?: string;
  acid_concentration?: number;
  acid_volume_ml?: number;
  acid_kind?: string;
  acid_kas?: number[];
  acid_protons?: number;
  base_name?: string;
  base_concentration?: number;
  base_volume_ml?: number;
  base_kind?: string;
  base_kb?: number | null;
  base_hydroxides?: number;
  temperature_c?: number;
  indicator?: string;
  measured_ph?: number;
  equivalence_volume_ml?: number;
  [key: string]: unknown;
}

export interface ExperimentSummary {
  id: number;
  name: string;
  created_at?: string;
  context?: ExperimentContext;
  points_count?: number;
  last_ph?: number | null;
}

export interface ExperimentDetail {
  project?: { id?: number; name?: string; created_at?: string };
  context: ExperimentContext;
  points: [number, number][] | Array<{ volume_ml: number; ph: number }>;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  time: string;
  error?: boolean;
  errorCode?: string;
}

export interface Atom3D {
  element: string;
  x: number;
  y: number;
  z: number;
  charge?: number;
}

export interface Bond3D {
  a: number;
  b: number;
  order: number;
}

export interface MoleculeData {
  title: string;
  atoms: Atom3D[];
  bonds: Bond3D[];
  cid?: number | null;
  formula?: string | null;
}

export interface DashboardData {
  materials_count: number;
  chemicals_count: number;
  experiments_count: number;
  context: ExperimentContext;
  state: LabState;
  curve: TitrationCurve;
  recent_experiments: ExperimentSummary[];
}

export interface ToastItem {
  id: number;
  title: string;
  message?: string;
  kind: "success" | "error" | "info";
}
