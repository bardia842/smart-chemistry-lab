import type { ChemicalRecord, MoleculeData } from "../types";

const PROPERTY_FIELDS = [
  "MolecularFormula",
  "MolecularWeight",
  "IUPACName",
  "CanonicalSMILES",
  "ConnectivitySMILES",
  "IsomericSMILES",
  "InChI",
  "InChIKey",
  "ExactMass",
  "MonoisotopicMass",
  "TPSA",
  "Complexity",
  "Charge",
  "HBondDonorCount",
  "HBondAcceptorCount",
  "HeavyAtomCount",
  "XLogP",
  "RotatableBondCount",
  "Title",
  "CovalentUnitCount",
  "IsotopeAtomCount",
  "AtomStereoCount",
  "DefinedAtomStereoCount",
  "UndefinedAtomStereoCount",
  "BondStereoCount",
  "DefinedBondStereoCount",
  "UndefinedBondStereoCount",
].join(",");

export function pubchemBase(): string {
  try {
    const raw = window.localStorage.getItem("scl-settings-v2");
    if (raw) {
      const parsed = JSON.parse(raw) as { pubchemBase?: string };
      if (parsed.pubchemBase) return parsed.pubchemBase.replace(/\/$/, "");
    }
  } catch {
    return "https://pubchem.ncbi.nlm.nih.gov/rest/pug";
  }
  return "https://pubchem.ncbi.nlm.nih.gov/rest/pug";
}

function encodeIdentifier(value: string, inputType: string): { segment: string; value: string } {
  const clean = value.trim();
  if (inputType === "cid" || /^\d+$/.test(clean)) return { segment: "cid", value: clean };
  if (inputType === "smiles") return { segment: "fastidentity", value };
  if (inputType === "inchi") return { segment: "inchi", value };
  if (inputType === "formula") return { segment: "formula", value: clean };
  return { segment: "name", value: encodeURIComponent(clean) };
}

async function fetchJson(url: string): Promise<unknown> {
  const response = await fetch(url, { headers: { Accept: "application/json" } });
  if (!response.ok) {
    if (response.status === 404) throw new Error("PubChem: نتیجه‌ای یافت نشد (404) / No results found (404)");
    if (response.status === 429 || response.status === 503)
      throw new Error(`PubChem موقتاً در دسترس نیست (HTTP ${response.status})؛ چند ثانیه دیگر دوباره تلاش کنید / temporarily unavailable — retry in a few seconds`);
    throw new Error(`PubChem HTTP ${response.status}`);
  }
  return response.json();
}

