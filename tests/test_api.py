"""Set-up, WebSocket commands and permissions."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.light_studio.const import DOMAIN
from custom_components.light_studio.presets import load_gallery


async def call(client, kind: str, **data: Any) -> dict[str, Any]:
    await client.send_json_auto_id({"type": f"light_studio/{kind}", **data})
    while (msg := await client.receive_json())["type"] == "event":
        pass
    return msg


async def test_config_flow(hass: HomeAssistant, lamps) -> None:
    hass.states.async_set("light.group", "on", {"entity_id": ["light.hue_1"]})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    proposed = result["data_schema"]({})["lamps"]
    assert proposed == sorted(lamps)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"lamps": proposed}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert "light-studio" in hass.data["frontend_panels"]


async def test_lamp_changes(hass: HomeAssistant, entry, lamps, hass_ws_client) -> None:
    client = await hass_ws_client(hass)
    studio = entry.runtime_data
    msg = await call(client, "scene/save", room="living", name="Evening")
    scene = msg["result"]["id"]

    msg = await call(client, "lamp/remove", lamp="light.wled", wipe=True)
    assert "light.wled" not in studio.lamps
    assert "light.wled" not in studio.scenes[0]["lamps"]
    assert (await call(client, "undo", undo=msg["result"]["undo"]))["result"]["done"]
    assert "light.wled" in studio.lamps
    assert "light.wled" in studio.scenes[0]["lamps"]

    await call(client, "lamp/remove", lamp="light.wled", wipe=True)
    blue = {"on": True, "m": "c", "h": 240, "s": 100, "b": 50}
    msg = await call(
        client,
        "lamp/add",
        lamp="light.wled",
        name="Strip",
        room="office",
        lights={scene: blue},
    )
    assert msg["success"]
    assert studio.room_of("light.wled") == "office"
    assert studio.scenes[0]["lamps"]["light.wled"] == blue

    await call(client, "lamp/remove", lamp="light.cheap", wipe=True)
    before = studio.scenes[0]["lamps"]["light.hue_1"]
    msg = await call(client, "lamp/replace", lamp="light.hue_1", new="light.cheap")
    assert msg["success"]
    assert studio.room_of("light.cheap") == "living"
    assert studio.scenes[0]["lamps"]["light.cheap"] == before
    assert studio.lamps["light.cheap"]["name"] == "hue 1"

    msg = await call(client, "scene/favorite", room="living", preset="tokyo")
    assert (await call(client, "scene/delete", scene=msg["result"]["id"]))["success"]
    msg = await call(client, "scene/favorite", room="living", preset="unknown")
    assert not msg["success"]
    assert (await call(client, "scene/delete", scene=scene))["success"]
    await hass.async_block_till_done()
    assert not hass.states.async_entity_ids("scene")


async def test_subscribe_and_settings(
    hass: HomeAssistant, entry, hass_ws_client
) -> None:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "light_studio/subscribe"})
    assert (await client.receive_json())["success"]
    view = (await client.receive_json())["event"]
    assert {lamp["room"] for lamp in view["lamps"]} == {"living", "office"}
    await client.send_json_auto_id(
        {"type": "light_studio/settings", "room": "living", "interval": 30, "fade": 10}
    )
    view = (await client.receive_json())["event"]
    assert view["settings"]["living"] == {"interval": 30, "fade": 10, "dynamic": False}


async def test_permissions(
    hass: HomeAssistant, entry, lamps, hass_ws_client, hass_read_only_access_token
) -> None:
    client = await hass_ws_client(hass, hass_read_only_access_token)
    for kind, data in (
        ("activate", {"room": "living", "key": "p:tokyo"}),
        ("settings", {"room": "living", "interval": 30}),
        ("scene/save", {"room": "living", "name": "x"}),
        ("lamp/remove", {"lamp": "light.wled"}),
    ):
        msg = await call(client, kind, **data)
        assert msg["error"]["code"] == "unauthorized", kind
    assert not any(lamp.calls for lamp in lamps.values())


async def test_files_are_served(hass: HomeAssistant, entry, hass_client) -> None:
    client = await hass_client()
    for name in ("light-studio.js", "presets.json"):
        assert (await client.get(f"/light_studio_static/{name}")).status == 200


async def test_remove_deletes_the_store(
    hass: HomeAssistant, entry, hass_storage
) -> None:
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert DOMAIN in hass_storage
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert DOMAIN not in hass_storage


def test_gallery_is_complete() -> None:
    gallery = load_gallery()
    assert len(gallery.presets) == 182
    for preset in gallery.presets.values():
        assert preset.looks[0][0] == 0
        for _, look in preset.looks:
            assert look.kelvin or look.colors
            assert 1 <= look.bri <= 100
