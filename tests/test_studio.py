"""Scenes, wandering colors and lamps."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from typing import Any

from homeassistant.core import CoreState, HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.light_studio.const import DOMAIN
from custom_components.light_studio.lamp import mix

LIVING = ["light.hue_1", "light.hue_2", "light.wled", "light.white"]


async def tick(hass: HomeAssistant, seconds: float) -> None:
    """Let time pass."""
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done(wait_background_tasks=True)


async def act(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def light(hass: HomeAssistant, service: str, lamp: str, **data: Any) -> None:
    await hass.services.async_call(
        "light", service, {"entity_id": lamp, **data}, blocking=True
    )
    await hass.async_block_till_done()


async def test_gallery_scene(hass: HomeAssistant, entry, lamps) -> None:
    await act(hass, "activate", scene="Savanna sunset", area_id="living")
    calls = [lamps[lamp].calls[-1] for lamp in LIVING]
    assert "xy_color" in calls[0]
    assert calls[0]["xy_color"] != calls[1]["xy_color"]
    assert "hs_color" in calls[2]
    assert calls[3]["color_temp_kelvin"] == 2700
    assert not lamps["light.cheap"].calls
    assert entry.runtime_data.view()["active"]["living"]["key"] == "p:savanna_sunset"


async def test_gallery_needs_room(hass: HomeAssistant, entry) -> None:
    with pytest.raises(ServiceValidationError):
        await act(hass, "activate", scene="Savanna sunset")
    with pytest.raises(ServiceValidationError):
        await act(hass, "activate", scene="No such scene", area_id="living")


async def test_save_and_recall(hass: HomeAssistant, entry, lamps) -> None:
    await light(hass, "turn_on", "light.hue_1", hs_color=[10, 90], brightness=200)
    await light(hass, "turn_on", "light.hue_2", color_temp_kelvin=3000)
    await light(hass, "turn_on", "light.wled", effect="Rainbow")
    await act(hass, "save_scene", name="Movie", area_id="living")
    assert hass.states.get("scene.light_studio_living_movie")

    await light(hass, "turn_on", "light.wled", effect="Solid")
    await light(hass, "turn_on", "light.white")
    await light(hass, "turn_on", "light.hue_2", hs_color=[200, 50])
    await hass.services.async_call(
        "scene",
        "turn_on",
        {"entity_id": "scene.light_studio_living_movie"},
        blocking=True,
    )
    assert lamps["light.hue_1"].calls[-1]["brightness"] in (199, 200, 201)
    assert lamps["light.hue_2"].calls[-1]["color_temp_kelvin"] == 3000
    assert lamps["light.wled"].calls[-1]["effect"] == "Rainbow"
    assert lamps["light.white"].calls[-1]["off"]

    # A gallery scene ends the effect again.
    await act(hass, "activate", scene="tokio", area_id="living")
    assert lamps["light.wled"].calls[-1]["effect"] == "Solid"


async def test_wander_pace_and_fade(hass: HomeAssistant, entry, lamps) -> None:
    await act(
        hass,
        "activate",
        scene="Tokyo",
        area_id="living",
        dynamic=True,
        interval=20,
        fade=6,
    )
    lamp = lamps["light.hue_1"]
    first, count = lamp.calls[-1]["xy_color"], len(lamp.calls)
    await tick(hass, 15)
    assert len(lamp.calls) == count
    await tick(hass, 21)
    assert len(lamp.calls) == count + 1
    assert lamp.calls[-1]["xy_color"] != first
    assert lamp.calls[-1]["transition"] == 6
    assert "brightness" not in lamp.calls[-1]

    # A fade is never longer than the time until the next change.
    await act(hass, "wander", area_id="living", interval=5, fade=60)
    assert entry.runtime_data.view()["active"]["living"]["fade"] == 5
    await tick(hass, 6)
    assert lamp.calls[-1]["transition"] == 5

    await act(hass, "stop", area_id="living")
    count = len(lamp.calls)
    await tick(hass, 60)
    assert len(lamp.calls) == count


async def test_stop_in_the_middle_of_a_fade(hass: HomeAssistant, entry, lamps) -> None:
    await act(
        hass,
        "activate",
        scene="Tokyo",
        area_id="living",
        dynamic=True,
        interval=60,
        fade=60,
    )
    await tick(hass, 61)
    lamp = lamps["light.hue_1"]
    target = lamp.calls[-1]["xy_color"]
    await act(hass, "stop")
    assert "hs_color" in lamp.calls[-1] or lamp.calls[-1]["xy_color"] != target
    assert lamp.calls[-1]["transition"] < 1


async def test_switched_off_lamps_stay_off(hass: HomeAssistant, entry, lamps) -> None:
    await act(
        hass, "activate", scene="Tokyo", area_id="living", dynamic=True, interval=5
    )
    await light(hass, "turn_off", "light.hue_1")
    count = len(lamps["light.hue_1"].calls)
    others = len(lamps["light.hue_2"].calls)
    await tick(hass, 6)
    assert len(lamps["light.hue_1"].calls) == count
    assert len(lamps["light.hue_2"].calls) > others
    for lamp in LIVING:
        await light(hass, "turn_off", lamp)
    assert not entry.runtime_data.sessions
    assert "living" not in entry.runtime_data.active
    counts = [len(lamps[lamp].calls) for lamp in LIVING]
    await tick(hass, 60)
    assert counts == [len(lamps[lamp].calls) for lamp in LIVING]


async def test_color_by_hand_wins(hass: HomeAssistant, entry, lamps) -> None:
    await act(
        hass, "activate", scene="Tokyo", area_id="living", dynamic=True, interval=5
    )
    await light(hass, "turn_on", "light.hue_1", rgb_color=[0, 255, 0])
    await light(hass, "turn_on", "light.hue_2", brightness=10)
    count = len(lamps["light.hue_1"].calls)
    await tick(hass, 6)
    assert len(lamps["light.hue_1"].calls) == count
    assert "brightness" not in lamps["light.hue_2"].calls[-1]
    assert entry.runtime_data.active["living"]["dirty"]


async def test_own_scene_wanders(hass: HomeAssistant, entry, lamps) -> None:
    await light(hass, "turn_on", "light.hue_1", hs_color=[0, 100])
    await light(hass, "turn_on", "light.hue_2", hs_color=[120, 100])
    await light(hass, "turn_on", "light.wled", hs_color=[240, 100])
    await act(hass, "save_scene", name="Three", area_id="living")
    await act(hass, "activate", scene="three", dynamic=True, interval=5)
    await tick(hass, 6)
    assert lamps["light.wled"].calls[-1]["hs_color"][0] == pytest.approx(0, abs=2)
    x, y = lamps["light.hue_1"].calls[-1]["xy_color"]
    assert y > 0.5 > x


async def test_soft_fade_in_steps(hass: HomeAssistant, entry, lamps) -> None:
    lamp = lamps["light.cheap"]
    await act(
        hass,
        "activate",
        scene="Tokyo",
        area_id="office",
        dynamic=True,
        interval=4,
        fade=2,
    )
    count = len(lamp.calls)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=4.5))
    await asyncio.sleep(2.4)
    steps = lamp.calls[count:]
    assert len(steps) >= 4
    assert len({tuple(step["hs_color"]) for step in steps}) == len(steps)
    assert all("transition" not in step for step in steps)


async def test_large_rooms_change_less_often(hass: HomeAssistant, entry) -> None:
    studio = entry.runtime_data
    await studio.async_set("living", interval=2, fade=2)
    assert studio.pace("living", 8) == (2, 2)
    assert studio.pace("living", 40) == (5, 2)


async def test_scene_of_the_day(hass: HomeAssistant, entry, lamps, freezer) -> None:
    start = dt_util.now().replace(hour=8, minute=59, second=30, microsecond=0)
    freezer.move_to(start)
    await act(hass, "activate", scene="Natural light", area_id="living")
    lamp = lamps["light.hue_1"]
    assert lamp.calls[-1]["color_temp_kelvin"] == 2700
    freezer.move_to(start + timedelta(seconds=35))
    await tick(hass, 0)
    assert lamp.calls[-1]["color_temp_kelvin"] == 4300
    assert lamp.calls[-1]["transition"] == 60


async def test_rename_entity(hass: HomeAssistant, entry, lamps) -> None:
    await light(hass, "turn_on", "light.hue_1", hs_color=[0, 100])
    await act(hass, "save_scene", name="One", area_id="living")
    er.async_get(hass).async_update_entity("light.hue_1", new_entity_id="light.sofa")
    await hass.async_block_till_done()
    studio = entry.runtime_data
    assert "light.sofa" in studio.lamps and "light.hue_1" not in studio.lamps
    assert "light.sofa" in studio.scenes[0]["lamps"]


async def test_restart(hass: HomeAssistant, entry, lamps) -> None:
    await act(
        hass, "activate", scene="Tokyo", area_id="living", dynamic=True, interval=5
    )
    await light(hass, "turn_on", "light.hue_1", brightness=10)
    entry.runtime_data.active["living"]["dirty"] = False
    count = len(lamps["light.hue_1"].calls)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.state is CoreState.running
    assert len(lamps["light.hue_1"].calls) == count
    await tick(hass, 6)
    assert len(lamps["light.hue_1"].calls) == count + 1


async def test_lamps_that_come_back_late(hass: HomeAssistant, entry, lamps) -> None:
    await act(
        hass, "activate", scene="Tokyo", area_id="living", dynamic=True, interval=5
    )
    states = {lamp: hass.states.get(lamp) for lamp in LIVING}
    for lamp in LIVING:
        hass.states.async_set(lamp, "unavailable", states[lamp].attributes)
    await hass.config_entries.async_reload(entry.entry_id)
    assert not entry.runtime_data.sessions
    for lamp in LIVING:
        hass.states.async_set(lamp, "on", states[lamp].attributes)
    await hass.async_block_till_done()
    session = entry.runtime_data.sessions["living"]
    assert session.wander
    assert session.lamps == ["light.hue_1", "light.hue_2", "light.wled"]
    await act(hass, "stop")
    assert not entry.runtime_data.sessions


async def test_strip_gets_a_color_for_each_segment(
    hass: HomeAssistant, entry, strip
) -> None:
    studio = entry.runtime_data
    segments = [segment.entity_id for segment in strip.segments]
    assert studio.segments_of(strip.entity_id) == segments
    await act(hass, "activate", scene="Tokyo", area_id="living", dynamic=True)
    colors = [segment.calls[-1]["xy_color"] for segment in strip.segments]
    assert len(set(colors)) == 3
    assert all("brightness" in segment.calls[-1] for segment in strip.segments)

    # Colors flow along the strip.
    await tick(hass, 16)
    moved = [segment.calls[-1]["xy_color"] for segment in strip.segments]
    assert moved[:2] == colors[1:]
    assert all(segment.calls[-1]["transition"] == 4 for segment in strip.segments)
    assert strip.entity_id in studio.sessions["living"].lamps

    # A segment changed by hand stays as it is.
    await light(hass, "turn_on", segments[1], hs_color=[120, 100])
    assert strip.entity_id not in studio.sessions["living"].lamps
    assert studio.active["living"]["dirty"]


async def test_strip_in_own_scene(hass: HomeAssistant, entry, strip) -> None:
    hues = (0, 120, 240)
    for segment, hue in zip(strip.segments, hues, strict=True):
        await light(hass, "turn_on", segment.entity_id, hs_color=[hue, 100])
    await act(hass, "save_scene", name="Flag", area_id="living")
    stored = entry.runtime_data.scenes[0]["lamps"][strip.entity_id]
    assert [part["h"] % 360 for part in stored["seg"]] == pytest.approx(hues, abs=5)
    saved = [segment.xy_color for segment in strip.segments]

    # One color for the whole strip ends the gradient.
    await light(hass, "turn_on", strip.entity_id, hs_color=[60, 100])
    await act(hass, "save_scene", name="Plain", area_id="living")
    assert "seg" not in entry.runtime_data.scenes[1]["lamps"][strip.entity_id]

    # From the scene it goes to the segments, because a change of mode flashes.
    strip.calls.clear()
    await act(hass, "activate", scene="Plain")
    assert not strip.calls
    assert len({segment.calls[-1]["xy_color"] for segment in strip.segments}) == 1

    await act(hass, "activate", scene="Flag")
    for segment, xy in zip(strip.segments, saved, strict=True):
        assert segment.calls[-1]["xy_color"] == pytest.approx(xy, abs=0.001)
    await act(hass, "wander", area_id="living", interval=5, fade=1)
    await tick(hass, 1)
    assert strip.segments[0].calls[-1]["xy_color"] == pytest.approx(saved[1], abs=0.001)


async def test_favorite(hass: HomeAssistant, entry, lamps) -> None:
    studio = entry.runtime_data
    favorite = studio.add_favorite("living", "tokyo")
    assert studio.add_favorite("living", "tokyo") is favorite
    await hass.async_block_till_done()
    await hass.services.async_call(
        "scene", "turn_on", {"entity_id": "scene.light_studio_living_tokyo"}
    )
    await hass.async_block_till_done()
    assert "xy_color" in lamps["light.hue_1"].calls[-1]
    assert studio.active["living"]["key"] == f"o:{favorite['id']}"

    # The gallery scene of that name still works in other rooms.
    assert not lamps["light.cheap"].calls
    await act(hass, "activate", scene="Tokyo", area_id="office")
    assert studio.active["office"]["key"] == "p:tokyo"

    # Without the star the light goes on as a gallery scene.
    await act(hass, "wander", area_id="living")
    token = studio.delete_scene(favorite["id"])
    assert studio.active["living"]["key"] == studio.sessions["living"].key == "p:tokyo"
    assert studio.undo(token)

    # Changed and kept, it becomes a scene of its own.
    favorite = studio.scenes[0]
    await act(hass, "activate", scene="Tokyo", area_id="living")
    await light(hass, "turn_on", "light.hue_1", hs_color=[120, 100])
    studio.overwrite_scene(favorite["id"])
    assert "preset" not in favorite
    assert set(favorite["lamps"]) == set(LIVING)


async def test_scenes_are_grouped_by_room(hass: HomeAssistant, entry) -> None:
    devices, registry = dr.async_get(hass), er.async_get(hass)
    await act(hass, "save_scene", name="One", area_id="living")
    await act(hass, "save_scene", name="Two", area_id="office")
    await act(hass, "save_scene", name="Three", whole_home=True)

    def names() -> set[str | None]:
        found = dr.async_entries_for_config_entry(devices, entry.entry_id)
        return {device.name for device in found}

    assert names() == {
        "Light Studio – Living",
        "Light Studio – Office",
        "Light Studio – Whole home",
    }
    device = devices.async_get(
        registry.async_get("scene.light_studio_living_one").device_id
    )
    assert device.area_id == "living"

    ar.async_get(hass).async_update("living", name="Lounge")
    await hass.async_block_till_done()
    assert "Light Studio – Lounge" in names()
    entry.runtime_data.delete_scene(entry.runtime_data.find_scene("Two")["id"])
    await hass.async_block_till_done()
    assert "Light Studio – Office" not in names()

    # An entity of version 0.1 moves to the new device and keeps its id.
    assert await hass.config_entries.async_unload(entry.entry_id)
    old = devices.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, entry.entry_id)}
    )
    registry.async_update_entity("scene.light_studio_living_one", device_id=old.id)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    moved = registry.async_get("scene.light_studio_living_one")
    assert moved.device_id == device.id
    assert devices.async_get(old.id) is None


def test_mix_goes_across_the_wheel() -> None:
    red, yellow = {"m": "c", "h": 0, "s": 100}, {"m": "c", "h": 60, "s": 100}
    assert mix(red, yellow, 0.5)["h"] == pytest.approx(30)
    assert mix(red, yellow, 1) == yellow


def test_mix_of_whites() -> None:
    warm, cold = ({"on": True, "m": "w", "k": k, "b": 50} for k in (2000, 6000))
    assert mix(warm, cold, 0.5)["k"] == 3000
    assert mix(warm, cold, 1)["k"] == 6000


def test_mix_of_a_strip() -> None:
    red = {"m": "c", "h": 0, "s": 100}
    end = {**red, "seg": [{"h": 0, "s": 100}, {"h": 60, "s": 100}]}
    half = mix(red, end, 0.5)["seg"]
    assert [part["h"] for part in half] == pytest.approx([0, 30])


async def test_library_of_the_old_name_moves_along(
    hass: HomeAssistant, lamps, hass_storage
) -> None:
    """Lamps and scenes saved as Lichtstudio are still there as Light Studio."""
    scene = {
        "id": "abc",
        "name": "Film",
        "room": "living",
        "lamps": {},
        "preset": "tokyo",
    }
    hass_storage["lichtstudio"] = {
        "version": 1,
        "key": "lichtstudio",
        "data": {"lamps": {"light.hue_1": {}}, "scenes": [scene]},
    }
    entry = MockConfigEntry(domain=DOMAIN, data={"lamps": ["light.hue_2"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert list(entry.runtime_data.lamps) == ["light.hue_1"]
    assert hass.states.get("scene.light_studio_living_film")
    assert hass_storage[DOMAIN]["data"]["scenes"] == [scene]
