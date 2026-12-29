import type { ChemicalRecord } from "../types";

const PROPERTY_FIELDS = [
  "MolecularFormula",
  "MolecularWeight",
  "IUPACName",
  "CanonicalSMILES",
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
  if (!response.ok) throw new Error(`PubChem HTTP ${response.status}`);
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
          smiles: (prop.CanonicalSMILES as string) ?? null,
          canonical_smiles: (prop.CanonicalSMILES as string) ?? null,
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

export async function fetchPubChemSdf(identifier: string, inputType = "cid"): Promise<string> {
  const base = pubchemBase();
  const enc = encodeIdentifier(identifier, inputType);
  const value = enc.segment === "name" ? enc.value : encodeURIComponent(enc.value);
  const response = await fetch(`${base}/compound/${enc.segment}/${value}/SDF?record_type=3d`);
  if (!response.ok) throw new Error(`PubChem SDF HTTP ${response.status}`);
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
