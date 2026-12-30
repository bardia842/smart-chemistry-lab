import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from .models import Project, Measurement, ChatMessage


class DatabaseManager:
    def __init__(self, path: str = "smart_chemistry_lab.db"):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.connection = sqlite3.connect(self.path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self._ensure_schema()

    def _ensure_schema(self):
        with self._lock:
            cur = self.connection.cursor()
            cur.executescript(
                """
                CREATE TABLE IF NOT EXISTS chemicals (
                    cid INTEGER PRIMARY KEY,
                    name TEXT,
                    molecular_formula TEXT,
                    molecular_weight REAL,
                    iupac_name TEXT,
                    canonical_smiles TEXT,
                    isomeric_smiles TEXT,
                    inchi TEXT,
                    inchi_key TEXT,
                    exact_mass REAL,
                    monoisotopic_mass REAL,
                    cas_number TEXT,
                    synonyms TEXT,
                    properties TEXT,
                    fetched_at TEXT
                );
                CREATE TABLE IF NOT EXISTS materials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    formula TEXT,
                    smiles TEXT,
                    molar_mass REAL,
                    category TEXT,
                    is_acid INTEGER,
                    is_base INTEGER,
                    ka REAL,
                    kb REAL,
                    color TEXT,
                    hazard TEXT,
                    source TEXT,
                    confidence TEXT,
                    active INTEGER,
                    created_at TEXT
                );
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    created_at TEXT,
                    meta TEXT
                );
                CREATE TABLE IF NOT EXISTS measurements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER,
                    volume_ml REAL,
                    ph REAL,
                    timestamp TEXT,
                    FOREIGN KEY(project_id) REFERENCES projects(id)
                );
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    role TEXT,
                    content TEXT,
                    model TEXT,
                    validated INTEGER,
                    created_at TEXT
                );
                """
            )
            self.connection.commit()

    def now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def upsert_chemical(self, chem) -> None:
        with self._lock:
            self.connection.execute(
                """
                INSERT INTO chemicals (
                    cid, name, molecular_formula, molecular_weight, iupac_name,
                    canonical_smiles, isomeric_smiles, inchi, inchi_key, exact_mass,
                    monoisotopic_mass, cas_number, synonyms, properties, fetched_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(cid) DO UPDATE SET
                    name=excluded.name,
                    molecular_formula=excluded.molecular_formula,
                    molecular_weight=excluded.molecular_weight,
                    iupac_name=excluded.iupac_name,
                    canonical_smiles=excluded.canonical_smiles,
                    isomeric_smiles=excluded.isomeric_smiles,
                    inchi=excluded.inchi,
                    inchi_key=excluded.inchi_key,
                    exact_mass=excluded.exact_mass,
                    monoisotopic_mass=excluded.monoisotopic_mass,
                    cas_number=excluded.cas_number,
                    synonyms=excluded.synonyms,
                    properties=excluded.properties,
                    fetched_at=excluded.fetched_at
                """,
                (
                    chem.cid, chem.name, chem.molecular_formula, chem.molecular_weight,
                    chem.iupac_name, chem.canonical_smiles, chem.isomeric_smiles,
                    chem.inchi, chem.inchi_key, chem.exact_mass, chem.monoisotopic_mass,
                    chem.cas_number, json.dumps(chem.synonyms, ensure_ascii=False),
                    json.dumps(chem.__dict__, ensure_ascii=False, default=str), self.now_iso(),
                ),
            )
            self.connection.commit()

    def get_chemical_by_cid(self, cid: int):
        from modules.chemical_database.parser import chemical_from_json
        with self._lock:
            row = self.connection.execute(
                "SELECT properties FROM chemicals WHERE cid=?", (int(cid),)
            ).fetchone()
        if not row:
            return None
        return chemical_from_json(row["properties"])

    def get_chemical_by_name(self, name: str):
        from modules.chemical_database.parser import chemical_from_json
        with self._lock:
            row = self.connection.execute(
                "SELECT properties FROM chemicals WHERE name=? OR iupac_name=?", (name, name)
            ).fetchone()
        if not row:
            return None
        return chemical_from_json(row["properties"])

    def list_chemicals(self, limit=100):
        from modules.chemical_database.parser import chemical_from_json
        with self._lock:
            rows = self.connection.execute(
                "SELECT properties FROM chemicals ORDER BY cid LIMIT ?", (limit,)
            ).fetchall()
        return [chemical_from_json(r["properties"]) for r in rows]

    def upsert_material(self, material) -> int:
        with self._lock:
            existing = self.connection.execute(
                "SELECT id FROM materials WHERE name=?", (material.name,)
            ).fetchone()
            data = (
                material.name, material.formula, material.smiles, material.molar_mass,
                material.category, int(material.is_acid), int(material.is_base),
                material.ka, material.kb, material.color, material.hazard,
                material.source, material.confidence, int(material.active), self.now_iso(),
            )
            if existing:
                self.connection.execute(
                    """
                    UPDATE materials SET name=?, formula=?, smiles=?, molar_mass=?, category=?,
                    is_acid=?, is_base=?, ka=?, kb=?, color=?, hazard=?, source=?,
                    confidence=?, active=?, created_at=? WHERE id=?
                    """,
                    data + (existing["id"],),
                )
                mid = existing["id"]
            else:
                cur = self.connection.execute(
                    """
                    INSERT INTO materials (
                        name, formula, smiles, molar_mass, category, is_acid, is_base,
                        ka, kb, color, hazard, source, confidence, active, created_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    data,
                )
                mid = cur.lastrowid
            self.connection.commit()
            return mid

    def list_materials(self, active_only=True):
        with self._lock:
            if active_only:
                rows = self.connection.execute(
                    "SELECT * FROM materials WHERE active=1 ORDER BY id"
                ).fetchall()
            else:
                rows = self.connection.execute(
                    "SELECT * FROM materials ORDER BY id"
                ).fetchall()
        return [self._row_to_material(r) for r in rows]

    def get_material(self, mid: int):
        with self._lock:
            row = self.connection.execute(
                "SELECT * FROM materials WHERE id=?", (mid,)
            ).fetchone()
        return self._row_to_material(row) if row else None

    @staticmethod
    def _row_to_material(row) -> "Material":
        from modules.chemical_database.models import Material
        return Material(
            id=row["id"], name=row["name"], formula=row["formula"], smiles=row["smiles"],
            molar_mass=row["molar_mass"], category=row["category"],
            is_acid=bool(row["is_acid"]), is_base=bool(row["is_base"]),
            ka=row["ka"], kb=row["kb"], color=row["color"] or "#4aa3ff",
            hazard=row["hazard"] or "", source=row["source"],
            confidence=row["confidence"], active=bool(row["active"]),
        )

    def create_project(self, name: str, meta: dict = None) -> int:
        with self._lock:
            cur = self.connection.execute(
                "INSERT INTO projects (name, created_at, meta) VALUES (?,?,?)",
                (name, self.now_iso(), json.dumps(meta or {}, ensure_ascii=False)),
            )
            self.connection.commit()
            return cur.lastrowid

    def add_measurement(self, project_id: int, volume_ml: float, ph: float) -> None:
        with self._lock:
            self.connection.execute(
                "INSERT INTO measurements (project_id, volume_ml, ph, timestamp) VALUES (?,?,?,?)",
                (project_id, volume_ml, ph, self.now_iso()),
            )
            self.connection.commit()

    def list_measurements(self, project_id: int):
        with self._lock:
            rows = self.connection.execute(
                "SELECT * FROM measurements WHERE project_id=? ORDER BY id", (project_id,)
            ).fetchall()
        return [Measurement(**dict(r)) for r in rows]

    def add_chat_message(self, session_id, role, content, model="", validated=False) -> None:
        with self._lock:
            self.connection.execute(
                "INSERT INTO chat_messages (session_id, role, content, model, validated, created_at) VALUES (?,?,?,?,?,?)",
                (session_id, role, content, model, int(validated), self.now_iso()),
            )
            self.connection.commit()

    def list_chat_messages(self, session_id: str):
        with self._lock:
            rows = self.connection.execute(
                "SELECT * FROM chat_messages WHERE session_id=? ORDER BY id", (session_id,)
            ).fetchall()
        return [ChatMessage(**dict(r)) for r in rows]

    # --- experiment history / reports / editing -----------------------------
    def list_projects(self, project_type: str = None):
        """List saved experiments (dict rows, most recent first).

        The ``projects`` table has no ``type`` column; ``project_type`` is
        matched against the JSON ``meta`` payload (``meta.type``) in Python.
        """
        with self._lock:
            rows = self.connection.execute(
                "SELECT * FROM projects ORDER BY id DESC"
            ).fetchall()
        projects = [dict(row) for row in rows]
        if project_type:
            filtered = []
            for project in projects:
                try:
                    meta = json.loads(project.get("meta") or "{}")
                except (TypeError, ValueError):
                    meta = {}
                # Strict match: rows without an explicit type (e.g. the
                # startup session project) are NOT experiments — defaulting
                # them to "experiment" spammed the history with one empty
                # entry per engine launch.
                if meta.get("type") == project_type:
                    filtered.append(project)
            return filtered
        return projects

    def get_project(self, project_id: int):
        with self._lock:
            row = self.connection.execute(
                "SELECT * FROM projects WHERE id=?", (project_id,)
            ).fetchone()
        return dict(row) if row else None

    def delete_project(self, project_id: int):
        with self._lock:
            self.connection.execute(
                "DELETE FROM measurements WHERE project_id=?", (project_id,)
            )
            self.connection.execute("DELETE FROM projects WHERE id=?", (project_id,))
            self.connection.commit()

    def update_material(self, material_id: int, **fields):
        allowed = {
            "name", "formula", "smiles", "molar_mass", "category",
            "is_acid", "is_base", "ka", "kb", "color", "hazard",
            "source", "confidence", "active",
        }
        updates = {key: value for key, value in fields.items() if key in allowed}
        if not updates:
            return self.get_material(material_id)
        assignments = ", ".join(f"{key}=?" for key in updates)
        with self._lock:
            self.connection.execute(
                f"UPDATE materials SET {assignments} WHERE id=?",
                list(updates.values()) + [material_id],
            )
            self.connection.commit()
            row = self.connection.execute(
                "SELECT * FROM materials WHERE id=?", (material_id,)
            ).fetchone()
        return dict(row) if row else None

    def delete_material(self, material_id: int):
        """Soft-delete: keep the row (history-safe), mark inactive."""
        with self._lock:
            self.connection.execute(
                "UPDATE materials SET active=0 WHERE id=?", (material_id,)
            )
            self.connection.commit()

    def hard_delete_material(self, material_id: int):
        with self._lock:
            self.connection.execute(
                "DELETE FROM materials WHERE id=?", (material_id,)
            )
            self.connection.commit()

    def list_chat_sessions(self):
        """Distinct chat session ids, most recent first."""
        with self._lock:
            rows = self.connection.execute(
                "SELECT session_id, MAX(id) AS last_id FROM chat_messages "
                "GROUP BY session_id ORDER BY last_id DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_chat_session(self, session_id: str):
        with self._lock:
            self.connection.execute(
                "DELETE FROM chat_messages WHERE session_id=?", (session_id,)
            )
            self.connection.commit()

    def close(self):
        with self._lock:
            self.connection.close()
