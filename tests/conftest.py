"""Test set-up: lamps of different kinds in two rooms."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ColorMode, LightEntity, LightEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar, entity_registry as er
from homeassistant.helpers.entity_component import DATA_INSTANCES
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.lichtstudio.const import DOMAIN


class FakeLight(LightEntity):
    """A lamp that keeps a list of its commands."""

    _attr_should_poll = False
    _attr_min_color_temp_kelvin = 2200
    _attr_max_color_temp_kelvin = 6500

    def __init__(
        self,
        name: str,
        modes: set[ColorMode],
        transition: bool = True,
        effects: list[str] | None = None,
    ) -> None:
        self._attr_name = name
        self._attr_unique_id = name
        self._attr_supported_color_modes = modes
        self._attr_color_mode = next(iter(modes))
        self._attr_supported_features = LightEntityFeature(0)
        if transition:
            self._attr_supported_features |= LightEntityFeature.TRANSITION
        if effects:
            self._attr_supported_features |= LightEntityFeature.EFFECT
            self._attr_effect_list = effects
            self._attr_effect = "Solid"
        self._attr_is_on = False
        self._attr_brightness = 128
        self.calls: list[dict[str, Any]] = []

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.calls.append(kwargs)
        self._attr_is_on = True
        for key in ("brightness", "effect"):
            if key in kwargs:
                setattr(self, f"_attr_{key}", kwargs[key])
        for key, mode in (
            ("hs_color", ColorMode.HS),
            ("xy_color", ColorMode.XY),
            ("color_temp_kelvin", ColorMode.COLOR_TEMP),
        ):
            if key in kwargs:
                setattr(self, f"_attr_{key}", kwargs[key])
                self._attr_color_mode = mode
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.calls.append({"off": True, **kwargs})
        self._attr_is_on = False
        self.async_write_ha_state()


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations: None) -> None:
    """Allow custom integrations."""


@pytest.fixture
async def lamps(hass: HomeAssistant) -> dict[str, FakeLight]:
    """Three color lamps, a white one and a cheap one without fades."""
    assert await async_setup_component(hass, "light", {})
    fakes = {
        "light.hue_1": FakeLight("hue 1", {ColorMode.XY, ColorMode.COLOR_TEMP}),
        "light.hue_2": FakeLight("hue 2", {ColorMode.XY, ColorMode.COLOR_TEMP}),
        "light.wled": FakeLight("wled", {ColorMode.HS}, effects=["Solid", "Rainbow"]),
        "light.white": FakeLight("white", {ColorMode.COLOR_TEMP}),
        "light.cheap": FakeLight("cheap", {ColorMode.HS}, transition=False),
    }
    await hass.data[DATA_INSTANCES]["light"].async_add_entities(fakes.values())
    await hass.async_block_till_done()
    areas, registry = ar.async_get(hass), er.async_get(hass)
    living, office = areas.async_create("Living"), areas.async_create("Office")
    for lamp in fakes:
        area = office if lamp == "light.cheap" else living
        registry.async_update_entity(lamp, area_id=area.id)
    return fakes


@pytest.fixture
async def entry(hass: HomeAssistant, lamps: dict[str, FakeLight]) -> MockConfigEntry:
    """A running Lichtstudio with all lamps."""
    assert await async_setup_component(hass, "homeassistant", {})
    config = MockConfigEntry(domain=DOMAIN, data={"lamps": list(lamps)})
    config.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config.entry_id)
    await hass.async_block_till_done()
    return config
