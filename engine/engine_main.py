"""Smart Chemistry Lab Python engine (JSON-lines IPC over stdio).

The C++ QML frontend spawns this process and exchanges one JSON object per
line on stdin/stdout:

    request : {"id": 12, "method": "lab.reset", "params": {...}}
    reply   : {"id": 12, "ok": true,  "result": {...}}
    reply   : {"id": 12, "ok": false, "error": "..."}

All chemistry/PubChem/AI/database work happens here through the existing
AppController; the frontend never computes pH or touches the database.
Dispatch is sequential inside this process (the simulation is stateful and
not thread-safe); the frontend stays responsive because every request is
asynchronous from its point of view.

Run smoke check:  chemistry-engine --smoke [--db PATH]
"""

import argparse
import base64
import csv
import json
import os
import re
import sys
import tempfile
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.controllers.app_controller import AppController
from app.services.export_service import (
    chemical_record,
    experiment_record,
    read_project_file,
    render_chart_png,
    write_csv,
    write_excel,
    write_json,
    write_project_file,
)
from modules.chemical_database.models import Chemical
from modules.reporting.report_generator import ReportGenerator
from modules.virtual_lab.simulation import AcidSpec, BaseSpec, _normalize_question_text, parse_delta_ml
from modules.ai_assistant.assistant import extract_scl_actions

VERSION = "2.5.2"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _dedupe_repeated_lines(markdown: str) -> str:
    """Drop a line repeating the previous non-empty line (model stutter).

    Emphasis/backticks are ignored for the comparison, so an equation the
    model printed twice — once plain, once italicized — collapses to one.
    """
    def norm(line: str) -> str:
        return re.sub(r"[*_`$#>\s]+", "", line).strip().lower()
    out = []
    prev = ""
    for line in str(markdown).split("\n"):
        n = norm(line)
        if n and n == prev and len(n) >= 8:
            continue
        out.append(line)
        if n:
            prev = n
    # Second pass: drop a whole paragraph repeated anywhere in the answer
    # (models love restating the curve-analysis block at top and bottom).
    seen = set()
    paragraphs = []
    for para in "\n".join(out).split("\n\n"):
        key = norm(para)
        if len(key) >= 25 and key in seen:
            continue
        seen.add(key)
        paragraphs.append(para)
    return "\n\n".join(paragraphs)


def context_summary(context: dict) -> str:
    measured = context.get("measured_ph")
    measured_text = f"{float(measured):.3f}" if isinstance(measured, (int, float)) else "—"
    return (
        f"اسید: {context.get('acid_name') or '—'} | {context.get('acid_concentration')} mol/L در "
        f"{context.get('acid_volume_ml')} mL | باز: {context.get('base_name') or '—'} | "
        f"{context.get('base_concentration')} mol/L | حجم افزوده: {context.get('base_volume_ml')} mL | "
        f"pH فعلی موتور: {measured_text}"
    )


def _describe_species(item) -> str:
    """One Persian line for a reactant/product entry (never a dict repr)."""
    if isinstance(item, dict):
        name = str(item.get("name") or item.get("title") or "").strip()
        formula = str(item.get("formula") or item.get("molecular_formula") or "").strip()
        label = name
        if formula and formula != name:
            label = f"{name} ({formula})" if name else formula
        bits = [label] if label else []
        conc = item.get("concentration_mol_L", item.get("concentration"))
        if conc is not None:
            bits.append(f"غلظت `{conc}` مول/لیتر")
        vol = item.get("volume_ml")
        if vol is not None:
            bits.append(f"حجم `{vol}` میلی‌لیتر")
        if item.get("protons"):
            bits.append(f"پروتون قابل‌تبادل: {item['protons']}")
        if item.get("hydroxides"):
            bits.append(f"هیدروکسید: {item['hydroxides']}")
        if item.get("pubchem_cid") or item.get("cid"):
            bits.append(f"PubChem CID {item.get('pubchem_cid') or item.get('cid')}")
        return " — ".join(bits) if bits else json.dumps(item, ensure_ascii=False)
    return str(item)


def result_to_markdown(parsed, internal: dict, context_text: str) -> str:
    """Structured Markdown for an assistant result (real engine numbers only)."""
    internal = internal or {}
    lines = []
    if isinstance(parsed, dict):
        explanation = parsed.get("explanation_fa") or ""
        if explanation:
            lines += ["## تحلیل علمی", "", str(explanation), ""]
        reaction = parsed.get("reaction") or {}
        equations = []
        if reaction.get("balanced_equation"):
            equations.append(f"- **معادله موازنه‌شده:** `{reaction.get('balanced_equation')}`")
        if reaction.get("net_ionic_equation"):
            equations.append(f"- **معادله یونی خالص:** `{reaction.get('net_ionic_equation')}`")
        if parsed.get("limiting_reactant"):
            equations.append(f"- **واکنش‌دهنده محدودکننده:** {parsed.get('limiting_reactant')}")
        reactants = parsed.get("reactants") or []
        products = parsed.get("products") or []
        if reactants:
            equations.append("- **واکنش‌دهنده‌ها:** " + "؛ ".join(_describe_species(x) for x in reactants))
        if products:
            equations.append("- **فرآورده‌ها:** " + "؛ ".join(_describe_species(x) for x in products))
        if equations:
            lines += ["## معادله واکنش", ""] + equations + [""]
        assumptions = parsed.get("assumptions") or []
        if assumptions:
            lines += ["## فرض‌ها", ""] + [f"- {item}" for item in assumptions] + [""]
        warnings = parsed.get("warnings") or []
        if warnings:
            lines += ["## نکات مهم و هشدارها", ""]
            lines += [f"> {item}" for item in warnings]
            lines.append("")
    if internal.get("ph") is not None:
        lines += [
            "## نتیجه محاسبات",
            "",
            f"- pH محاسبه‌شده توسط **موتور شیمی** (نه مدل زبانی): **{float(internal['ph']):.3f}**",
            "",
        ]
    if context_text:
        lines += ["## شرایط آزمایش", "", f"- {context_text}", ""]
    return "\n".join(lines).strip() or "پاسخ دستیار دریافت شد."


def _curve_dict(controller) -> dict:
    curve = controller.simulation_curve()
    return {
        "volumes": [round(float(v), 4) for v in curve.get("volume_added_ml", [])],
        "ph": [round(float(p), 4) for p in curve.get("ph", [])],
        "equivalence_ml": float(curve.get("equivalence_ml") or 0.0),
        "equivalence_ph": float(curve.get("equivalence_ph") or 0.0),
    }


