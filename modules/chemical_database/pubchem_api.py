import time

_requests_module = None


def _load_requests():
    """Lazy `requests` import (see providers.py): keep engine startup free of
    the urllib3 chain until a PubChem session is actually created."""
    global _requests_module
    if _requests_module is None:
        import requests

        _requests_module = requests
    return _requests_module


PUG_REST_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
PUG_VIEW_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug_view"

DEFAULT_PROPERTIES = [
    "MolecularFormula", "MolecularWeight", "IUPACName", "CanonicalSMILES", "ConnectivitySMILES",
    "IsomericSMILES", "InChI", "InChIKey", "ExactMass", "MonoisotopicMass",
    "TPSA", "Complexity", "Charge", "HBondDonorCount", "HBondAcceptorCount",
    "HeavyAtomCount", "XLogP", "RotatableBondCount",
    "Title", "CovalentUnitCount", "IsotopeAtomCount",
    "AtomStereoCount", "DefinedAtomStereoCount", "UndefinedAtomStereoCount",
    "BondStereoCount", "DefinedBondStereoCount", "UndefinedBondStereoCount",
]


class PubChemError(Exception):
    pass


class PubChemClient:
    def __init__(self, timeout=20, max_retries=4, base_sleep=1.2, session=None):
        self.timeout = timeout
        self.max_retries = max_retries
        self.base_sleep = base_sleep
        self.session = session or _load_requests().Session()
        self.session.headers.update({"User-Agent": "SmartChemistryLab/1.0"})

    def _request(self, url, params=None, binary=False):
        delay = self.base_sleep
        for attempt in range(self.max_retries + 1):
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
            except _load_requests().RequestException as exc:
                if attempt == self.max_retries:
                    raise PubChemError(f"network error: {exc}") from exc
                time.sleep(delay)
                delay *= 2
                continue
            if resp.status_code == 429 or resp.status_code == 503:
                if attempt == self.max_retries:
                    raise PubChemError(f"throttled: {resp.status_code}")
                time.sleep(delay)
                delay *= 2
                continue
            if resp.status_code == 404:
                return None
            if resp.status_code != 200:
                raise PubChemError(f"HTTP {resp.status_code} for {url}")
            return resp.content if binary else resp.json()
        raise PubChemError("exhausted retries")

    @staticmethod
    def _encode_value(value, input_type):
        from urllib.parse import quote
        if input_type == "cid":
            return str(int(value))
        if input_type == "smiles":
            return quote(str(value), safe="")
        if input_type in ("inchi", "inchikey"):
            return quote(str(value), safe="/")
        return quote(str(value), safe="")

    def fetch_properties(self, value, input_type="name", properties=None):
        props = properties or DEFAULT_PROPERTIES
        url = f"{PUG_REST_BASE}/compound/{input_type}/{self._encode_value(value, input_type)}/property/{','.join(props)}/JSON"
        return self._request(url)

    def fetch_synonyms(self, value, input_type="name"):
        url = f"{PUG_REST_BASE}/compound/{input_type}/{self._encode_value(value, input_type)}/synonyms/JSON"
        return self._request(url)

    def fetch_compound_json(self, value, input_type="name"):
        url = f"{PUG_REST_BASE}/compound/{input_type}/{self._encode_value(value, input_type)}/JSON"
        return self._request(url)

    def fetch_2d_png(self, value, input_type="name"):
        url = f"{PUG_REST_BASE}/compound/{input_type}/{self._encode_value(value, input_type)}/PNG"
        return self._request(url, params={"imageflags": 1}, binary=True)

    def fetch_compound_json_record(self, value, input_type="name", record_type="2d"):
        url = f"{PUG_REST_BASE}/compound/{input_type}/{self._encode_value(value, input_type)}/JSON"
        return self._request(url, params={"record_type": record_type})

    def fetch_3d_sdf(self, value, input_type="name"):
        url = f"{PUG_REST_BASE}/compound/{input_type}/{self._encode_value(value, input_type)}/record/SDF"
        return self._request(url, params={"record_type": "3d"})

    def fetch_pug_view(self, cid):
        url = f"{PUG_VIEW_BASE}/data/compound/{int(cid)}/JSON"
        return self._request(url)

    def fetch_by_cid(self, cid):
        return self.fetch_properties(cid, input_type="cid")

    def close(self):
        self.session.close()