export async function searchPubChem(query: string, inputType = "auto"): Promise<ChemicalRecord[]> {
  const term = query.trim();
  if (!term) return [];
  const base = pubchemBase();
  let cids: number[] = [];
  if (inputType === "cid" || /^\d+$/.test(term)) {
    cids = [Number(term)];
  } else if (inputType === "formula") {
    const data = (await fetchJson(
      `${base}/compound/formula/${encodeURIComponent(term)}/cids/JSON?MaxRecords=10`,
    )) as { IdentifierList?: { CID?: number[] } };
    cids = data.IdentifierList?.CID ?? [];
  } else {
    const enc = encodeIdentifier(term, inputType === "auto" ? "name" : inputType);
    const data = (await fetchJson(
      `${base}/compound/${enc.segment}/${enc.value}/cids/JSON?MaxRecords=10`,
    )) as { IdentifierList?: { CID?: number[] } };
    cids = data.IdentifierList?.CID ?? [];
  }
  if (cids.length === 0) return [];
  const records = await Promise.all<ChemicalRecord | null>(
    cids.slice(0, 8).map(async (cid) => {
      try {
        const [propData, synData] = await Promise.all([
          fetchJson(`${base}/compound/cid/${cid}/property/${PROPERTY_FIELDS}/JSON`),
          fetchJson(`${base}/compound/cid/${cid}/synonyms/JSON`),
        ]);
        const propObj = propData as { PropertyTable?: { Properties?: Array<Record<string, unknown>> } };
        const prop = propObj.PropertyTable?.Properties?.[0] ?? {};
        const synObj = synData as { InformationList?: { Information?: Array<{ Synonym?: string[] }> } };
        const synonyms = synObj.InformationList?.Information?.[0]?.Synonym ?? [];
        const cas = synonyms.find((s) => /^\d{2,7}-\d{2}-\d$/.test(s)) ?? null;
        return {
          cid,
          name: synonyms[0] ?? String(prop.IUPACName ?? cid),
          formula: (prop.MolecularFormula as string) ?? null,
          molar_mass: Number(prop.MolecularWeight ?? 0) || null,
          iupac_name: (prop.IUPACName as string) ?? null,
          smiles: (prop.ConnectivitySMILES as string) ?? (prop.CanonicalSMILES as string) ?? (prop.SMILES as string) ?? null,
          canonical_smiles: (prop.ConnectivitySMILES as string) ?? (prop.CanonicalSMILES as string) ?? (prop.SMILES as string) ?? null,
          isomeric_smiles: (prop.IsomericSMILES as string) ?? null,
          inchi: (prop.InChI as string) ?? null,
          inchi_key: (prop.InChIKey as string) ?? null,
          inchikey: (prop.InChIKey as string) ?? null,
          exact_mass: Number(prop.ExactMass ?? 0) || null,
          monoisotopic_mass: Number(prop.MonoisotopicMass ?? 0) || null,
          tpsa: Number(prop.TPSA ?? 0) || null,
          complexity: Number(prop.Complexity ?? 0) || null,
          charge: Number(prop.Charge ?? 0) || null,
          h_bond_donors: Number(prop.HBondDonorCount ?? 0) || null,
          h_bond_acceptors: Number(prop.HBondAcceptorCount ?? 0) || null,
          heavy_atoms: Number(prop.HeavyAtomCount ?? 0) || null,
          xlogp: prop.XLogP !== undefined && prop.XLogP !== null ? Number(prop.XLogP) : null,
          rotatable_bonds: Number(prop.RotatableBondCount ?? 0) || null,
          covalent_units: Number(prop.CovalentUnitCount ?? 0) || null,
          isotope_atoms: Number(prop.IsotopeAtomCount ?? 0) || null,
          atom_stereo_count: Number(prop.AtomStereoCount ?? 0) || null,
          defined_atom_stereo_count: Number(prop.DefinedAtomStereoCount ?? 0) || null,
          undefined_atom_stereo_count: Number(prop.UndefinedAtomStereoCount ?? 0) || null,
          bond_stereo_count: Number(prop.BondStereoCount ?? 0) || null,
          defined_bond_stereo_count: Number(prop.DefinedBondStereoCount ?? 0) || null,
          undefined_bond_stereo_count: Number(prop.UndefinedBondStereoCount ?? 0) || null,
          cas,
          cas_number: cas,
          synonyms: synonyms.slice(0, 12),
          source: "PubChem",
        };
      } catch {
        return null;
      }
    }),
  );
  return records.filter((r): r is ChemicalRecord => r !== null);
}

export async function fetchPubChemSdf(identifier: string, inputType = "cid", recordType = "3d"): Promise<string> {
  const base = pubchemBase();
  const enc = encodeIdentifier(identifier, inputType);
  const value = enc.segment === "name" ? enc.value : encodeURIComponent(enc.value);
  const response = await fetch(`${base}/compound/${enc.segment}/${value}/SDF?record_type=${recordType}`);
  if (!response.ok) {
    if (response.status === 429 || response.status === 503)
      throw new Error(`PubChem موقتاً در دسترس نیست (HTTP ${response.status})؛ چند ثانیه دیگر دوباره تلاش کنید / temporarily unavailable — retry in a few seconds`);
    throw new Error(`PubChem SDF HTTP ${response.status}`);
  }
  return response.text();
}