def _material_dict(material) -> dict:
    return {
        "id": material.id,
        "name": material.name,
        "formula": material.formula,
        "smiles": material.smiles,
        "molar_mass": material.molar_mass,
        "category": material.category,
        "is_acid": bool(material.is_acid),
        "is_base": bool(material.is_base),
        "ka": material.ka,
        "kb": material.kb,
        "color": material.color,
        "hazard": material.hazard,
        "source": material.source,
        "confidence": material.confidence,
    }


def _chemical_from_record(record: dict) -> Chemical:
    record = record or {}
    return Chemical(
        cid=record.get("cid"),
        name=record.get("name") or "",
        molecular_formula=record.get("formula") or record.get("molecular_formula"),
        molecular_weight=record.get("molecular_weight")
        if record.get("molecular_weight") is not None
        else record.get("molar_mass_g_mol"),
        iupac_name=record.get("iupac_name"),
        canonical_smiles=record.get("smiles") or record.get("canonical_smiles"),
        isomeric_smiles=record.get("isomeric_smiles"),
        inchi=record.get("inchi"),
        inchi_key=record.get("inchikey") or record.get("inchi_key"),
        exact_mass=record.get("exact_mass"),
        monoisotopic_mass=record.get("monoisotopic_mass") or record.get("exact_mass"),
        tpsa=record.get("tpsa"),
        complexity=record.get("complexity"),
        formal_charge=record.get("charge"),
        hbond_donor_count=record.get("h_bond_donors"),
        hbond_acceptor_count=record.get("h_bond_acceptors"),
        heavy_atom_count=record.get("heavy_atoms"),
        cas_number=record.get("cas"),
        synonyms=list(record.get("synonyms") or []),
        source=record.get("source") or "PubChem",
        safety=dict(record.get("safety") or {}),
    )


def _specs_from_params(params: dict):
    acid = params.get("acid") or {}
    base = params.get("base") or {}
    acid_spec = AcidSpec(
        name=str(acid.get("name") or "اسید"),
        concentration_mol_l=float(acid.get("concentration") or 0.1),
        volume_ml=float(acid.get("volume_ml") or 25.0),
        kind=str(acid.get("kind") or "strong"),
        kas=[float(v) for v in (acid.get("kas") or []) if v is not None],
        protons=int(acid.get("protons") or 1),
    )
    base_spec = BaseSpec(
        name=str(base.get("name") or "باز"),
        concentration_mol_l=float(base.get("concentration") or 0.1),
        kind=str(base.get("kind") or "strong"),
        kb=(None if base.get("kb") is None else float(base["kb"])),
        hydroxides=int(base.get("hydroxides") or 1),
    )
    return acid_spec, base_spec, str(params.get("indicator") or "universal")


def _specs_from_context(context: dict):
    return _specs_from_params(
        {
            "acid": {
                "name": context.get("acid_name"),
                "concentration": context.get("acid_concentration"),
                "volume_ml": context.get("acid_volume_ml"),
                "kind": context.get("acid_kind"),
                "kas": context.get("acid_kas") or [],
                "protons": context.get("acid_protons"),
            },
            "base": {
                "name": context.get("base_name"),
                "concentration": context.get("base_concentration"),
                "kind": context.get("base_kind"),
                "kb": context.get("base_kb"),
                "hydroxides": context.get("base_hydroxides"),
            },
            "indicator": context.get("indicator"),
        }
    )


