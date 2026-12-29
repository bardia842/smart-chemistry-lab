"""Real file export service (PDF / JSON / CSV / Excel / PNG / project file).

Every writer here works with the paths the user picked through QFileDialog
and returns the saved path (or raises OSError/ValueError with a real,
understandable message). Nothing is written to hard-coded locations.

Exported data always comes from the Chemistry Engine / PubChem layer:
- titration points ``[(volume_ml, pH), ...]`` come from the simulation,
- chemical records come from ``Chemical``/material dicts built by the
  controller (never invented numbers).
"""

import json
from datetime import datetime, timezone
from pathlib import Path


def _num(value, digits=4):
    try:
        return round(float(value), digits)
    except (TypeError, ValueError):
        return value


def chemical_record(chem) -> dict:
    """Full JSON record for a Chemical/Material-like object or dict.

    Missing values stay ``None`` (the UI renders them as
    «داده موجود نیست»); nothing is fabricated.
    """
    if chem is None:
        return {}
    if isinstance(chem, dict):
        get = chem.get
    else:
        get = lambda key, default=None: getattr(chem, key, default)  # noqa: E731
    def first(*keys):
        for key in keys:
            value = get(key)
            if value is not None and value != "":
                return value
        return None

    mass = first("molar_mass", "molecular_weight", "weight")
    record = {
        "cid": first("cid"),
        "cas": first("cas", "cas_number"),
        "name": first("name", "display_name"),
        "formula": first("formula", "molecular_formula"),
        "molar_mass_g_mol": _num(mass),
        "smiles": first("smiles", "canonical_smiles"),
        "isomeric_smiles": first("isomeric_smiles"),
        "inchi": first("inchi"),
        "inchikey": first("inchikey", "inchi_key"),
        "iupac_name": first("iupac_name", "iupac"),
        "molecular_weight": _num(mass),
        "exact_mass": _num(first("exact_mass", "monoisotopic_exact_mass")),
        "monoisotopic_mass": _num(first("monoisotopic_mass", "monoisotopic_exact_mass", "exact_mass")),
        "tpsa": _num(first("tpsa")),
        "complexity": _num(first("complexity")),
        "charge": first("charge", "formal_charge"),
        "xlogp": _num(first("xlogp")),
        "h_bond_donors": first("h_bond_donors", "h_bond_donor_count", "hbond_donor_count"),
        "h_bond_acceptors": first("h_bond_acceptors", "h_bond_acceptor_count", "hbond_acceptor_count"),
        "rotatable_bonds": first("rotatable_bonds", "rotatable_bond_count"),
        "heavy_atoms": first("heavy_atoms", "heavy_atom_count"),
        "synonyms": get("synonyms") or [],
        "safety": get("safety") or {},
        "source": get("source") or "PubChem",
        "fetched_at": get("fetched_at") or datetime.now(timezone.utc).isoformat(),
    }
    return record


def experiment_record(context: dict, points, extra: dict = None) -> dict:
    """Structured experiment record used by JSON/CSV/Excel/PDF exports."""
    context = context or {}
    record = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "experiment": {
            "acid_name": context.get("acid_name"),
            "acid_concentration_mol_l": _num(context.get("acid_concentration")),
            "acid_volume_ml": _num(context.get("acid_volume_ml")),
            "acid_kind": context.get("acid_kind"),
            "acid_kas": context.get("acid_kas"),
            "acid_protons": context.get("acid_protons"),
            "base_name": context.get("base_name"),
            "base_concentration_mol_l": _num(context.get("base_concentration")),
            "base_volume_ml": _num(context.get("base_volume_ml")),
            "base_kind": context.get("base_kind"),
            "base_kb": _num(context.get("base_kb")),
            "base_hydroxides": context.get("base_hydroxides"),
            "indicator": context.get("indicator"),
            "temperature_c": _num(context.get("temperature_c")),
            "equivalence_volume_ml": _num(context.get("equivalence_volume_ml")),
            "equivalence_ph": _num(context.get("equivalence_ph")),
            "measured_ph": _num(context.get("measured_ph")),
        },
        "titration_points": [
            {"volume_ml": _num(volume), "ph": _num(ph)} for volume, ph in (points or [])
        ],
    }
    if extra:
        record.update(extra)
    return record


def write_json(path, data) -> str:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return str(target)


