from database.database_manager import DatabaseManager
from modules.chemical_database.models import Material


def test_database_round_trip(tmp_path):
    db = DatabaseManager(str(tmp_path / "lab.db"))
    try:
        material = Material(
            name="نمونه آزمایشگاهی",
            formula="H2O",
            molar_mass=18.015,
            category="solvent",
            source="test",
            confidence="verified",
        )
        material_id = db.upsert_material(material)
        loaded = db.get_material(material_id)
        assert loaded is not None
        assert loaded.name == "نمونه آزمایشگاهی"
        assert loaded.molar_mass == 18.015

        project_id = db.create_project("پروژه آزمون")
        db.add_measurement(project_id, 1.25, 3.4)
        measurements = db.list_measurements(project_id)
        assert len(measurements) == 1
        assert measurements[0].ph == 3.4

        db.add_chat_message("session-1", "user", "سلام", validated=True)
        messages = db.list_chat_messages("session-1")
        assert [m.content for m in messages] == ["سلام"]
    finally:
        db.close()
