"""Test set-up: lamps of different kinds in two rooms."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ColorMode, LightEntity, LightEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_component import DATA_INSTANCES
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    MockEntityPlatform,
)

from custom_components.light_studio.const import DOMAIN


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


class FakeStrip(FakeLight):
    """A gradient strip the way the Hue integration shows it."""

    _attr_has_entity_name = True

    def __init__(self) -> None:
        super().__init__("strip", {ColorMode.XY, ColorMode.COLOR_TEMP})
        self._attr_name = None
        self._attr_device_info = STRIP
        self.segments = [FakeSegment(self, number) for number in range(1, 4)]

    async def async_turn_on(self, **kwargs: Any) -> None:
        await super().async_turn_on(**kwargs)
        if "xy_color" in kwargs:
            for segment in self.segments:
                segment._attr_xy_color = kwargs["xy_color"]
        self.sync()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await super().async_turn_off(**kwargs)
        self.sync()

    def sync(self) -> None:
        """On, off and brightness always count for the whole strip."""
        for item in self.segments:
            item._attr_is_on = self._attr_is_on
            item._attr_brightness = self._attr_brightness
            item.async_write_ha_state()
        self.async_write_ha_state()


class FakeSegment(FakeLight):
    """One part of the strip."""

    _attr_has_entity_name = True
    _attr_translation_key = "gradient_segment"
    _attr_entity_registry_visible_default = False

    def __init__(self, strip: FakeStrip, number: int) -> None:
        super().__init__(f"segment {number}", {ColorMode.XY})
        self._attr_unique_id = f"strip_segment_{number}"
        self._attr_device_info = STRIP
        self.strip = strip

    async def async_turn_on(self, **kwargs: Any) -> None:
        await super().async_turn_on(**kwargs)
        self.strip._attr_is_on = True
        self.strip._attr_color_mode = ColorMode.XY
        self.strip._attr_xy_color = self.strip.segments[0]._attr_xy_color
        if "brightness" in kwargs:
            self.strip._attr_brightness = kwargs["brightness"]
        self.strip.sync()


STRIP = DeviceInfo(identifiers={("test", "strip")}, name="strip")


@pytest.fixture
async def strip(hass: HomeAssistant, entry: MockConfigEntry) -> FakeStrip:
    """A strip with three segments in the living room."""
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    fake = FakeStrip()
    platform = MockEntityPlatform(hass, domain="light", platform_name="test")
    platform.config_entry = source
    await platform.async_add_entities([fake, *fake.segments])
    device = er.async_get(hass).async_get(fake.entity_id).device_id
    dr.async_get(hass).async_update_device(device, area_id="living")
    entry.runtime_data.add_lamp(fake.entity_id, None, None, {})
    await hass.async_block_till_done()
    return fake


@pytest.fixture
async def entry(hass: HomeAssistant, lamps: dict[str, FakeLight]) -> MockConfigEntry:
    """A running Light Studio with all lamps."""
    assert await async_setup_component(hass, "homeassistant", {})
    config = MockConfigEntry(domain=DOMAIN, data={"lamps": list(lamps)})
    config.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config.entry_id)
    await hass.async_block_till_done()
    return config
