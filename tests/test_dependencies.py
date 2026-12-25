"""Keep the vulnerable orjson package out of the environment (PYSEC-2026-4403/-4405/-4406)."""
from importlib.util import find_spec

import nicegui.json


def test_orjson_is_not_installed():
    assert find_spec("orjson") is None


def test_nicegui_serializes_with_the_patched_fork():
    assert nicegui.json.dumps.__module__ == "nicegui.json.orjson_wrapper"
    assert nicegui.json.orjson_wrapper.orjson.__name__ == "meteorjson"