def write_csv(path, points) -> str:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = ["volume_ml,ph"]
    for volume, ph in points or []:
        lines.append(f"{_num(volume)},{_num(ph)}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(target)


def write_excel(path, context, points, sheet_title: str = "Titration") -> str:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_title[:31] or "Titration"
    sheet.sheet_properties.pageSetUpPr.fitToPage = True

    header_fill = PatternFill("solid", fgColor="0284C7")
    header_font = Font(bold=True, color="FFFFFF")

    def _header(row, cells):
        for col, value in enumerate(cells, start=1):
            cell = sheet.cell(row=row, column=col, value=value)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

    context = context or {}
    sheet.merge_cells("A1:E1")
    title_cell = sheet["A1"]
    title_cell.value = "Smart Chemistry Lab — Titration Report"
    title_cell.font = Font(bold=True, size=14, color="0284C7")
    sheet["A2"] = f"Exported at: {datetime.now(timezone.utc).isoformat()}"

    row = 4
    _header(row, ["Parameter", "Value", "Parameter", "Value", "Note"])
    pairs = [
        ("Acid name", context.get("acid_name"), "Base name", context.get("base_name"), ""),
        ("Acid concentration (mol/L)", _num(context.get("acid_concentration")), "Base concentration (mol/L)", _num(context.get("base_concentration")), ""),
        ("Acid volume (mL)", _num(context.get("acid_volume_ml")), "Base volume added (mL)", _num(context.get("base_volume_ml")), ""),
        ("Acid kind", context.get("acid_kind"), "Base kind", context.get("base_kind"), ""),
        ("Acid Ka values", context.get("acid_kas"), "Base Kb", _num(context.get("base_kb")), ""),
        ("Indicator", context.get("indicator"), "Temperature (°C)", _num(context.get("temperature_c")), ""),
        ("Equivalence volume (mL)", _num(context.get("equivalence_volume_ml")), "Equivalence pH", _num(context.get("equivalence_ph")), ""),
        ("Measured pH now", _num(context.get("measured_ph")), "Points exported", len(points or []), ""),
    ]
    row += 1
    for values in pairs:
        for col, value in enumerate(values, start=1):
            sheet.cell(row=row, column=col, value=value)
        row += 1

    row += 1
    _header(row, ["Volume (mL)", "pH", "", "", ""])
    row += 1
    for volume, ph in points or []:
        sheet.cell(row=row, column=1, value=_num(volume))
        sheet.cell(row=row, column=2, value=_num(ph))
        row += 1

    for column, width in zip("ABCDE", (30, 20, 30, 20, 24)):
        sheet.column_dimensions[column].width = width
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(str(target))
    return str(target)


def write_project_file(path, project: dict) -> str:
    """Save a reopenable experiment project (conditions + titration points
    + saved materials + equipment)."""
    payload = dict(project or {})
    payload.setdefault("format", "smart-chemistry-lab/project")
    payload.setdefault("version", 1)
    payload.setdefault("saved_at", datetime.now(timezone.utc).isoformat())
    return write_json(path, payload)


def read_project_file(path) -> dict:
    target = Path(path)
    data = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("پرونده پروژه معتبر نیست.")
    return data


def bundled_font_files() -> list:
    font_dir = Path(__file__).resolve().parents[2] / "assets" / "fonts"
    if not font_dir.exists():
        return []
    return [
        str(path) for path in sorted(font_dir.iterdir())
        if path.suffix.lower() in (".ttf", ".otf")
    ]


def register_plot_fonts() -> str:
    """Make the bundled Vazirmatn available to Matplotlib with or without Qt.

    Returns the font family name to use ("Vazirmatn" when registration
    succeeded, otherwise a safe fallback).
    """
    try:
        from app.styles.theme import register_fonts

        register_fonts(_NullApp())
        return "Vazirmatn"
    except Exception:  # noqa: BLE001 - Qt-less engine path
        pass
    try:
        from matplotlib import font_manager

        for font_file in bundled_font_files():
            font_manager.fontManager.addfont(font_file)
        return "Vazirmatn"
    except Exception:  # noqa: BLE001
        return "DejaVu Sans"


def render_chart_png(path, points, equivalence_ml=None, title=None) -> str:
    """Render the titration curve to PNG with Matplotlib (English labels so
    headless rendering never depends on BiDi shaping)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = register_plot_fonts()

    points = list(points or [])
    if not points:
        raise ValueError("برای رسم نمودار، داده‌ای از آزمایش وجود ندارد.")
    xs = [float(v) for v, _ in points]
    ys = [float(p) for _, p in points]
    fig, axis = plt.subplots(figsize=(8, 5), dpi=150)
    axis.plot(xs, ys, color="#0284C7", linewidth=2)
    if equivalence_ml:
        try:
            eq_x = float(equivalence_ml)
            axis.axvline(eq_x, color="#E11D48", linestyle="--", linewidth=1.2)
            axis.text(
                eq_x, max(ys) * 0.92, f"  Equivalence ≈ {eq_x:.2f} mL",
                color="#E11D48", fontsize=10, va="top",
            )
        except (TypeError, ValueError):
            pass
    axis.set_xlabel("Base volume (mL)")
    axis.set_ylabel("pH")
    axis.set_title(title or "Titration Curve — Smart Chemistry Lab")
    axis.grid(True, alpha=0.3)
    axis.set_xlim(0, max(xs) * 1.05 if xs else 1)
    axis.set_ylim(0, 14)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(target), bbox_inches="tight")
    plt.close(fig)
    return str(target)


class _NullApp:
    """Minimal stand-in so text rendering works without a QApplication
    (Matplotlib/PyQtGraph paths) as well as with one."""

    def setFont(self, *_args, **_kwargs):  # noqa: D102
        pass
