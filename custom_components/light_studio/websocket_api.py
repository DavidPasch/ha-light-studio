"""WebSocket commands of the Light Studio panel and card."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.components.websocket_api import ActiveConnection
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
import voluptuous as vol

from .const import DOMAIN
from .services import get_studio
from .studio import Studio

PERCENT = vol.All(vol.Coerce(float), vol.Range(min=1, max=100))
NAME = vol.All(cv.string, vol.Length(min=1, max=80))
LAMP = cv.entity_domain(["light", "switch"])
HUE = vol.All(vol.Coerce(float), vol.Range(min=0, max=360))
SATURATION = vol.All(vol.Coerce(float), vol.Range(min=0, max=100))
POINT = {vol.Required("h"): HUE, vol.Required("s"): SATURATION}
LIGHT = vol.Schema(
    {
        vol.Required("on"): bool,
        vol.Optional("m", default="s"): vol.In(["c", "w", "s"]),
        vol.Optional("b"): PERCENT,
        vol.Optional("h"): HUE,
        vol.Optional("s"): SATURATION,
        vol.Optional("k"): vol.All(vol.Coerce(int), vol.Range(min=1000, max=12000)),
        vol.Optional("fx"): cv.string,
        vol.Optional("seg"): vol.All([POINT], vol.Length(min=2, max=50)),
    }
)

type Handler = Callable[
    [HomeAssistant, Studio, ActiveConnection, dict[str, Any]], Awaitable[Any]
]


def _refuse(key: str, lamp: str) -> HomeAssistantError:
    return HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders={"lamp": lamp},
    )


def _known(studio: Studio, lamp: str) -> None:
    if lamp not in studio.lamps:
        raise _refuse("lamp_unknown", lamp)


async def _allow(studio: Studio, conn: ActiveConnection, room: str) -> None:
    await studio.check_control(conn.user.id, studio.lamps_in(room))


async def _allow_scene(studio: Studio, conn: ActiveConnection, scene_id: str) -> None:
    if scene := studio.scene_by_id(scene_id):
        await _allow(studio, conn, scene["room"])


async def _activate(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    await studio.activate(msg["room"], msg["key"], context=conn.context(msg))


async def _settings(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    await _allow(studio, conn, msg["room"])
    await studio.async_set(
        msg["room"],
        interval=msg.get("interval"),
        fade=msg.get("fade"),
        dynamic=msg.get("dynamic"),
    )


async def _shuffle(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    await _allow(studio, conn, msg["room"])
    await studio.shuffle(msg["room"])


async def _scene_save(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    await _allow(studio, conn, msg["room"])
    return {"id": studio.save_scene(msg["name"], msg["room"], msg.get("lamps"))["id"]}


async def _scene_favorite(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    await _allow(studio, conn, msg["room"])
    return {"id": studio.add_favorite(msg["room"], msg["preset"])["id"]}


async def _scene_overwrite(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    await _allow_scene(studio, conn, msg["scene"])
    studio.overwrite_scene(msg["scene"])


async def _scene_rename(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    await _allow_scene(studio, conn, msg["scene"])
    studio.rename_scene(msg["scene"], msg["name"])


async def _scene_delete(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    await _allow_scene(studio, conn, msg["scene"])
    return {"undo": studio.delete_scene(msg["scene"])}


async def _lamp_add(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    if hass.states.get(msg["lamp"]) is None:
        raise _refuse("lamp_missing", msg["lamp"])
    if msg["lamp"] in studio.lamps:
        raise _refuse("lamp_known", msg["lamp"])
    token = studio.add_lamp(
        msg["lamp"], msg.get("name"), msg.get("room"), msg["lights"]
    )
    return {"undo": token}


async def _lamp_update(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    _known(studio, msg["lamp"])
    studio.update_lamp(
        msg["lamp"], {k: msg[k] for k in ("name", "room", "soft") if k in msg}
    )


async def _lamp_replace(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    _known(studio, msg["lamp"])
    if hass.states.get(msg["new"]) is None or msg["new"] in studio.lamps:
        raise _refuse("lamp_unsuitable", msg["new"])
    return {"undo": studio.replace_lamp(msg["lamp"], msg["new"])}


async def _lamp_remove(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    _known(studio, msg["lamp"])
    return {"undo": studio.remove_lamp(msg["lamp"], msg["wipe"])}


async def _undo(hass, studio, conn, msg):  # type: ignore[no-untyped-def]
    await _allow(studio, conn, "home")
    return {"done": studio.undo(msg["undo"])}


ROOM = {vol.Required("room"): cv.string}
SCENE = {vol.Required("scene"): cv.string}
# Command, handler, fields, only for administrators
COMMANDS: list[tuple[str, Handler, dict[Any, Any], bool]] = [
    ("activate", _activate, {**ROOM, vol.Required("key"): cv.string}, False),
    (
        "settings",
        _settings,
        {
            **ROOM,
            vol.Optional("interval"): vol.Coerce(float),
            vol.Optional("fade"): vol.Coerce(float),
            vol.Optional("dynamic"): bool,
        },
        False,
    ),
    ("shuffle", _shuffle, ROOM, False),
    (
        "scene/save",
        _scene_save,
        {**ROOM, vol.Required("name"): NAME, vol.Optional("lamps"): [LAMP]},
        False,
    ),
    (
        "scene/favorite",
        _scene_favorite,
        {**ROOM, vol.Required("preset"): cv.string},
        False,
    ),
    ("scene/overwrite", _scene_overwrite, SCENE, False),
    ("scene/rename", _scene_rename, {**SCENE, vol.Required("name"): NAME}, False),
    ("scene/delete", _scene_delete, SCENE, False),
    (
        "lamp/add",
        _lamp_add,
        {
            vol.Required("lamp"): LAMP,
            vol.Optional("name"): NAME,
            vol.Optional("room"): cv.string,
            vol.Optional("lights", default=dict): {cv.string: vol.Any(None, LIGHT)},
        },
        True,
    ),
    (
        "lamp/update",
        _lamp_update,
        {
            vol.Required("lamp"): LAMP,
            vol.Optional("name"): vol.Any(None, cv.string),
            vol.Optional("room"): vol.Any(None, cv.string),
            vol.Optional("soft"): bool,
        },
        True,
    ),
    (
        "lamp/replace",
        _lamp_replace,
        {vol.Required("lamp"): LAMP, vol.Required("new"): LAMP},
        True,
    ),
    (
        "lamp/remove",
        _lamp_remove,
        {vol.Required("lamp"): LAMP, vol.Optional("wipe", default=False): bool},
        True,
    ),
    ("undo", _undo, {vol.Required("undo"): cv.string}, False),
]


@callback
def async_setup_websocket(hass: HomeAssistant) -> None:
    """Register all commands."""
    websocket_api.async_register_command(hass, _subscribe)
    for name, handler, fields, admin in COMMANDS:
        websocket_api.async_register_command(
            hass, _command(name, handler, fields, admin)
        )


def _command(
    name: str, handler: Handler, fields: dict[Any, Any], admin: bool
) -> websocket_api.const.WebSocketCommandHandler:
    async def run(
        hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
    ) -> None:
        result = await handler(hass, get_studio(hass), connection, msg)
        connection.send_result(msg["id"], result)

    command = websocket_api.async_response(run)
    if admin:
        command = websocket_api.require_admin(command)
    return websocket_api.websocket_command(
        {vol.Required("type"): f"{DOMAIN}/{name}", **fields}
    )(command)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def _subscribe(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send the library now and after each change."""
    studio = get_studio(hass)

    @callback
    def push() -> None:
        connection.send_message(websocket_api.event_message(msg["id"], studio.view()))

    connection.subscriptions[msg["id"]] = studio.listen(push)
    connection.send_result(msg["id"])
    push()
