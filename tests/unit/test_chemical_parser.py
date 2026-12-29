from modules.chemical_database.parser import build_chemical, extract_cas, parse_property_table


def sample_property_payload():
    return {
        "PropertyTable": {
            "Properties": [
                {
                    "CID": 999,
                    "MolecularFormula": "H2O4S",
                    "MolecularWeight": "98.079",
                    "IUPACName": "sulfuric acid",
                    "CanonicalSMILES": "OS(=O)(=O)O",
                    "InChIKey": "TESTINCHIKEY",
                    "TPSA": 103.8,
                    "HBondDonorCount": 2,
                    "HBondAcceptorCount": 4,
                }
            ]
        }
    }


def sample_synonyms():
    return {
        "InformationList": {
            "Information": [
                {"Synonym": ["sulfuric acid", "battery acid", "7664-93-9"]}
            ]
        }
    }


def test_parse_property_table_returns_first_row():
    row = parse_property_table(sample_property_payload())
    assert row["CID"] == 999
    assert row["MolecularFormula"] == "H2O4S"


def test_extract_cas_from_synonyms():
    assert extract_cas(["sulfuric acid", "7664-93-9"]) == "7664-93-9"


def test_build_chemical_uses_first_synonym_and_cas():
    chem = build_chemical(None, None, sample_property_payload(), synonym_payload=sample_synonyms())
    assert chem.cid == 999
    assert chem.name == "sulfuric acid"
    assert chem.cas_number == "7664-93-9"
    assert chem.molecular_weight == 98.079
