"""The scene gallery that comes with Light Studio."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any

from homeassistant.util import color as color_util

from .lamp import Caps, Light, point

PRESETS_FILE = Path(__file__).parent / "presets.json"
WARM_WHITE = 2700
LANGUAGES = ("en", "de")  # each scene and group has a name in all of them


@dataclass(frozen=True)
class Look:
    """Colors and brightness of a preset at one time of day."""

    bri: float
    kelvin: int | None
    colors: tuple[Light, ...]


@dataclass(frozen=True)
class Preset:
    """A scene of the gallery."""

    id: str
    names: dict[str, str]
    looks: tuple[tuple[int, Look], ...]

    def title(self, language: str) -> str:
        """Return the name in a language such as de or de-AT, else in English."""
        return self.names.get(language.split("-")[0], self.names["en"])

    def look(self, hour: int) -> Look:
        """Return the look for an hour."""
        return [look for start, look in self.looks if start <= hour][-1]

    def next_change(self, hour: int) -> int | None:
        """Return the hour of the next look today, 24 for midnight."""
        if len(self.looks) < 2:
            return None
        return min((start for start, _ in self.looks if start > hour), default=24)


@dataclass
class Gallery:
    """All presets."""

    presets: dict[str, Preset] = field(default_factory=dict)

    def find(self, name: str) -> Preset | None:
        """Find a preset by id or by its name in any language."""
        if preset := self.presets.get(name):
            return preset
        wanted = name.strip().casefold()
        for preset in self.presets.values():
            if wanted in map(str.casefold, preset.names.values()):
                return preset
        return None


def _color(raw: Mapping[str, Any]) -> Light:
    red, green, blue = color_util.rgb_hex_to_rgb_list(raw["hex"])
    hue, sat = color_util.color_RGB_to_hs(red, green, blue)
    light: Light = {"m": "c", "h": hue, "s": sat}
    if "xy" in raw:
        light["xy"] = raw["xy"]
    if "bri" in raw:
        light["b"] = raw["bri"]
    return light


def _look(raw: Mapping[str, Any]) -> Look:
    return Look(
        bri=raw["bri"],
        kelvin=raw.get("kelvin"),
        colors=tuple(_color(color) for color in raw.get("colors", ())),
    )


def load_gallery() -> Gallery:
    """Read the presets from disk, call it in the executor."""
    raw = json.loads(PRESETS_FILE.read_text(encoding="utf-8"))
    gallery = Gallery()
    for item in raw["presets"]:
        steps = item.get("day") or [{"hour": 0, **item}]
        gallery.presets[item["id"]] = Preset(
            id=item["id"],
            names={language: item[language] for language in LANGUAGES},
            looks=tuple((step["hour"], _look(step)) for step in steps),
        )
    return gallery


def paint(lamps: Mapping[str, Caps], look: Look, offset: int = 0) -> dict[str, Light]:
    """Spread a look over the lamps of a room."""
    result: dict[str, Light] = {}
    index = 0
    for lamp, caps in lamps.items():
        if not caps.dim:
            continue
        if look.kelvin:
            result[lamp] = {"on": True, "m": "w", "k": look.kelvin, "b": look.bri}
        elif caps.color:
            count = len(look.colors)
            color = look.colors[(index + offset) % count]
            result[lamp] = {"b": look.bri, **color, "on": True}
            if caps.segments > 1 and count > 1:
                result[lamp]["seg"] = [
                    point(look.colors[(index + offset + part) % count])
                    for part in range(caps.segments)
                ]
            index += 1
        else:
            result[lamp] = {"on": True, "m": "w", "k": WARM_WHITE, "b": look.bri}
    return result
