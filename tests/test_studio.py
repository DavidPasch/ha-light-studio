"""Scenes, wandering colors and lamps."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from typing import Any

from homeassistant.core import CoreState, HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.lichtstudio.const import DOMAIN
from custom_components.lichtstudio.lamp import mix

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
    assert hass.states.get("scene.lichtstudio_movie")

    await light(hass, "turn_on", "light.wled", effect="Solid")
    await light(hass, "turn_on", "light.white")
    await light(hass, "turn_on", "light.hue_2", hs_color=[200, 50])
    await hass.services.async_call(
        "scene", "turn_on", {"entity_id": "scene.lichtstudio_movie"}, blocking=True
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


def test_mix_goes_across_the_wheel() -> None:
    red, yellow = {"m": "c", "h": 0, "s": 100}, {"m": "c", "h": 60, "s": 100}
    assert mix(red, yellow, 0.5)["h"] == pytest.approx(30)
    assert mix(red, yellow, 1) == yellow