# ---------------------------------------------------------------------------
# engine
# ---------------------------------------------------------------------------
class Engine:
    def __init__(self, db_path: str, provider=None):
        self.db_path = db_path
        self.controller = AppController(db_path, provider=provider)
        self._ai_summary = ""
        self._handlers = {
            "ping": self._ping,
            "qa.seed": self._qa_seed,
            "dashboard": self._dashboard,
            "lab.reset": self._lab_reset,
            "lab.addBase": lambda p: self._lab_stateful(lambda: self.controller.add_base(float(p.get("volume_ml") or 0))),
            "lab.drops": lambda p: self._lab_stateful(lambda: self.controller.add_drops(int(p.get("drops") or 1), float(p.get("drop_ml") or 0.05))),
            "lab.equivalence": lambda p: self._lab_stateful(self.controller.add_to_equivalence),
            "lab.fillBurette": lambda p: self._lab_stateful(self.controller.fill_burette),
            "lab.equipment": self._lab_equipment,
            "lab.state": lambda p: self._lab_stateful(self.controller.simulation_state),
            "lab.phAt": lambda p: {"volume_ml": float(p.get("volume_ml") or 0.0), "ph": float(self.controller.simulation.ph_at(float(p.get("volume_ml") or 0.0)))},
            "pubchem.search": self._pubchem_search,
            "pubchem.safety": self._pubchem_safety,
            "pubchem.molecule": self._pubchem_molecule,
            "pubchem.image2d": self._pubchem_image2d,
            "pubchem.addMaterial": self._pubchem_add_material,
            "materials.list": lambda p: {"materials": [_material_dict(m) for m in self.controller.list_materials()]},
            "materials.update": self._materials_update,
            "materials.delete": self._materials_delete,
            "materials.import": self._materials_import,
            "materials.importRows": self._materials_import_rows,
            "materials.export": self._materials_export,
            "ai.ask": self._ai_ask,
            "ai.newSession": self._ai_new_session,
            "ai.deleteSession": self._ai_delete_session,
            "history.list": self._history_list,
            "history.get": self._history_get,
            "history.delete": self._history_delete,
            "history.saveCurrent": self._history_save_current,
            "reports.export": self._reports_export,
            "reports.exportHistory": self._reports_export_history,
            "project.save": self._project_save,
            "project.load": self._project_load,
            "settings.applyAi": self._settings_apply_ai,
            "settings.applyPubchemBase": self._settings_apply_pubchem,
        }

    def close(self):
        self.controller.close()

    def handle(self, method: str, params: dict = None) -> dict:
        handler = self._handlers.get(method)
        if handler is None:
            raise ValueError(f"unknown method: {method}")
        return handler(params or {})

    # --- basics ---------------------------------------------------------------
    def _ping(self, params):
        return {"version": VERSION, "engine": "python", "db_path": self.db_path}

    def _lab_stateful(self, fn):
        state = fn()
        return {"state": state, "curve": _curve_dict(self.controller)}

    def _dashboard(self, params):
        controller = self.controller
        materials = controller.list_materials()
        experiments = []
        for project in controller.list_experiments()[:6]:
            try:
                meta = json.loads(project.get("meta") or "{}")
            except (TypeError, ValueError):
                meta = {}
            ctx = meta.get("context") or {}
            experiments.append(
                {
                    "id": project.get("id"),
                    "name": project.get("name"),
                    "created_at": project.get("created_at"),
                    "acid_name": ctx.get("acid_name"),
                    "base_name": ctx.get("base_name"),
                }
            )
        return {
            "materials_count": len(materials),
            "chemicals_count": len(controller.list_cached_chemicals()),
            "experiments_count": len(controller.list_experiments()),
            "context": controller.experiment_context(),
            "state": controller.simulation_state(),
            "curve": _curve_dict(controller),
            "recent_experiments": experiments,
        }

    # --- lab --------------------------------------------------------------------
    def _lab_reset(self, params):
        acid, base, indicator = _specs_from_params(params or {})
        state = self.controller.reset_simulation(acid, base, indicator)
        return {"state": state, "curve": _curve_dict(self.controller)}

    def _lab_equipment(self, params):
        params = params or {}
        state = self.controller.apply_equipment(
            indicator=params.get("indicator"),
            temperature_c=params.get("temperature_c"),
            stirrer_on=params.get("stirrer_on"),
            stirrer_rpm=params.get("stirrer_rpm"),
            hotplate_on=params.get("hotplate_on"),
            hotplate_temperature_c=params.get("hotplate_temperature_c"),
        )
        return {"state": state, "curve": _curve_dict(self.controller)}

    # --- pubchem ------------------------------------------------------------------
    def _pubchem_search(self, params):
        params = params or {}
        results = self.controller.search_chemicals(
            str(params.get("query") or ""), str(params.get("input_type") or "auto")
        )
        return {"chemicals": [chemical_record(c) for c in results]}

    def _pubchem_safety(self, params):
        cid = int((params or {}).get("cid"))
        return {"safety": self.controller.fetch_safety(cid)}

    def _pubchem_molecule(self, params):
        params = params or {}
        molecule = self.controller.fetch_molecule(
            params.get("identifier"),
            str(params.get("input_type") or "auto"),
            str(params.get("record_type") or "3d"),
        )
        if molecule is None:
            return {"molecule": None}
        return {
            "molecule": {
                "title": getattr(molecule, "title", "") or "",
                "cid": getattr(molecule, "cid", None),
                "formula": getattr(molecule, "formula", None),
                "atoms": [
                    {
                        "element": atom.element,
                        "x": float(atom.x),
                        "y": float(atom.y),
                        "z": float(atom.z),
                        "charge": int(getattr(atom, "charge", 0) or 0),
                    }
                    for atom in molecule.atoms
                ],
                "bonds": [
                    {"a": int(bond.a), "b": int(bond.b), "order": int(bond.order)}
                    for bond in molecule.bonds
                ],
            }
        }

    def _pubchem_image2d(self, params):
        params = params or {}
        data = self.controller.fetch_2d_png(
            params.get("identifier"), str(params.get("input_type") or "auto")
        )
        return {
            "png_base64": base64.b64encode(data).decode("ascii") if data else None
        }

    def _pubchem_add_material(self, params):
        params = params or {}
        chem = _chemical_from_record(params.get("chemical") or {})
        if params.get("chemical") and self.controller.current_chemical is None:
            self.controller.current_chemical = chem
        material = self.controller.add_material_from_chemical(
            chem,
            is_acid=bool(params.get("is_acid")),
            is_base=bool(params.get("is_base")),
            ka=params.get("ka"),
            kb=params.get("kb"),
            category=str(params.get("category") or "other"),
        )
        return {"material": _material_dict(material)}

    # --- materials ------------------------------------------------------------------
    def _materials_update(self, params):
        params = params or {}
        material_id = int(params.get("id"))
        fields = dict(params.get("fields") or {})
        updated = self.controller.update_material(material_id, **fields)
        return {"material": updated}

    def _materials_delete(self, params):
        self.controller.delete_material(int((params or {}).get("id")))
        return {"deleted": True}

    def _materials_import_rows(self, params):
        from modules.chemical_database.models import Material

        rows = (params or {}).get("rows") or []
        imported = 0
        errors = []
        for row in rows:
            if not isinstance(row, dict) or not str(row.get("name") or "").strip():
                errors.append("row without name skipped")
                continue

            def _float(key):
                value = row.get(key)
                return None if value in (None, "") else float(value)

            material = Material(
                name=str(row["name"]).strip(),
                formula=row.get("formula") or row.get("molecular_formula"),
                smiles=row.get("smiles") or row.get("canonical_smiles"),
                molar_mass=_float("molar_mass") if row.get("molar_mass") is not None else _float("molecular_weight"),
                category=row.get("category") or "other",
                is_acid=bool(row.get("is_acid")),
                is_base=bool(row.get("is_base")),
                ka=_float("ka"),
                kb=_float("kb"),
                color=row.get("color") or "#4aa3ff",
                hazard=row.get("hazard") or "",
                source=row.get("source") or "import",
                confidence=row.get("confidence") or "user",
                active=True,
            )
            self.controller.db.upsert_material(material)
            imported += 1
        return {"imported": imported, "errors": errors[:5]}

    def _materials_import(self, params):
        from modules.chemical_database.models import Material

        path = str((params or {}).get("path") or "")
        suffix = Path(path).suffix.lower()
        rows = []
        if suffix == ".csv":
            with open(path, newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
        else:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            rows = data if isinstance(data, list) else [data]
        imported = 0
        errors = []
        for row in rows:
            if not isinstance(row, dict) or not str(row.get("name") or "").strip():
                errors.append("ردیف بدون نام نادیده گرفته شد")
                continue

            def _float(key):
                value = row.get(key)
                return None if value in (None, "") else float(value)

            material = Material(
                name=str(row["name"]).strip(),
                formula=row.get("formula") or row.get("molecular_formula"),
                smiles=row.get("smiles") or row.get("canonical_smiles"),
                molar_mass=_float("molar_mass")
                if row.get("molar_mass") is not None
                else _float("molecular_weight"),
                category=row.get("category") or "other",
                is_acid=bool(row.get("is_acid")),
                is_base=bool(row.get("is_base")),
                ka=_float("ka"),
                kb=_float("kb"),
                color=row.get("color") or "#4aa3ff",
                hazard=row.get("hazard") or "",
                source=row.get("source") or "import",
                confidence=row.get("confidence") or "user",
                active=True,
            )
            self.controller.db.upsert_material(material)
            imported += 1
        return {"imported": imported, "errors": errors[:5]}

    def _materials_export(self, params):
        params = params or {}
        path = str(params.get("path") or "")
        ids = params.get("ids")
        materials = self.controller.list_materials()
        if ids:
            wanted = {int(i) for i in ids}
            materials = [m for m in materials if m.id in wanted]
        records = [_material_dict(m) for m in materials]
        suffix = Path(path).suffix.lower()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        if suffix == ".csv":
            keys = list(records[0].keys()) if records else ["name"]
            with open(path, "w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=keys)
                writer.writeheader()
                writer.writerows(records)
        elif suffix == ".xlsx":
            from openpyxl import Workbook

            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Materials"
            keys = list(records[0].keys()) if records else ["name"]
            sheet.append(keys)
            for record in records:
                sheet.append([record.get(key) for key in keys])
            workbook.save(path)
        else:
            write_json(path, records)
        return {"path": path, "count": len(records)}

    # --- ai -------------------------------------------------------------------------
    def _pubchem_context(self, question, params):
        params = params or {}
        active = params.get("active_molecule") if isinstance(params.get("active_molecule"), dict) else {}
        cid = active.get("cid")
        if not cid:
            match = re.search(r"(?:CID|cid)\s*[-#:]?\s*(\d{1,7})", str(question or ""))
            if match:
                cid = int(match.group(1))
        if not cid:
            return None
        try:
            payload = self.controller.chemicals.client.fetch_properties(
                int(cid),
                "cid",
                properties=[
                    "MolecularFormula", "MolecularWeight", "IUPACName", "Title",
                    "CanonicalSMILES", "ConnectivitySMILES", "IsomericSMILES", "InChI", "InChIKey",
                    "ExactMass", "MonoisotopicMass", "TPSA", "Complexity", "Charge",
                    "HBondDonorCount", "HBondAcceptorCount", "HeavyAtomCount",
                    "XLogP", "RotatableBondCount", "CovalentUnitCount", "IsotopeAtomCount",
                    "AtomStereoCount", "DefinedAtomStereoCount", "UndefinedAtomStereoCount",
                    "BondStereoCount", "DefinedBondStereoCount", "UndefinedBondStereoCount",
                ],
            )
        except Exception:
            return None
        if not isinstance(payload, dict):
            return None
        props = ((payload.get("PropertyTable") or {}).get("Properties") or [{}])[0]
        return {
            "cid": int(cid),
            "formula": props.get("MolecularFormula"),
            "molar_mass": props.get("MolecularWeight"),
            "iupac_name": props.get("IUPACName"),
            "canonical_smiles": props.get("ConnectivitySMILES") or props.get("CanonicalSMILES") or props.get("SMILES"),
            "tpsa": props.get("TPSA"),
            "xlogp": props.get("XLogP"),
            "h_bond_donors": props.get("HBondDonorCount"),
            "h_bond_acceptors": props.get("HBondAcceptorCount"),
            "heavy_atoms": props.get("HeavyAtomCount"),
            "rotatable_bonds": props.get("RotatableBondCount"),
            "title": props.get("Title"),
            "inchi": props.get("InChI"),
            "inchi_key": props.get("InChIKey"),
            "exact_mass": props.get("ExactMass"),
            "monoisotopic_mass": props.get("MonoisotopicMass"),
            "complexity": props.get("Complexity"),
            "charge": props.get("Charge"),
            "covalent_unit_count": props.get("CovalentUnitCount"),
            "isotope_atom_count": props.get("IsotopeAtomCount"),
            "atom_stereo_count": props.get("AtomStereoCount"),
            "defined_atom_stereo_count": props.get("DefinedAtomStereoCount"),
            "undefined_atom_stereo_count": props.get("UndefinedAtomStereoCount"),
            "bond_stereo_count": props.get("BondStereoCount"),
            "defined_bond_stereo_count": props.get("DefinedBondStereoCount"),
            "undefined_bond_stereo_count": props.get("UndefinedBondStereoCount"),
            "source": "PubChem PUG REST JSON",
        }

    def _ai_prepare(self, params):
        params = params or {}
        question = str(params.get("question") or "")
        tools = self.controller.simulation.agent_snapshot(question)
        tools["active_page"] = str(params.get("active_page") or "assistant")
        recent = []
        for project in self.controller.list_experiments()[:3]:
            try:
                meta = json.loads(project.get("meta") or "{}")
            except (TypeError, ValueError):
                meta = {}
            ctx = meta.get("context") or {}
            recent.append(
                {
                    "name": project.get("name"),
                    "created_at": project.get("created_at"),
                    "acid_name": ctx.get("acid_name"),
                    "base_name": ctx.get("base_name"),
                }
            )
        tools["recent_experiments"] = recent
        pubchem_context = self._pubchem_context(question, params)
        if pubchem_context:
            tools["pubchem_json"] = pubchem_context
        return question, tools

    def _ai_actions(self, tools, context, question=""):
        """Deterministic app actions the UI can offer as one-click cards."""
        actions = []
        pubchem_ctx = tools.get("pubchem_json") if isinstance(tools, dict) else None
        if isinstance(pubchem_ctx, dict) and pubchem_ctx.get("cid"):
            name = pubchem_ctx.get("title") or pubchem_ctx.get("formula") or f"CID {pubchem_ctx['cid']}"
            actions.append({
                "type": "add_material",
                "name": name,
                "formula": pubchem_ctx.get("formula"),
                "cid": pubchem_ctx["cid"],
                "molar_mass": pubchem_ctx.get("molar_mass"),
                "smiles": pubchem_ctx.get("canonical_smiles"),
                "category": "pubchem",
                "source": "pubchem-json",
            })
            actions.append({
                "type": "open_molecule",
                "cid": pubchem_ctx["cid"],
                "formula": pubchem_ctx.get("formula"),
                "name": name,
            })
        acid_name = context.get("acid_name")
        base_name = context.get("base_name")
        if acid_name and base_name:
            actions.append({
                "type": "setup_experiment",
                "acid": {
                    "name": acid_name,
                    "concentration": context.get("acid_concentration"),
                    "volume_ml": context.get("acid_volume_ml"),
                },
                "base": {
                    "name": base_name,
                    "concentration": context.get("base_concentration"),
                },
                "indicator": context.get("indicator") or "universal",
            })
        prediction = tools.get("prediction") if isinstance(tools, dict) else None
        if prediction:
            try:
                curve = _curve_dict(self.controller)
                vols = curve.get("volumes") or []
                phs = curve.get("ph") or []
                step = max(1, len(vols) // 48) if vols else 1
                points = [[vols[i], phs[i]] for i in range(0, min(len(vols), len(phs)), step)]
                if points:
                    actions.append({
                        "type": "chart",
                        "title": "منحنی تیتراسیون (محاسبه موتور)",
                        "x_label": "حجم افزوده (mL)",
                        "y_label": "pH",
                        "points": points,
                        "equivalence_ml": curve.get("equivalence_ml"),
                    })
            except Exception:  # noqa: BLE001 - chart is optional garnish
                pass
        # --- v2.5.0 agent actions: exact prediction, actually titrate, export ---
        try:
            sim = self.controller.simulation
            current_ml = float(context.get("base_volume_ml") or 0.0)
            qtext = _normalize_question_text(str(question or ""))
            qlower = qtext.lower()
            delta = None
            target_ml = None
            ph_after = None
            if prediction:
                delta = float(prediction["extra_ml"])
                target_ml = float(prediction["volume_after_ml"])
                ph_after = float(prediction["ph_after"])
            else:
                imperative = any(w in qtext for w in ("اضافه کن", "انجام بده", "شروع کن", "تیتر کن", "اجرا کن")) or any(
                    w in qlower for w in ("add ", "titrate", "do it", "run the")
                )
                if imperative:
                    delta = parse_delta_ml(question) or 1.0
                    target_ml = max(0.0, current_ml + float(delta))
                    ph_after = float(sim.ph_at(target_ml))
            if delta is not None and target_ml is not None and ph_after is not None:
                eq_ml = float(sim.equivalence_ml)
                actions.append({
                    "type": "predict_ph",
                    "extra_ml": float(delta),
                    "volume_before_ml": current_ml,
                    "volume_after_ml": float(target_ml),
                    "ph_before": float(sim.ph_at(current_ml)),
                    "ph_after": float(ph_after),
                    "equivalence_ml": eq_ml,
                })
                if acid_name and base_name:
                    actions.append({
                        "type": "add_titrant",
                        "volume_ml": float(delta),
                        "target_volume_ml": float(target_ml),
                        "ph_after": float(ph_after),
                        "equivalence_ml": eq_ml,
                        "acid": {
                            "name": acid_name,
                            "concentration": context.get("acid_concentration"),
                            "volume_ml": context.get("acid_volume_ml"),
                        },
                        "base": {
                            "name": base_name,
                            "concentration": context.get("base_concentration"),
                        },
                        "indicator": context.get("indicator") or "universal",
                    })
            if any(w in qtext for w in ("گزارش", "دانلود", "خروجی")) or any(
                w in qlower for w in ("report", "download", "export")
            ):
                actions.append({"type": "export_report"})
        except Exception:  # noqa: BLE001 - agent actions are garnish, never fatal
            pass
        return actions

    def _ai_finalize(self, result, tools, question=""):
        if not isinstance(result, dict):
            result = {"ok": False, "error": "invalid assistant result", "parsed": None,
                      "internal_computation": {}, "raw_text": str(result)}
        parsed = result.get("parsed")
        if isinstance(parsed, dict) and parsed.get("explanation_fa"):
            self._ai_summary = str(parsed.get("explanation_fa"))
        elif result.get("raw_text"):
            self._ai_summary = str(result.get("raw_text"))
        internal = result.get("internal_computation") or {}
        context = self.controller.experiment_context()
        context_text = context_summary(context)
        raw_error = result.get("error")
        rate_limited = isinstance(raw_error, str) and raw_error.startswith("RATE_LIMITED")
        error_code = "RATE_LIMITED" if rate_limited else None

        def _ph_section():
            if internal.get("ph") is not None:
                return (
                    "\n\n## نتیجه محاسبات\n\n"
                    f"- pH محاسبه‌شده توسط **موتور شیمی**: **{float(internal['ph']):.3f}**"
                )
            return ""

        model_markdown = ""
        if isinstance(result.get("raw_text"), str) and result.get("raw_text").strip():
            model_markdown, _model_actions = extract_scl_actions(result["raw_text"])
        if not result.get("ok") and raw_error:
            if rate_limited:
                markdown = (
                    "## سقف پیام‌های دستیار مهمان\n\n"
                    "دستیار مهمان به سقف پیام در ساعت رسیده است. سشن گفتگو به‌صورت خودکار ریست شد، "
                    "اما **حافظه گفتگو حفظ شده** و تاریخچه کامل دوباره برای دستیار ارسال می‌شود.\n\n"
                    "چند دقیقه دیگر دوباره تلاش کنید یا از دکمه «تلاش دوباره» زیر پیام استفاده کنید."
                )
            else:
                detail = str(raw_error).removeprefix("provider failure: ")
                markdown = f"**خطا در ارتباط با دستیار:** {detail}"
            markdown += _ph_section()
        elif isinstance(parsed, dict) and parsed.get("explanation_fa"):
            markdown = result_to_markdown(parsed, internal, context_text)
        elif model_markdown:
            markdown = _dedupe_repeated_lines(model_markdown)
            if internal.get("ph") is not None and "نتیجه محاسبات" not in markdown and not (
                f"{float(internal['ph']):.3f}" in markdown and "موتور" in markdown
            ):
                markdown += _ph_section()
        else:
            markdown = result_to_markdown(parsed, internal, context_text)

        def _has_number(md, value):
            try:
                v = float(value)
            except (TypeError, ValueError):
                return False
            return any(f"{v:.{d}f}" in md for d in (3, 2))

        if not rate_limited:
            prediction = tools.get("prediction") if isinstance(tools, dict) else None
            if prediction and "پیش‌بینی موتور" not in markdown and not _has_number(markdown, prediction.get("ph_after")):
                markdown += (
                    "\n\n## پیش‌بینی موتور علمی\n\n"
                    f"- حجم افزوده فعلی: **{float(prediction['volume_before_ml']):.3f} mL**\n"
                    f"- تغییر درخواستی: **{float(prediction['extra_ml']):+.3f} mL**\n"
                    f"- حجم پس از تغییر: **{float(prediction['volume_after_ml']):.3f} mL**\n"
                    f"- pH فعلی: **{float(prediction['ph_before']):.3f}**\n"
                    f"- pH پیش‌بینی‌شده: **{float(prediction['ph_after']):.3f}**\n"
                    f"- نقطه هم‌ارزی: **{float(prediction['equivalence_ml']):.3f} mL**"
                )
            max_slope = tools.get("max_slope") if isinstance(tools, dict) else None
            if (
                max_slope and max_slope.get("slope") is not None
                and "بیشینه شیب" not in markdown and "تحلیل منحنی" not in markdown
                and not _has_number(markdown, max_slope.get("volume_ml"))
            ):
                markdown += (
                    "\n\n## تحلیل منحنی\n\n"
                    f"- بیشینه شیب منحنی در حجم **{float(max_slope['volume_ml']):.3f} mL** رخ می‌دهد"
                    + (f" (pH {float(max_slope['ph']):.3f})" if max_slope.get("ph") is not None else "")
                    + f" و مقدار آن **{float(max_slope['slope']):.3f} pH/mL** است."
                )
            pubchem_ctx = tools.get("pubchem_json") if isinstance(tools, dict) else None
            if (
                isinstance(pubchem_ctx, dict) and pubchem_ctx.get("cid")
                and "داده PubChem" not in markdown
                and not (str(pubchem_ctx["cid"]) in markdown and "PubChem" in markdown)
            ):
                lines = [f"- CID: **{pubchem_ctx['cid']}**"]
                if pubchem_ctx.get("formula"):
                    lines.append(f"- فرمول: **{pubchem_ctx['formula']}**")
                if pubchem_ctx.get("molar_mass") is not None:
                    lines.append(f"- جرم مولی: **{float(pubchem_ctx['molar_mass']):.3f} g/mol**")
                if pubchem_ctx.get("tpsa") is not None or pubchem_ctx.get("xlogp") is not None:
                    lines.append(f"- TPSA: **{pubchem_ctx.get('tpsa')} Å²** · XLogP: **{pubchem_ctx.get('xlogp')}**")
                if pubchem_ctx.get("h_bond_donors") is not None:
                    lines.append(f"- دهنده/گیرنده پیوند H: **{pubchem_ctx.get('h_bond_donors')} / {pubchem_ctx.get('h_bond_acceptors')}**")
                if pubchem_ctx.get("exact_mass") is not None:
                    lines.append(f"- جرم دقیق: **{float(pubchem_ctx['exact_mass']):.4f} Da**")
                if pubchem_ctx.get("canonical_smiles"):
                    lines.append(f"- SMILES: `{pubchem_ctx['canonical_smiles']}`")
                if pubchem_ctx.get("iupac_name"):
                    lines.append(f"- نام IUPAC: {pubchem_ctx['iupac_name']}")
                markdown += "\n\n## داده PubChem (REST JSON)\n\n" + "\n".join(lines)

        def _action_key(a):
            t = a.get("type")
            if t == "predict_ph":
                return ("predict_ph", round(float(a.get("extra_ml") or a.get("volume_after_ml") or 0), 4))
            if t == "add_titrant":
                return ("add_titrant", round(float(a.get("volume_ml") or 0), 4))
            if t == "export_report":
                return ("export_report",)
            return json.dumps(a, sort_keys=True, ensure_ascii=False)

        actions = []
        index = {}
        candidates = list(result.get("actions") or []) + self._ai_actions(tools, context, question)
        for action in candidates:
            if not isinstance(action, dict) or not action.get("type"):
                continue
            key = _action_key(action)
            if key in index:
                prev = actions[index[key]]
                # prefer the engine's exact-value variant over the model's
                if isinstance(action.get("ph_after"), (int, float)) and not isinstance(prev.get("ph_after"), (int, float)):
                    actions[index[key]] = action
                continue
            index[key] = len(actions)
            actions.append(action)
        if actions and not rate_limited:
            markdown += "\n\n```scl-actions\n" + json.dumps(actions, ensure_ascii=False) + "\n```"

        return {
            "ok": bool(result.get("ok")),
            "error": error_code or result.get("error"),
            "error_code": error_code,
            "guest_reset": bool(result.get("guest_reset")),
            "parsed": parsed,
            "internal_computation": internal,
            "raw_text": result.get("raw_text") or "",
            "validation": result.get("validation") or {},
            "markdown": markdown,
            "actions": actions,
            "context_summary": context_text,
            "session_id": result.get("session_id") or self.controller.session_id,
            "agent_tools": tools,
        }

    def _ai_ask(self, params):
        question, tools = self._ai_prepare(params)
        if params and params.get("stream"):
            # serve() normally routes streaming here itself; keep a correct
            # non-streamed answer for direct in-process callers.
            params = {k: v for k, v in params.items() if k not in ("stream", "stream_id")}
        result = self.controller.ask_ai(question, {"agent_tools": tools})
        return self._ai_finalize(result, tools, question)

    def ai_stream(self, params):
        """Yield ("delta", text) live; finish with ("final", result_dict)."""
        question, tools = self._ai_prepare(params)
        gen = self.controller.ask_ai_stream(question, {"agent_tools": tools})
        result = None
        while True:
            try:
                chunk = next(gen)
            except StopIteration as stop:
                result = stop.value
                break
            yield ("delta", chunk)
        yield ("final", self._ai_finalize(result, tools, question))

    def _ai_new_session(self, params):
        session_id = self.controller.new_chat_session()
        return {"session_id": session_id}

    def _ai_delete_session(self, params):
        session_id = str((params or {}).get("session_id") or self.controller.session_id)
        self.controller.delete_chat_session(session_id)
        new_id = self.controller.new_chat_session()
        return {"session_id": new_id}

    # --- history -----------------------------------------------------------------------
    def _history_list(self, params):
        items = []
        for project in self.controller.list_experiments():
            try:
                meta = json.loads(project.get("meta") or "{}")
            except (TypeError, ValueError):
                meta = {}
            points = meta.get("points") or []
            items.append(
                {
                    "id": project.get("id"),
                    "name": project.get("name"),
                    "created_at": project.get("created_at"),
                    "context": meta.get("context") or {},
                    "points_count": len(points),
                    "last_ph": points[-1][1] if points and len(points[-1]) == 2 else None,
                }
            )
        return {"experiments": items}

    def _history_get(self, params):
        project_id = int((params or {}).get("id"))
        project = self.controller.get_experiment(project_id)
        if not project:
            raise ValueError("آزمایش یافت نشد")
        try:
            meta = json.loads(project.get("meta") or "{}")
        except (TypeError, ValueError):
            meta = {}
        return {
            "project": project,
            "context": meta.get("context") or {},
            "points": meta.get("points") or [],
        }

    def _history_delete(self, params):
        self.controller.delete_experiment(int((params or {}).get("id")))
        return {"deleted": True}

    def _history_save_current(self, params):
        project_id = self.controller.save_experiment((params or {}).get("name"))
        return {"id": project_id}

    # --- reports / project ----------------------------------------------------------------
    def _reports_export(self, params):
        params = params or {}
        kind = str(params.get("kind") or "json")
        path = str(params.get("path") or "")
        if not path:
            raise ValueError("مسیر خروجی مشخص نشده است")
        controller = self.controller
        context = controller.experiment_context()
        points = controller.titration_points()
        if kind == "json":
            write_json(path, controller.experiment_record())
        elif kind == "csv":
            write_csv(path, points)
        elif kind == "excel":
            write_excel(path, context, points)
        elif kind == "chartpng":
            render_chart_png(
                path, points,
                equivalence_ml=context.get("equivalence_volume_ml"),
            )
        elif kind == "pdf":
            state = controller.simulation_state()
            chart_path = None
            if points:
                handle = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                handle.close()
                chart_path = render_chart_png(
                    handle.name, points,
                    equivalence_ml=context.get("equivalence_volume_ml"),
                )
            sections = [
                ("مشخصات آزمایش", [
                    ("اسید", context.get("acid_name")),
                    ("غلظت اسید (mol/L)", context.get("acid_concentration")),
                    ("حجم اسید (mL)", context.get("acid_volume_ml")),
                    ("باز", context.get("base_name")),
                    ("غلظت باز (mol/L)", context.get("base_concentration")),
                    ("حجم افزوده (mL)", context.get("base_volume_ml")),
                    ("شناساگر", context.get("indicator")),
                    ("دما (°C)", context.get("temperature_c")),
                ]),
                ("نتایج محاسبه‌شده توسط موتور شیمی", [
                    ("pH فعلی", f"{state.get('ph', 0):.3f}"),
                    ("نقطه هم‌ارزی (mL)", context.get("equivalence_volume_ml")),
                    ("pH هم‌ارزی", state.get("equivalence_ph")),
                    ("حجم باقی‌مانده بورت (mL)", state.get("burette_remaining_ml")),
                    ("حجم محلول در بشر (mL)", state.get("beaker_volume_ml")),
                    ("تعداد نقاط اندازه‌گیری", len(controller.measured_points())),
                ]),
            ]
            summary = params.get("ai_summary") or self._ai_summary
            if summary:
                sections.append(("تحلیل دستیار هوشمند", summary))
            ReportGenerator().write_pdf(
                path, "گزارش آزمایش تیتراسیون — Smart Chemistry Lab",
                sections, chart_png=chart_path,
            )
        else:
            raise ValueError(f"نوع خروجی نامعتبر: {kind}")
        return {"path": path}

    def _reports_export_history(self, params):
        params = params or {}
        kind = str(params.get("kind") or "json")
        path = str(params.get("path") or "")
        if not path:
            raise ValueError("مسیر خروجی مشخص نشده است")
        data = self._history_get({"id": params.get("id")})
        points = [(p[0], p[1]) for p in data["points"] if len(p) == 2]
        record = experiment_record(data["context"], points)
        if kind == "json":
            write_json(path, record)
        elif kind == "csv":
            write_csv(path, points)
        else:
            raise ValueError(f"نوع خروجی نامعتبر: {kind}")
        return {"path": path}

    def _project_save(self, params):
        path = str((params or {}).get("path") or "")
        if not path:
            raise ValueError("مسیر پروژه مشخص نشده است")
        controller = self.controller
        project = {
            "context": controller.experiment_context(),
            "measured_points": controller.measured_points(),
            "titration_points": controller.titration_points(),
            "state": controller.simulation_state(),
        }
        write_project_file(path, project)
        return {"path": path}

    def _project_load(self, params):
        path = str((params or {}).get("path") or "")
        data = read_project_file(path)
        context = data.get("context") or {}
        if not context:
            raise ValueError("پرونده پروژه شرایط آزمایش ندارد")
        acid, base, indicator = _specs_from_context(context)
        state = self.controller.reset_simulation(acid, base, indicator)
        temperature = context.get("temperature_c")
        if isinstance(temperature, (int, float)):
            state = self.controller.apply_equipment(temperature_c=float(temperature))
        added = context.get("base_volume_ml")
        if isinstance(added, (int, float)) and float(added) > 0:
            state = self.controller.add_base(float(added))
        return {
            "context": context,
            "state": state,
            "curve": _curve_dict(self.controller),
        }

    # --- settings ----------------------------------------------------------------------------
    def _settings_apply_ai(self, params):
        params = params or {}
        mode = str(params.get("ai_mode") or "auto")
        if params.get("ai_url"):
            os.environ["AI_API_URL"] = str(params["ai_url"])
        if params.get("ai_key"):
            os.environ["AI_API_KEY"] = str(params["ai_key"])
        if params.get("ai_model"):
            os.environ["AI_MODEL"] = str(params["ai_model"])
        os.environ["AI_MODE"] = "openai" if mode == "direct" else mode
        from modules.ai_assistant.providers import get_provider

        self.controller.assistant.provider = get_provider(os.environ["AI_MODE"])
        return {"applied": True, "mode": mode}

    def _settings_apply_pubchem(self, params):
        base = str((params or {}).get("base_url") or "").strip().rstrip("/")
        if base and base.startswith(("http://", "https://")):
            import modules.chemical_database.pubchem_api as pubchem_api

            pubchem_api.PUG_REST_BASE = base
            if "/rest/pug" in base:
                pubchem_api.PUG_VIEW_BASE = base.replace("/rest/pug", "/rest/pug_view")
            return {"applied": True, "base_url": base}
        return {"applied": False}

    # --- qa seed (screenshot CLI only) ----------------------------------------------------------
    def _qa_seed(self, params):
        chem = Chemical(
            cid=887,
            name="Methanol",
            molecular_formula="CH4O",
            molecular_weight=32.042,
            iupac_name="methanol",
            canonical_smiles="CO",
            isomeric_smiles="CO",
            inchi="InChI=1S/CH4O/c1-2/h2H,1H3",
            inchi_key="OKKJLVSBKKSRGO-UHFFFAOYSA-N",
            exact_mass=32.0262,
            monoisotopic_mass=32.0262,
            tpsa=20.2,
            cas_number="67-56-1",
            synonyms=["Methanol", "methyl alcohol", "67-56-1"],
            source="PubChem",
            confidence="verified",
            safety={
                "available": True,
                "hazards": ["Flammable liquid and vapor", "Toxic if swallowed"],
                "ghs": [],
            },
        )
        self.controller.db.upsert_chemical(chem)
        self.controller.current_chemical = chem
        self.controller.reset_simulation(
            AcidSpec(name="اسید نمایشی", concentration_mol_l=0.1, volume_ml=25.0, kind="strong"),
            BaseSpec(name="باز نمایشی", concentration_mol_l=0.1, kind="strong"),
            "universal",
        )
        material = self.controller.add_material_from_chemical(chem, category="solvent")
        self.controller.save_experiment("آزمایش نمایشی پیش‌نمایش")
        atoms = [
            {"element": "C", "x": -1.25, "y": 0.0, "z": 0.0},
            {"element": "C", "x": -0.10, "y": 0.45, "z": 0.0},
            {"element": "O", "x": 1.05, "y": -0.35, "z": 0.0},
            {"element": "H", "x": -1.80, "y": -0.75, "z": 0.35},
            {"element": "H", "x": -1.55, "y": 0.80, "z": -0.35},
            {"element": "H", "x": -0.95, "y": 0.65, "z": 0.85},
            {"element": "H", "x": -0.25, "y": 1.50, "z": -0.35},
            {"element": "H", "x": 1.35, "y": -1.25, "z": 0.40},
            {"element": "H", "x": 1.55, "y": 0.30, "z": -0.60},
        ]
        bonds = [
            {"a": 0, "b": 1, "order": 1},
            {"a": 1, "b": 2, "order": 1},
            {"a": 0, "b": 3, "order": 1},
            {"a": 0, "b": 4, "order": 1},
            {"a": 0, "b": 5, "order": 1},
            {"a": 1, "b": 6, "order": 1},
            {"a": 2, "b": 7, "order": 1},
            {"a": 2, "b": 8, "order": 1},
        ]
        parsed = {
            "topic": "acid_base_neutralization",
            "status": "complete",
            "reactants": ["HA", "B"],
            "reaction": {
                "balanced_equation": "HA + B -> salt + water",
                "net_ionic_equation": "H+ + OH- -> H2O",
                "type": "neutralization",
            },
            "products": ["salt", "water"],
            "limiting_reactant": "HA",
            "explanation_fa": "این پاسخ نمایشی فقط برای بررسی چیدمان صفحه دستیار در اسکرین‌شات است.",
            "assumptions": ["محلول ایده‌آل در 25 درجه سلسیوس"],
            "warnings": ["همیشه از عینک ایمنی استفاده کنید."],
        }
        internal = {"ph": float(self.controller.simulation.current_ph()), "source": "chemistry_engine"}
        context = self.controller.experiment_context()
        return {
            "chemical": chemical_record(chem),
            "safety": chem.safety,
            "material": _material_dict(material),
            "molecule": {"title": "مولکول نمایشی — پیش‌نمایش رابط کاربری", "atoms": atoms, "bonds": bonds},
            "ai_result": {
                "ok": True,
                "parsed": parsed,
                "internal_computation": internal,
                "markdown": result_to_markdown(parsed, internal, context_summary(context)),
                "context_summary": context_summary(context),
            },
            "user_question": "واکنش را با معادله موازنه‌شده توضیح بده",
        }


# ---------------------------------------------------------------------------
# stdio server
# ---------------------------------------------------------------------------
def serve(engine: Engine, instream=None, outstream=None):
    instream = instream or sys.stdin
    outstream = outstream or sys.stdout
    if instream is None:
        instream = open(os.devnull, "r", encoding="utf-8")
    if outstream is None:
        outstream = open(os.devnull, "w", encoding="utf-8")
    # The JSON-lines protocol is UTF-8, but on Windows a piped stdio defaults
    # to cp1252: writing a Persian response then kills the engine with
    # UnicodeEncodeError mid-stream. Force UTF-8 on both ends.
    for _stream in (instream, outstream):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    for line in instream:
        line = line.strip()
        if not line:
            continue
        request_id = None
        try:
            request = json.loads(line)
            request_id = request.get("id")
            method = str(request.get("method") or "")
            params = request.get("params") or {}
            if method == "ai.ask" and params.get("stream"):
                sid = params.get("stream_id")
                final_result = None
                for kind, payload in engine.ai_stream(params):
                    if kind == "delta":
                        outstream.write(json.dumps(
                            {"id": request_id, "stream": True, "sid": sid, "delta": payload},
                            ensure_ascii=False) + "\n")
                        outstream.flush()
                    else:
                        final_result = payload
                response = {"id": request_id, "ok": True, "result": final_result}
            else:
                result = engine.handle(method, params)
                response = {"id": request_id, "ok": True, "result": result}
        except Exception as exc:  # noqa: BLE001 - report real errors to the UI
            response = {"id": request_id, "ok": False, "error": str(exc)}
        outstream.write(json.dumps(response, ensure_ascii=False) + "\n")
        outstream.flush()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Smart Chemistry Lab Python engine")
    parser.add_argument("--db", default=None, help="SQLite database path")
    parser.add_argument("--smoke", action="store_true", help="run a ping+lab smoke check and exit")
    args = parser.parse_args(argv)
    db_path = args.db or os.environ.get("SMART_LAB_DB") or str(
        Path(tempfile.gettempdir()) / "smart-chemistry-lab.db"
    )
    engine = None
    try:
        engine = Engine(db_path)
        if args.smoke:
            ping = engine.handle("ping")
            lab = engine.handle(
                "lab.reset",
                {
                    "acid": {"name": "HCl", "concentration": 0.1, "volume_ml": 25.0, "kind": "strong"},
                    "base": {"name": "NaOH", "concentration": 0.1, "kind": "strong"},
                    "indicator": "universal",
                },
            )
            print(json.dumps({"ping": ping, "ph0": lab["state"]["ph"], "eq_ml": lab["curve"]["equivalence_ml"]}, ensure_ascii=False))
            return 0
        serve(engine)
        return 0
    except Exception:
        import traceback

        traceback.print_exc()
        try:
            log_path = Path(db_path).parent / "engine-error.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(traceback.format_exc() + "\n")
        except Exception:
            pass
        return 1
    finally:
        if engine is not None:
            engine.close()


if __name__ == "__main__":
    raise SystemExit(main())
