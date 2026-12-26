"""Crater detection logging path: debug messages land in DebugLoggingTable and MoonAutoPilot has a craterDB."""
from Database import Database
from MoonAutoPilot import MoonAutoPilot


def test_logged_message_reads_back(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    db = Database(filename=str(tmp_path / "logging.db"), isOnline=False)
    assert db.conn is not None
    try:
        db.insert_debug_logging_table("WARNING: No circles dectected, attempting to locate ellipse")
        rows, isEmpty, isValid = db.query_table("DebugLoggingTable")
        assert isValid and not isEmpty
        assert [row[1] for row in rows] == ["WARNING: No circles dectected, attempting to locate ellipse"]
        assert rows[0][2] is not None  # log_time is filled in by the column default
    finally:
        db.close_database()


def test_new_moon_autopilot_has_working_crater_db(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    autopilot = MoonAutoPilot("fixture")
    craterDB = autopilot.craterDB
    assert isinstance(craterDB, Database)
    assert craterDB.conn is not None
    assert (tmp_path / "MoonCraterPositions.db").exists()
    try:
        craterDB.insert_debug_logging_table("No circles dectected, attempting to locate ellipse")
        rows, isEmpty, isValid = craterDB.query_table("DebugLoggingTable")
        assert isValid and not isEmpty
        assert rows[-1][1] == "No circles dectected, attempting to locate ellipse"
    finally:
        craterDB.close_database()
