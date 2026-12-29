from ..chemical_database.parser import parse_pug_view_safety
from ..chemical_database.pubchem_api import PubChemClient, PubChemError


class SafetyManager:
    def __init__(self, client: PubChemClient = None):
        self.client = client or PubChemClient()

    def fetch_for_cid(self, cid: int) -> dict:
        try:
            view = self.client.fetch_pug_view(cid)
        except PubChemError:
            return {"ghs": [], "hazards": [], "sections": [], "available": False}
        if view is None:
            return {"ghs": [], "hazards": [], "sections": [], "available": False}
        data = parse_pug_view_safety(view)
        data["available"] = True
        return data

    def hazard_level(self, safety: dict) -> str:
        ghs = " ".join(safety.get("ghs", []))
        hazards = " ".join(safety.get("hazards", []))
        text = (ghs + " " + hazards).lower()
        if any(k in text for k in ("explos", "flamm", "oxidiz", "acute tox", "corros", "fatal")):
            return "high"
        if any(k in text for k in ("harmful", "irrit", "toxic", "danger", "warning")):
            return "moderate"
        if text:
            return "low"
        return "unknown"

    def summarize(self, safety: dict) -> str:
        level = self.hazard_level(safety)
        if not safety.get("available", False):
            return "اطلاعات ایمنی از PubChem در دسترس نیست."
        items = safety.get("hazards", [])[:6]
        if not items:
            return f"سطح خطر: {level} — هیچ هشدار مشخصی یافت نشد."
        return f"سطح خطر: {level}\n- " + "\n- ".join(items)
