"""What a lamp can do, how its light is stored and how it is set again.

A stored light is a small dict:
  on    bool
  b     brightness in percent, 1 to 100
  m     "c" color, "w" white, "s" only on and off
  h, s  hue and saturation of a color, xy its exact value if the lamp reports it
  k     color temperature in kelvin of a white
  fx    effect of the lamp
  seg   colors along a light strip with segments, each with h, s and maybe xy
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import math
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_MODE,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_EFFECT,
    ATTR_EFFECT_LIST,
    ATTR_HS_COLOR,
    ATTR_MAX_COLOR_TEMP_KELVIN,
    ATTR_MIN_COLOR_TEMP_KELVIN,
    ATTR_SUPPORTED_COLOR_MODES,
    ATTR_XY_COLOR,
    ColorMode,
    LightEntityFeature,
)
from homeassistant.const import (
    ATTR_SUPPORTED_FEATURES,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import State
from homeassistant.util import color as color_util

Light = dict[str, Any]

COLOR_MODES = {
    ColorMode.HS,
    ColorMode.XY,
    ColorMode.RGB,
    ColorMode.RGBW,
    ColorMode.RGBWW,
}
# Names under which integrations report "no effect".
NO_EFFECT = ("off", "none", "solid", "no effect", "")


@dataclass(frozen=True)
class Caps:
    """Abilities of a lamp."""

    color: bool = False
    temp: bool = False
    dim: bool = False
    transition: bool = False
    min_k: int = 2000
    max_k: int = 6500
    effects: tuple[str, ...] = ()
    # Parts of a gradient light strip that can have their own colors.
    segments: int = 0


def available(state: State | None) -> bool:
    """Return True if the lamp can be reached."""
    return state is not None and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)


def caps_of(state: State) -> Caps:
    """Read the abilities of a lamp from its state."""
    if state.domain != "light":
        return Caps()
    attrs = state.attributes
    modes = set(attrs.get(ATTR_SUPPORTED_COLOR_MODES) or ())
    features = int(attrs.get(ATTR_SUPPORTED_FEATURES) or 0)
    return Caps(
        color=bool(modes & COLOR_MODES),
        temp=ColorMode.COLOR_TEMP in modes,
        dim=bool(modes - {ColorMode.ONOFF, ColorMode.UNKNOWN}),
        transition=bool(features & LightEntityFeature.TRANSITION),
        min_k=int(attrs.get(ATTR_MIN_COLOR_TEMP_KELVIN) or 2000),
        max_k=int(attrs.get(ATTR_MAX_COLOR_TEMP_KELVIN) or 6500),
        effects=tuple(attrs.get(ATTR_EFFECT_LIST) or ()),
    )


def running_effect(state: State) -> str | None:
    """Return the effect a lamp shows, None for a plain light."""
    effect = state.attributes.get(ATTR_EFFECT)
    if effect is None or str(effect).lower() in NO_EFFECT:
        return None
    return str(effect)


def capture(state: State | None) -> Light | None:
    """Read the current light of a lamp, None if it cannot be reached."""
    if not available(state):
        return None
    assert state is not None
    caps = caps_of(state)
    light: Light = {"on": state.state == STATE_ON}
    if not caps.dim:
        return light | {"m": "s"}
    if not light["on"]:
        return light | {"m": "c" if caps.color else "w"}
    attrs = state.attributes
    if (brightness := attrs.get(ATTR_BRIGHTNESS)) is not None:
        light["b"] = max(1.0, round(brightness / 2.55, 1))
    mode = attrs.get(ATTR_COLOR_MODE)
    hs_color = attrs.get(ATTR_HS_COLOR)
    if mode in COLOR_MODES and hs_color:
        light |= {"m": "c", "h": round(hs_color[0], 2), "s": round(hs_color[1], 2)}
        if mode == ColorMode.XY and (xy_color := attrs.get(ATTR_XY_COLOR)):
            light["xy"] = [round(xy_color[0], 4), round(xy_color[1], 4)]
    else:
        light["m"] = "w"
        if kelvin := attrs.get(ATTR_COLOR_TEMP_KELVIN):
            light["k"] = int(kelvin)
    if effect := running_effect(state):
        light["fx"] = effect
    return light


def point(light: Mapping[str, Any]) -> Light:
    """Return only the color of a light, the way segments store it."""
    return {key: light[key] for key in ("h", "s", "xy") if key in light}


def capture_segments(states: Iterable[State]) -> list[Light] | None:
    """Read the colors along a strip, None if it shows a single color."""
    colors = []
    for state in states:
        light = capture(state)
        if light is None or "h" not in light:
            return None
        colors.append(point(light))
    if len({(color["h"], color["s"]) for color in colors}) < 2:
        return None
    return colors


def spread(colors: list[Light], count: int) -> list[Light]:
    """Fit the colors along a strip to a strip with another number of segments."""
    if len(colors) == count or not colors:
        return colors
    return [colors[index * len(colors) // count] for index in range(count)]


def kelvin_for(light: Mapping[str, Any]) -> int:
    """Return the white that comes closest to a color."""
    if (kelvin := light.get("k")) is not None:
        return int(kelvin)
    if light.get("s", 0) < 15:
        return 4000
    return 2300 if light.get("h", 0) < 70 or light.get("h", 0) > 330 else 5000


def color_data(light: Mapping[str, Any], caps: Caps) -> dict[str, Any]:
    """Return the color part of a light.turn_on call that this lamp understands."""
    if light.get("m") == "c" and "h" in light:
        if caps.color:
            if xy_color := light.get("xy"):
                return {"xy_color": list(xy_color)}
            return {"hs_color": [light["h"], light["s"]]}
        if caps.temp:
            return {"color_temp_kelvin": _clamp_k(kelvin_for(light), caps)}
        return {}
    if light.get("m") == "w" and light.get("k"):
        if caps.temp:
            return {"color_temp_kelvin": _clamp_k(light["k"], caps)}
        if caps.color:
            hs_color = color_util.color_temperature_to_hs(light["k"])
            return {"hs_color": [round(v, 2) for v in hs_color]}
    return {}


def service_data(light: Mapping[str, Any], state: State) -> dict[str, Any]:
    """Translate a stored light into the data of light.turn_on."""
    caps = caps_of(state)
    data = color_data(light, caps)
    if caps.dim and light.get("b"):
        data["brightness"] = max(1, min(255, round(light["b"] * 2.55)))
    effect = light.get("fx")
    if effect and effect in caps.effects:
        data["effect"] = effect
    elif running_effect(state):
        for name in caps.effects:
            if name.lower() in NO_EFFECT:
                data["effect"] = name
                break
    return data


def mix(start: Mapping[str, Any], end: Mapping[str, Any], share: float) -> Light:
    """Return the light between two lights, share 0 is the start and 1 the end.

    Colors are mixed across the color wheel, the way lamps fade on their own.
    """
    if share >= 1:
        return dict(end)
    light = dict(end)
    if "b" in start and "b" in end:
        light["b"] = max(1.0, start["b"] + (end["b"] - start["b"]) * share)
    if ("seg" in start or "seg" in end) and "h" in start and "h" in end:
        count = len(end.get("seg") or start["seg"])
        pairs = zip(
            spread(start.get("seg") or [point(start)], count),
            end.get("seg") or [point(end)] * count,
            strict=True,
        )
        light["seg"] = [
            point(mix({"m": "c", **a}, {"m": "c", **b}, share)) for a, b in pairs
        ]
    if start.get("m") == end.get("m") == "w" and start.get("k") and end.get("k"):
        # In mired, there equal steps look equal.
        mired = 1 / start["k"] + (1 / end["k"] - 1 / start["k"]) * share
        light["k"] = round(1 / mired)
    first, last = _wheel(start), _wheel(end)
    if first and last:
        x, y = (a + (b - a) * share for a, b in zip(first, last, strict=True))
        light |= {
            "m": "c",
            "h": round(math.degrees(math.atan2(y, x)) % 360, 2),
            "s": round(min(100.0, math.hypot(x, y)), 2),
        }
        light.pop("xy", None)
    return light


def _wheel(light: Mapping[str, Any]) -> tuple[float, float] | None:
    if light.get("m") != "c" or "h" not in light:
        return None
    angle = math.radians(light["h"])
    return light["s"] * math.cos(angle), light["s"] * math.sin(angle)


def _clamp_k(kelvin: float, caps: Caps) -> int:
    return int(max(caps.min_k, min(caps.max_k, kelvin)))