export async function fetchPubChemSafety(cid: number): Promise<Record<string, unknown>> {
  const base = pubchemBase();
  try {
    const data = (await fetchJson(`${base}/compound/cid/${cid}/JSON`)) as Record<string, unknown>;
    void data;
    return { available: true, cid, hazards: [], ghs: [], note: "PubChem record linked" };
  } catch {
    return { available: false, cid, hazards: [], ghs: [] };
  }
}

export interface PubChemProperties {
  cid: number;
  title: string | null;
  iupac: string | null;
  canonicalSmiles: string | null;
  isomericSmiles: string | null;
  inchi: string | null;
  inchiKey: string | null;
  exactMass: number | null;
  monoisotopicMass: number | null;
  complexity: number | null;
  charge: number | null;
  covalentUnits: number | null;
  isotopeAtoms: number | null;
  atomStereoCount: number | null;
  definedAtomStereoCount: number | null;
  undefinedAtomStereoCount: number | null;
  bondStereoCount: number | null;
  definedBondStereoCount: number | null;
  undefinedBondStereoCount: number | null;
  formula: string | null;
  molarMass: number | null;
  tpsa: number | null;
  xlogp: number | null;
  hbd: number | null;
  hba: number | null;
  heavy: number | null;
  rotatable: number | null;
}

/** Real physicochemical properties straight from PubChem PUG REST. */
export async function fetchPubChemProperties(cid: number): Promise<PubChemProperties | null> {
  try {
    const base = pubchemBase();
    const data = (await fetchJson(`${base}/compound/cid/${cid}/property/${PROPERTY_FIELDS}/JSON`)) as {
      PropertyTable?: { Properties?: Array<Record<string, unknown>> };
    };
    const prop = data.PropertyTable?.Properties?.[0];
    if (!prop) return null;
    const num = (key: string): number | null =>
      prop[key] !== undefined && prop[key] !== null ? Number(prop[key]) : null;
    return {
      cid,
      title: (prop.Title as string) ?? null,
      canonicalSmiles: (prop.ConnectivitySMILES as string) ?? (prop.CanonicalSMILES as string) ?? (prop.SMILES as string) ?? null,
      isomericSmiles: (prop.IsomericSMILES as string) ?? null,
      inchi: (prop.InChI as string) ?? null,
      inchiKey: (prop.InChIKey as string) ?? null,
      exactMass: num("ExactMass"),
      monoisotopicMass: num("MonoisotopicMass"),
      complexity: num("Complexity"),
      charge: num("Charge"),
      covalentUnits: num("CovalentUnitCount"),
      isotopeAtoms: num("IsotopeAtomCount"),
      atomStereoCount: num("AtomStereoCount"),
      definedAtomStereoCount: num("DefinedAtomStereoCount"),
      undefinedAtomStereoCount: num("UndefinedAtomStereoCount"),
      bondStereoCount: num("BondStereoCount"),
      definedBondStereoCount: num("DefinedBondStereoCount"),
      undefinedBondStereoCount: num("UndefinedBondStereoCount"),
      iupac: (prop.IUPACName as string) ?? null,
      formula: (prop.MolecularFormula as string) ?? null,
      molarMass: num("MolecularWeight"),
      tpsa: num("TPSA"),
      xlogp: num("XLogP"),
      hbd: num("HBondDonorCount"),
      hba: num("HBondAcceptorCount"),
      heavy: num("HeavyAtomCount"),
      rotatable: num("RotatableBondCount"),
    };
  } catch {
    return null;
  }
}

const ELEMENT_BY_Z: Record<number, string> = {
  1: "H", 2: "He", 3: "Li", 4: "Be", 5: "B", 6: "C", 7: "N", 8: "O", 9: "F",
  10: "Ne", 11: "Na", 12: "Mg", 13: "Al", 14: "Si", 15: "P", 16: "S", 17: "Cl",
  18: "Ar", 19: "K", 20: "Ca", 26: "Fe", 29: "Cu", 30: "Zn", 35: "Br", 36: "Kr",
  47: "Ag", 53: "I", 74: "W", 78: "Pt", 79: "Au", 80: "Hg", 82: "Pb",
};

