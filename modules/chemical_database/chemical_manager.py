import re

from .pubchem_api import PubChemClient, PubChemError
from .parser import build_chemical, parse_pug_view_safety


class ChemicalManager:
    def __init__(self, database_manager, client: PubChemClient = None, enable_safety_fetch=True):
        self.db = database_manager
        self.client = client or PubChemClient()
        self.enable_safety_fetch = enable_safety_fetch
        self._memory_cache = {}

    def _input_spec(self, value):
        if isinstance(value, int) or (isinstance(value, str) and value.isdigit()):
            return int(value), "cid"
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9]*(\d+[A-Za-z]?)*", str(value)) and any(ch.isdigit() for ch in str(value)):
            if re.fullmatch(r"[A-Z][a-z]?\d*([A-Z][a-z]?\d*)*", str(value)):
                return str(value), "formula"
        return str(value), "name"

    def get_by_cid(self, cid: int):
        cached = self.db.get_chemical_by_cid(cid)
        if cached is not None:
            return cached
        if cid in self._memory_cache:
            return self._memory_cache[cid]
        payload = self.client.fetch_by_cid(cid)
        if payload is None:
            return None
        chem = self._assemble(cid, None, payload)
        self._memory_cache[cid] = chem
        return chem

    def get_by_name(self, name: str):
        cached = self.db.get_chemical_by_name(name)
        if cached is not None:
            return cached
        value, input_type = self._input_spec(name)
        payload = self.client.fetch_properties(value, input_type)
        if payload is None:
            return None
        raw = payload.get("PropertyTable", {}).get("Properties", [{}])[0]
        cid = raw.get("CID")
        chem = self._assemble(cid, name, payload, input_type=input_type, value=value)
        if cid is not None:
            self._memory_cache[cid] = chem
        return chem

    def get_by_formula(self, formula: str):
        value, input_type = self._input_spec(formula)
        return self.get_by_name(formula)

    def get_by_input(self, value, input_type: str = "name"):
        if input_type == "auto":
            return self.get_by_name(str(value))
        if input_type == "cas":
            # PUG REST has no dedicated CAS input type; CAS numbers resolve
            # through the name endpoint for many compounds.
            return self.get_by_name(str(value))
        if input_type == "cid":
            return self.get_by_cid(int(value))
        cached = None
        payload = self.client.fetch_properties(value, input_type)
        if payload is None:
            return None
        raw = payload.get("PropertyTable", {}).get("Properties", [{}])[0]
        cid = raw.get("CID")
        chem = self._assemble(cid, str(value) if input_type == "name" else None, payload,
                              input_type=input_type, value=value)
        if cid is not None:
            self._memory_cache[cid] = chem
        return chem

    def _assemble(self, cid, name, property_payload, input_type="name", value=None):
        synonyms = None
        safety = None
        if cid is not None:
            syn_payload = self.client.fetch_synonyms(cid, "cid")
            synonyms = syn_payload
            if self.enable_safety_fetch:
                try:
                    view = self.client.fetch_pug_view(cid)
                    if view:
                        safety = parse_pug_view_safety(view)
                except PubChemError:
                    safety = None
        elif value is not None:
            syn_payload = self.client.fetch_synonyms(value, input_type)
            synonyms = syn_payload
        chem = build_chemical(cid, name, property_payload, synonym_payload=synonyms, safety=safety)
        if cid is not None:
            self.db.upsert_chemical(chem)
        return chem

    def fetch_compound_json_record(self, identifier, input_type="name", record_type="2d"):
        if input_type and input_type != "auto":
            return self.client.fetch_compound_json_record(identifier, input_type, record_type)
        value, resolved = self._input_spec(identifier)
        return self.client.fetch_compound_json_record(value, resolved, record_type)

    def fetch_properties(self, identifier, input_type="name"):
        if input_type and input_type != "auto":
            return self.client.fetch_properties(identifier, input_type)
        value, resolved = self._input_spec(identifier)
        return self.client.fetch_properties(value, resolved)

    def fetch_3d_sdf(self, identifier, input_type="name"):
        if input_type and input_type != "auto":
            return self.client.fetch_3d_sdf(identifier, input_type)
        value, resolved = self._input_spec(identifier)
        return self.client.fetch_3d_sdf(value, resolved)

    def fetch_2d_png(self, identifier, input_type="name"):
        if input_type and input_type != "auto":
            return self.client.fetch_2d_png(identifier, input_type)
        value, resolved = self._input_spec(identifier)
        return self.client.fetch_2d_png(value, resolved)

    def search(self, query: str, limit=8, input_type="auto"):
        results = []
        if input_type and input_type != "auto":
            chem = self.get_by_input(query, input_type)
            if chem:
                results.append(chem)
            return results[:limit]
        if str(query).isdigit():
            chem = self.get_by_cid(int(query))
            if chem:
                results.append(chem)
            return results[:limit]
        chem = self.get_by_name(query)
        if chem:
            results.append(chem)
        return results[:limit]

    def local_list(self, limit=100):
        return self.db.list_chemicals(limit)

    def close(self):
        self.client.close()
