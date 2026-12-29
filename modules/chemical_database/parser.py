import json
import re

from .models import Chemical

CAS_PATTERN = re.compile(r"^\d{1,7}-\d{2}-\d$")

PROPERTY_MAP = {
    "CID": ("cid", int),
    "MolecularFormula": ("molecular_formula", str),
    "MolecularWeight": ("molecular_weight", float),
    "IUPACName": ("iupac_name", str),
    "CanonicalSMILES": ("canonical_smiles", str),
    "ConnectivitySMILES": ("canonical_smiles", str),
    "SMILES": ("canonical_smiles", str),
    "IsomericSMILES": ("isomeric_smiles", str),
    "InChI": ("inchi", str),
    "InChIKey": ("inchi_key", str),
    "ExactMass": ("exact_mass", float),
    "MonoisotopicMass": ("monoisotopic_mass", float),
    "TPSA": ("tpsa", float),
    "Complexity": ("complexity", float),
    "Charge": ("formal_charge", int),
    "HBondDonorCount": ("hbond_donor_count", int),
    "HBondAcceptorCount": ("hbond_acceptor_count", int),
    "HeavyAtomCount": ("heavy_atom_count", int),
}


def parse_property_table(payload: dict) -> dict:
    if not isinstance(payload, dict):
        return {}
    table = payload.get("PropertyTable") or {}
    props = table.get("Properties") or []
    if not props:
        return {}
    return dict(props[0])


def normalize_properties(raw: dict) -> dict:
    out = {}
    for api_key, (field_name, cast) in PROPERTY_MAP.items():
        if api_key in raw and raw[api_key] not in (None, ""):
            try:
                out[field_name] = cast(raw[api_key])
            except (ValueError, TypeError):
                out[field_name] = raw[api_key]
    return out


def parse_synonyms(payload: dict) -> list:
    if not isinstance(payload, dict):
        return []
    table = payload.get("InformationList") or {}
    items = table.get("Information") or []
    synonyms = []
    for item in items:
        for key in ("Synonym", "Synonyms", "Name"):
            if key in item:
                value = item[key]
                if isinstance(value, list):
                    synonyms.extend([str(v) for v in value])
                else:
                    synonyms.append(str(value))
    merged = []
    for s in synonyms:
        if s not in merged:
            merged.append(s)
    return merged


def extract_cas(synonyms: list) -> str | None:
    for s in synonyms:
        if CAS_PATTERN.match(s.strip()):
            return s.strip()
    return None


def parse_pug_view_safety(payload: dict) -> dict:
    result = {"ghs": [], "hazards": [], "sections": []}
    record = payload.get("Record") if isinstance(payload, dict) else None
    if not record:
        return result
    sections = record.get("Section") or []
    for section in sections:
        heading = section.get("TOCHeading", "")
        result["sections"].append(heading)
        for info in section.get("Information") or []:
            for val in info.get("Value") or []:
                strings = val.get("StringWithMarkup") or []
                for st in strings:
                    text = st.get("String", "")
                    if "GHS" in heading or "Hazard" in heading or "Safety" in heading:
                        if text:
                            result["hazards"].append(text)
        for sub in section.get("Section") or []:
            sub_heading = sub.get("TOCHeading", "")
            for info in sub.get("Information") or []:
                for val in info.get("Value") or []:
                    strings = val.get("StringWithMarkup") or []
                    for st in strings:
                        text = st.get("String", "")
                        if "GHS" in sub_heading and text:
                            result["ghs"].append(text)
    return result


def build_chemical(cid, name, property_payload, synonym_payload=None, safety=None) -> Chemical:
    raw = parse_property_table(property_payload)
    norm = normalize_properties(raw)
    if cid is not None:
        norm["cid"] = int(cid)
    if name:
        norm.setdefault("name", name)
    chem = Chemical(**norm)
    if synonym_payload is not None:
        syns = parse_synonyms(synonym_payload)
        chem.synonyms = syns
        chem.cas_number = extract_cas(syns)
        if not chem.name and syns:
            chem.name = syns[0]
    if safety is not None:
        chem.safety = safety
    return chem


def chemical_to_json(chem: Chemical) -> str:
    return json.dumps(chem.__dict__, ensure_ascii=False, default=str)


def chemical_from_json(data: str) -> Chemical:
    return Chemical(**json.loads(data))
