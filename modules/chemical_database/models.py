from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Chemical:
    cid: Optional[int] = None
    name: str = ""
    molecular_formula: Optional[str] = None
    molecular_weight: Optional[float] = None
    iupac_name: Optional[str] = None
    canonical_smiles: Optional[str] = None
    isomeric_smiles: Optional[str] = None
    inchi: Optional[str] = None
    inchi_key: Optional[str] = None
    exact_mass: Optional[float] = None
    monoisotopic_mass: Optional[float] = None
    tpsa: Optional[float] = None
    complexity: Optional[float] = None
    formal_charge: Optional[int] = None
    hbond_donor_count: Optional[int] = None
    hbond_acceptor_count: Optional[int] = None
    heavy_atom_count: Optional[int] = None
    cas_number: Optional[str] = None
    synonyms: list = field(default_factory=list)
    source: str = "PubChem"
    confidence: str = "verified"
    safety: dict = field(default_factory=dict)

    def display_title(self) -> str:
        return self.iupac_name or self.name or (self.molecular_formula or "Unknown")

    def short_summary(self) -> str:
        parts = []
        if self.molecular_formula:
            parts.append(self.molecular_formula)
        if self.molecular_weight is not None:
            parts.append(f"{self.molecular_weight:.2f} g/mol")
        if self.cas_number:
            parts.append(f"CAS {self.cas_number}")
        return " · ".join(parts)


@dataclass
class Material:
    id: Optional[int] = None
    name: str = ""
    formula: Optional[str] = None
    smiles: Optional[str] = None
    molar_mass: Optional[float] = None
    category: str = "other"
    is_acid: bool = False
    is_base: bool = False
    ka: Optional[float] = None
    kb: Optional[float] = None
    color: str = "#4aa3ff"
    hazard: str = ""
    source: str = "user"
    confidence: str = "proposed"
    active: bool = True

    def dissociation_constant(self) -> Optional[float]:
        return self.ka if self.ka is not None else self.kb
