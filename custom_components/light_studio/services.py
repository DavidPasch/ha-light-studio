"""Actions of Light Studio for automations and scripts."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
import voluptuous as vol

from .const import DOMAIN, MAX_INTERVAL, MIN_INTERVAL, ROOM_HOME
from .studio import Studio

SECONDS = vol.All(vol.Coerce(float), vol.Range(min=0, max=MAX_INTERVAL))
INTERVAL = vol.All(vol.Coerce(float), vol.Range(min=MIN_INTERVAL, max=MAX_INTERVAL))
PACE = {
    vol.Optional("interval"): INTERVAL,
    vol.Optional("fade"): SECONDS,
}
ROOM = {
    vol.Exclusive("area_id", "room"): cv.string,
    vol.Exclusive("whole_home", "room"): cv.boolean,
}


@callback
def get_studio(hass: HomeAssistant) -> Studio:
    """Return the running Light Studio."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            studio: Studio = entry.runtime_data
            return studio
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="not_loaded"
    )


def _room(call: ServiceCall) -> str | None:
    if call.data.get("whole_home"):
        return ROOM_HOME
    return call.data.get("area_id")


def _need_room(call: ServiceCall) -> str:
    if (room := _room(call)) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="room_needed"
        )
    return room


async def _activate(call: ServiceCall) -> None:
    studio = get_studio(call.hass)
    name, room = call.data["scene"], _room(call)
    preset = studio.gallery.find(name)
    own = studio.find_scene(name, room)
    if own is None and (room is None or preset is None):
        own = studio.find_scene(name)
    if own:
        # An own scene knows its room.
        room, key = own["room"], f"o:{own['id']}"
    elif preset:
        room, key = _need_room(call), f"p:{preset.id}"
    else:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="unknown_scene",
            translation_placeholders={"scene": name},
        )
    await studio.check_control(call.context.user_id, studio.lamps_in(room))
    pace = {k: call.data[k] for k in ("interval", "fade") if k in call.data}
    if pace:
        await studio.async_set(room, **pace)
    await studio.activate(
        room,
        key,
        dynamic=call.data.get("dynamic"),
        transition=call.data.get("transition"),
        brightness=call.data["brightness"],
        context=call.context,
    )


async def _save(call: ServiceCall) -> None:
    studio, room = get_studio(call.hass), _need_room(call)
    await studio.check_control(call.context.user_id, studio.lamps_in(room))
    studio.save_scene(call.data["name"], room)


async def _wander(call: ServiceCall) -> None:
    studio, room = get_studio(call.hass), _need_room(call)
    studio.check_room(room)
    await studio.check_control(call.context.user_id, studio.lamps_in(room))
    pace = {k: call.data[k] for k in ("interval", "fade") if k in call.data}
    await studio.async_set(room, dynamic=call.data["dynamic"], **pace)


async def _stop(call: ServiceCall) -> None:
    studio, room = get_studio(call.hass), _room(call)
    lamps = studio.lamps_in(room or ROOM_HOME)
    await studio.check_control(call.context.user_id, lamps)
    await studio.stop(room)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions."""
    hass.services.async_register(
        DOMAIN,
        "activate",
        _activate,
        vol.Schema(
            {
                vol.Required("scene"): cv.string,
                **ROOM,
                **PACE,
                vol.Optional("dynamic"): cv.boolean,
                vol.Optional("transition"): SECONDS,
                vol.Optional("brightness", default=100): vol.All(
                    vol.Coerce(float), vol.Range(min=1, max=200)
                ),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "save_scene",
        _save,
        vol.Schema(
            {vol.Required("name"): vol.All(cv.string, vol.Length(min=1)), **ROOM}
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "wander",
        _wander,
        vol.Schema({**ROOM, **PACE, vol.Optional("dynamic", default=True): cv.boolean}),
    )
    hass.services.async_register(DOMAIN, "stop", _stop, vol.Schema(ROOM))
