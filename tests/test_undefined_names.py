"""Exercise the code paths that used to hit undefined names (ruff F821). No hardware needed."""
import importlib
import sys
import types

import pytest

import Database as database_module
import GlobalConstants as GC
from Crater import Crater
from Database import Database
from KinematicEquations import KinematicEquations
from MoonAutoPilot import MoonAutoPilot
from Power import Power


def test_sense_update_without_client_skips_and_warns(monkeypatch, capsys):
    # MainApp reads this at import time and GlobalConstants.py does not define it, so the value is test-only
    monkeypatch.setattr(GC, "RADIO_BUTTON_VALUES", ["WEEK VIEW", "MONTH VIEW"], raising=False)
    monkeypatch.delitem(sys.modules, "MainApp", raising=False)
    main_app = importlib.import_module("MainApp")
    monkeypatch.delitem(sys.modules, "MainApp")

    assert main_app.sense is None
    main_app.sense_updating(None, "PROD")
    assert "PROD update skipped" in capsys.readouterr().out


def test_store_data_writes_hour_and_day_of_year(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    power = Power("301-00001-A:1", False, 0.1, 60.0, 11.9, 4.51)
    row_id = power.store_data(0.1, 53.5, 60.0, "2024-04-07T06:49:22+0000")
    assert row_id >= 1
    rows = power.db.query_table("DayGraphTable")[0]
    assert rows == [(row_id, None, None, 53.5, 600, 98)]
    assert power.store_data(0.1, 53.5, 60.0, "not a date") == -1
    power.db.close_database()
    assert power.store_data(0.1, 53.5, 60.0, "2024-04-07T06:49:22+0000") == -1


@pytest.fixture
def online_config(monkeypatch):
    config = {"STRONG_BOX_GUI_DB_URL": "libsql://example", "STRONG_BOX_GUI_DB_TOKEN": "fixture-token"}
    monkeypatch.setattr(database_module, "dotenv_values", lambda: config)


def test_online_database_without_libsql_reports_it(online_config, monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "libsql_experimental", None)
    assert Database(isOnline=True).conn is None
    assert "libsql_experimental" in capsys.readouterr().out


def test_online_database_does_not_print_token(online_config, monkeypatch, capsys):
    connection = types.SimpleNamespace(sync=lambda: None)
    fake = types.SimpleNamespace(connect=lambda *args, **kwargs: connection)
    monkeypatch.setitem(sys.modules, "libsql_experimental", fake)
    assert Database(isOnline=True).conn is connection
    assert "fixture-token" not in capsys.readouterr().out


def test_missing_graph_table_is_prepopulated():
    # A separate connection cannot see an in-memory database, which reaches the "table missing" branch
    database = Database(":memory:")
    assert database.conn is not None
    assert len(database.query_table("DayGraphTable")[0]) == 365 * 24
    database.close_database()


def test_crater_checks_longitude_and_latitude(monkeypatch):
    # These limits are not defined in GlobalConstants.py yet, so the values here are test-only
    monkeypatch.setattr(GC, "MIN_CAMERA_DEFINED_CRATER_DIAMETER", 100, raising=False)
    monkeypatch.setattr(GC, "MAX_PHYSICAL_CRATER_DIAMETER", 1000, raising=False)

    crater = Crater("Shackleton", 500, (1, 2, 30.0, -40.0))
    assert crater.get_lat_long_position() == (-40.0, 30.0)
    assert crater.get_x_y_position() == (1, 2)
    assert not hasattr(Crater("bad longitude", 500, (1, 2, -181.0, 0.0)), "longitude")
    assert not hasattr(Crater("bad latitude", 500, (1, 2, 0.0, -91.0)), "latitude")


def test_kinematics_final_velocity_and_acceleration_message(capsys):
    result = KinematicEquations("?", 2.0, 4.0, 20.0, "?")
    assert result.vf == 8.0
    assert "acceleration = ? are unknown" in capsys.readouterr().out


def test_kinematics_unknown_distance_is_reported_not_invented(capsys):
    result = KinematicEquations(10.0, 0.0, 5.0, "?", 2.0)
    assert result.dd == "?"
    assert "not implemented" in capsys.readouterr().out


def test_kinematics_solves_acceleration_and_distance():
    result = KinematicEquations(10.0, 0.0, 5.0, "?", "?")
    assert (result.a, result.dd) == (2.0, 25.0)


def test_crater_grid_pattern_fails_loudly(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # MoonAutoPilot creates MoonCraterPositions.db in the working directory
    with pytest.raises(NotImplementedError):
        MoonAutoPilot("fixture").store_crater_grid_pattern(1, 2)
