from database.database_manager import DatabaseManager
from modules.chemical_database.chemical_manager import ChemicalManager


class FakePubChemClient:
    def fetch_properties(self, value, input_type="name", properties=None):
        return {
            "PropertyTable": {
                "Properties": [
                    {
                        "CID": 623,
                        "MolecularFormula": "H2O4S",
                        "MolecularWeight": 98.079,
                        "IUPACName": "sulfuric acid",
                        "CanonicalSMILES": "OS(=O)(=O)O",
                        "IsomericSMILES": "OS(=O)(=O)O",
                        "InChIKey": "TESTINCHIKEY",
                        "ExactMass": 97.9674,
                        "MonoisotopicMass": 97.9674,
                        "TPSA": 103.8,
                        "Complexity": 88.4,
                        "Charge": 0,
                        "HBondDonorCount": 2,
                        "HBondAcceptorCount": 4,
                        "HeavyAtomCount": 7,
                    }
                ]
            }
        }

    def fetch_synonyms(self, value, input_type="name"):
        return {
            "InformationList": {
                "Information": [
                    {"Synonym": ["sulfuric acid", "battery acid", "7664-93-9"]}
                ]
            }
        }

    def fetch_pug_view(self, cid):
        return {
            "Record": {
                "Section": [
                    {
                        "TOCHeading": "Safety and Hazards",
                        "Information": [
                            {
                                "Value": [
                                    {
                                        "StringWithMarkup": [
                                            {"String": "Danger: corrosive and causes severe burns"}
                                        ]
                                    }
                                ]
                            }
                        ],
                    }
                ]
            }
        }

    def fetch_3d_sdf(self, value, input_type="name"):
        return ""

    def fetch_2d_png(self, value, input_type="name"):
        return b""

    def close(self):
        pass


def test_chemical_manager_fetches_parses_and_caches_from_pubchem_shape(tmp_path):
    db = DatabaseManager(str(tmp_path / "pubchem.db"))
    try:
        manager = ChemicalManager(db, client=FakePubChemClient(), enable_safety_fetch=True)
        chem = manager.get_by_name("sulfuric acid")
        assert chem is not None
        assert chem.cid == 623
        assert chem.molecular_formula == "H2O4S"
        assert chem.canonical_smiles == "OS(=O)(=O)O"
        assert chem.cas_number == "7664-93-9"
        assert chem.safety["hazards"]

        cached = db.get_chemical_by_cid(623)
        assert cached is not None
        assert cached.molecular_weight == 98.079
    finally:
        db.close()