/**
 * Parse a PubChem PUG REST JSON record (PC_Compound) into atoms + bonds.
 * The JSON layout is columnar: atoms {aid[], element[] (atomic numbers)},
 * bonds {aid1[], aid2[], order[]}, coords[0] {aid[], conformers[{x[], y[], z[]}]}.
 */
export function parsePubChemJson(payload: unknown): MoleculeData | null {
  const compounds = (payload as { PC_Compounds?: Array<Record<string, unknown>> } | null)?.PC_Compounds;
  const rec = compounds?.[0];
  if (!rec) return null;
  const atomsBlock = rec.atoms as { aid?: number[]; element?: number[] } | undefined;
  const aids = atomsBlock?.aid ?? [];
  const elements = atomsBlock?.element ?? [];
  if (aids.length === 0 || aids.length !== elements.length) return null;
  const coordsBlock = (rec.coords as Array<Record<string, unknown>> | undefined)?.[0];
  const coordAids = (coordsBlock?.aid as number[] | undefined) ?? aids;
  const conformer = (coordsBlock?.conformers as Array<Record<string, unknown>> | undefined)?.[0] ?? {};
  const xs = (conformer.x as number[] | undefined) ?? [];
  const ys = (conformer.y as number[] | undefined) ?? [];
  const zs = (conformer.z as number[] | undefined) ?? [];
  const pos = new Map<number, { x: number; y: number; z: number }>();
  coordAids.forEach((aid, i) => {
    pos.set(aid, { x: xs[i] ?? 0, y: ys[i] ?? 0, z: zs[i] ?? 0 });
  });
  const charges = new Map<number, number>();
  for (const item of (rec.charge as Array<{ aid?: number; value?: number }> | undefined) ?? []) {
    if (typeof item.aid === "number") charges.set(item.aid, item.value ?? 0);
  }
  const cid = (rec.id as { id?: { cid?: number } } | undefined)?.id?.cid ?? null;
  const aidToIndex = new Map<number, number>();
  const atoms: MoleculeData["atoms"] = aids.map((aid, i) => {
    aidToIndex.set(aid, i);
    const p = pos.get(aid) ?? { x: 0, y: 0, z: 0 };
    return { element: ELEMENT_BY_Z[elements[i]] ?? "C", x: p.x, y: p.y, z: p.z, charge: charges.get(aid) ?? 0 };
  });
  const bondsBlock = rec.bonds as { aid1?: number[]; aid2?: number[]; order?: number[] } | undefined;
  const bonds: MoleculeData["bonds"] = [];
  (bondsBlock?.aid1 ?? []).forEach((a1, i) => {
    const a = aidToIndex.get(a1);
    const b = aidToIndex.get(bondsBlock?.aid2?.[i] ?? -1);
    if (a !== undefined && b !== undefined) {
      bonds.push({ a, b, order: bondsBlock?.order?.[i] ?? 1 });
    }
  });
  return { title: cid ? String(cid) : "", cid, atoms, bonds };
}

/** Fetch a full compound record as JSON from PubChem PUG REST (record_type 2d or 3d). */
export async function fetchPubChemMoleculeJson(
  identifier: string,
  inputType = "cid",
  recordType: "2d" | "3d" = "2d",
): Promise<MoleculeData | null> {
  try {
    const base = pubchemBase();
    const enc = encodeIdentifier(identifier, inputType);
    const value = enc.segment === "name" ? enc.value : encodeURIComponent(enc.value);
    const data = await fetchJson(`${base}/compound/${enc.segment}/${value}/JSON?record_type=${recordType}`);
    return parsePubChemJson(data);
  } catch {
    return null;
  }
}
