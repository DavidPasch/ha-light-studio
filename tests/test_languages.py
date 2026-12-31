"""All texts follow the language of Home Assistant."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.light_studio.const import DOMAIN
from custom_components.light_studio.presets import LANGUAGES, load_gallery

from .test_api import call

FOLDER = Path(__file__).parent.parent / "custom_components" / DOMAIN


def _keys(raw: Any, path: str = "") -> set[str]:
    if not isinstance(raw, dict):
        return {path}
    return {key for name in raw for key in _keys(raw[name], f"{path}/{name}")}


def test_same_texts() -> None:
    """No text is missing in a language."""
    files = {
        file.stem: _keys(json.loads(file.read_text(encoding="utf-8")))
        for file in (FOLDER / "translations").glob("*.json")
    }
    assert set(files) == set(LANGUAGES)
    for keys in files.values():
        assert keys == files["en"]


def test_names_of_presets() -> None:
    """A name comes in the language, or in English."""
    preset = next(p for p in load_gallery().presets.values() if p.id == "mulled_wine")
    assert preset.title("de-AT") == "Glühwein"
    assert preset.title("fr") == "Mulled wine"


@pytest.mark.parametrize(
    ("language", "home", "none"),
    [("de", "Ganzes Haus", "Ohne Raum"), ("en", "Whole home", "No room")],
)
async def test_names_of_rooms(
    hass: HomeAssistant, lamps, language: str, home: str, none: str
) -> None:
    """Rooms that are not areas follow the language as well."""
    hass.config.language = language
    entry = MockConfigEntry(domain=DOMAIN, data={"lamps": sorted(lamps)})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.runtime_data.room_name("home") == home
    assert entry.runtime_data.room_name("none") == none


async def test_errors_have_a_key(hass: HomeAssistant, entry, hass_ws_client) -> None:
    """The page shows errors in the language of the person."""
    texts = json.loads((FOLDER / "translations" / "en.json").read_text("utf-8"))
    client = await hass_ws_client(hass)
    for kind, data in {
        "lamp_unknown": ("lamp/remove", {"lamp": "light.gone"}),
        "lamp_missing": ("lamp/add", {"lamp": "light.gone"}),
        "lamp_known": ("lamp/add", {"lamp": "light.wled"}),
        "lamp_unsuitable": (
            "lamp/replace",
            {"lamp": "light.wled", "new": "light.gone"},
        ),
    }.items():
        msg = await call(client, data[0], **data[1])
        assert msg["error"]["translation_key"] == kind
        assert kind in texts["exceptions"]
