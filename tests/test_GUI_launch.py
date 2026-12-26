"""Launch tests for GUI.main().

A stand-in ``nicegui`` module replaces the real one for each test, so these
tests never start a server and do not depend on NiceGUI's runtime state.
"""
import sys
import types
from unittest.mock import Mock

import pytest

import GUI


@pytest.fixture
def fake_ui(monkeypatch):
    """Put a stand-in nicegui module in place and return its ``ui`` object."""
    ui = types.SimpleNamespace(run=Mock())
    fake_nicegui = types.ModuleType("nicegui")
    fake_nicegui.ui = ui
    monkeypatch.setitem(sys.modules, "nicegui", fake_nicegui)
    return ui


def test_main_runs_ui_with_reload_off(fake_ui, monkeypatch):
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.delenv("FORCE_HEADLESS", raising=False)

    GUI.main()

    fake_ui.run.assert_called_once_with(root=GUI.build_page, reload=False)


def test_main_exits_without_display(fake_ui, monkeypatch, capsys):
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("FORCE_HEADLESS", raising=False)

    with pytest.raises(SystemExit) as exit_info:
        GUI.main()

    assert exit_info.value.code == 1
    assert "No display found" in capsys.readouterr().out
    fake_ui.run.assert_not_called()


def test_main_exits_when_headless_forced(fake_ui, monkeypatch, capsys):
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.setenv("FORCE_HEADLESS", "1")

    with pytest.raises(SystemExit) as exit_info:
        GUI.main()

    assert exit_info.value.code == 1
    assert "No display found" in capsys.readouterr().out
    fake_ui.run.assert_not_called()
