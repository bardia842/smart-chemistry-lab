from modules.visualization.molecular_view import parse_pubchem_json


def sample_payload():
    return {
        "PC_Compounds": [
            {
                "id": {"id": {"cid": 2519}},
                "atoms": {"aid": [1, 2, 3], "element": [8, 7, 6]},
                "bonds": {"aid1": [1, 2], "aid2": [2, 3], "order": [1, 2]},
                "coords": [
                    {
                        "aid": [1, 2, 3],
                        "conformers": [{"x": [0.0, 1.4, 2.8], "y": [0.0, 0.5, 0.0]}],
                    }
                ],
                "charge": [{"aid": 1, "value": -1}, {"aid": 2, "value": 1}],
            }
        ]
    }


def test_parse_pubchem_json_atoms_bonds_coords_charges():
    mol = parse_pubchem_json(sample_payload())
    assert mol is not None
    assert mol.cid == 2519
    assert [atom.element for atom in mol.atoms] == ["O", "N", "C"]
    assert mol.atoms[0].charge == -1
    assert mol.atoms[1].charge == 1
    assert mol.atoms[2].charge == 0
    assert [(bond.a, bond.b, bond.order) for bond in mol.bonds] == [(0, 1, 1), (1, 2, 2)]
    assert mol.atoms[2].x == 2.8
    assert mol.atoms[1].y == 0.5


def test_parse_pubchem_json_rejects_empty_payloads():
    assert parse_pubchem_json({}) is None
    assert parse_pubchem_json({"PC_Compounds": []}) is None
    assert parse_pubchem_json(None) is None
