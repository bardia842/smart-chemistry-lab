from pathlib import Path

from database.database_manager import DatabaseManager
from modules.ai_assistant.assistant import Assistant
from modules.ai_assistant.context_manager import ContextManager
from modules.chemical_database.chemical_manager import ChemicalManager
from modules.chemical_database.models import Material
from modules.reporting.report_generator import ReportGenerator
from modules.safety.safety_manager import SafetyManager
from modules.virtual_lab.simulation import LabSimulation
from modules.visualization.molecular_view import parse_sdf


class AppController:
    def __init__(self, db_path: str, provider=None):
        self.db = DatabaseManager(db_path)
        self.chemicals = ChemicalManager(self.db)
        self.safety = SafetyManager(self.chemicals.client)
        self.context_manager = ContextManager(self.db)
        self.assistant = Assistant(
            provider=provider,
            context_manager=self.context_manager,
            database_manager=self.db,
        )
        self.simulation = LabSimulation()
        self.project_id = self.db.create_project("آزمایش خنثی‌سازی اسید و باز")
        self.session_id = self.context_manager.create_session("آزمایش خنثی‌سازی اسید و باز")
        self.current_chemical = None
        self.current_molecule = None
        self.last_ai_result = None

    def close(self):
        self.chemicals.close()
        self.db.close()

    def search_chemicals(self, query: str, input_type: str = "auto"):
        results = self.chemicals.search(query, input_type=input_type)
        if results:
            self.current_chemical = results[0]
        return results

    def fetch_safety(self, cid: int):
        return self.safety.fetch_for_cid(cid)

    def fetch_molecule(self, identifier, input_type: str = "auto"):
        raw = self.chemicals.fetch_3d_sdf(identifier, input_type)
        if raw is None:
            return None
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", errors="ignore")
        molecule = parse_sdf(raw)
        self.current_molecule = molecule
        return molecule

    def fetch_2d_png(self, identifier, input_type: str = "auto"):
        return self.chemicals.fetch_2d_png(identifier, input_type)

    def add_material_from_chemical(self, chem, is_acid=False, is_base=False, ka=None, kb=None,
                                   category="other", color="#4aa3ff"):
        if chem is None:
            raise ValueError("ماده‌ای از PubChem انتخاب نشده است")
        hazard_text = ""
        if getattr(chem, "safety", None):
            hazard_text = "\n".join((chem.safety.get("hazards") or [])[:4])
        material = Material(
            name=chem.name or chem.iupac_name or chem.molecular_formula or str(chem.cid),
            formula=chem.molecular_formula,
            smiles=chem.canonical_smiles or chem.isomeric_smiles,
            molar_mass=chem.molecular_weight,
            category=category or "other",
            is_acid=bool(is_acid),
            is_base=bool(is_base),
            ka=ka,
            kb=kb,
            color=color or "#4aa3ff",
            hazard=hazard_text,
            source=f"PubChem CID {chem.cid}" if chem.cid else "PubChem",
            confidence="verified",
            active=True,
        )
        material_id = self.db.upsert_material(material)
        material.id = material_id
        return material

    def list_materials(self):
        return self.db.list_materials(active_only=True)

    def list_cached_chemicals(self, limit=100):
        return self.db.list_chemicals(limit)

    def reset_simulation(self, acid_spec, base_spec, indicator="universal"):
        self.simulation.indicator = indicator
        state = self.simulation.reset(acid_spec, base_spec)
        self.db.add_measurement(self.project_id, state["added_ml"], state["ph"])
        return state

    def add_base(self, volume_ml: float):
        state = self.simulation.add_base(volume_ml)
        self.db.add_measurement(self.project_id, state["added_ml"], state["ph"])
        return state

    def add_drops(self, drops: int, drop_ml: float):
        state = self.simulation.add_drops(drops, drop_ml)
        self.db.add_measurement(self.project_id, state["added_ml"], state["ph"])
        return state

    def add_to_equivalence(self):
        state = self.simulation.add_to_equivalence()
        self.db.add_measurement(self.project_id, state["added_ml"], state["ph"])
        return state

    def fill_burette(self):
        return self.simulation.fill_burette()

    def apply_equipment(self, indicator=None, temperature_c=None, stirrer_on=None,
                        stirrer_rpm=None, hotplate_on=None, hotplate_temperature_c=None):
        sim = self.simulation
        if hotplate_on is not None:
            sim.set_hotplate(hotplate_on, hotplate_temperature_c)
        if temperature_c is not None and not sim.hotplate.powered:
            sim.set_temperature(temperature_c)
        if stirrer_on is not None:
            sim.set_stirrer(stirrer_on, stirrer_rpm or 300)
        if indicator is not None:
            sim.set_indicator(indicator)
        return sim.state()

    def simulation_curve(self):
        return self.simulation.curve()

    def simulation_state(self):
        return self.simulation.state()

    def experiment_context(self):
        context = self.simulation.experiment_context()
        if self.current_chemical is not None:
            context["pubchem_name"] = self.current_chemical.name
            context["pubchem_formula"] = self.current_chemical.molecular_formula
            context["pubchem_cid"] = self.current_chemical.cid
        return context

    def ask_ai(self, question: str):
        result = self.assistant.ask(question, self.experiment_context(), session_id=self.session_id)
        self.last_ai_result = result
        return result

    def build_report_markdown(self, ai_summary=None):
        generator = ReportGenerator()
        return generator.build_markdown(
            self.experiment_context(),
            measurements=self.simulation.measurements,
            ai_summary=ai_summary,
        )

    def write_report_files(self, directory: str, ai_summary=None):
        out_dir = Path(directory)
        out_dir.mkdir(parents=True, exist_ok=True)
        generator = ReportGenerator()
        context = self.experiment_context()
        payload = {
            "context": context,
            "measurements": self.simulation.measurements,
            "ai_summary": ai_summary or "",
        }
        json_path = generator.write_json(str(out_dir / "experiment.json"), payload)
        csv_path = generator.write_csv(str(out_dir / "measurements.csv"), self.simulation.measurements)
        md_path = generator.write_markdown(
            str(out_dir / "report.md"),
            self.build_report_markdown(ai_summary),
        )
        return {"json": json_path, "csv": csv_path, "markdown": md_path}
