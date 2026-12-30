"""Own scenes as scene entities, for automations, voice and dashboards."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ATTR_TRANSITION
from homeassistant.components.scene import Scene
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import LichtstudioConfigEntry
from .const import DOMAIN
from .studio import Studio


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LichtstudioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Keep one scene entity for each own scene."""
    studio = entry.runtime_data
    entities: dict[str, OwnScene] = {}

    @callback
    def sync() -> None:
        scenes = {scene["id"]: scene for scene in studio.scenes}
        registry = er.async_get(hass)
        for scene_id in [i for i in entities if i not in scenes]:
            entity = entities.pop(scene_id)
            if registry.async_get(entity.entity_id):
                registry.async_remove(entity.entity_id)
        new = [
            OwnScene(studio, entry.entry_id, scene)
            for scene_id, scene in scenes.items()
            if scene_id not in entities
        ]
        for entity in new:
            entities[entity.scene_id] = entity
        for scene_id, scene in scenes.items():
            entities[scene_id].rename(scene["name"])
        if new:
            async_add_entities(new)

    # Entities of scenes that were deleted while Lichtstudio was not loaded.
    known = {scene["id"] for scene in studio.scenes}
    registry = er.async_get(hass)
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if item.unique_id not in known:
            registry.async_remove(item.entity_id)

    sync()
    entry.async_on_unload(studio.listen(sync))


class OwnScene(Scene):
    """A scene saved in Lichtstudio."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:palette"

    def __init__(self, studio: Studio, entry_id: str, scene: dict[str, Any]) -> None:
        """Initialize."""
        self.studio = studio
        self.scene_id: str = scene["id"]
        self._attr_unique_id = scene["id"]
        self._attr_name = scene["name"]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Lichtstudio",
            entry_type=DeviceEntryType.SERVICE,
        )

    @callback
    def rename(self, name: str) -> None:
        """Take over a new name."""
        if name != self._attr_name:
            self._attr_name = name
            if self.hass:
                self.async_write_ha_state()

    async def async_activate(self, **kwargs: Any) -> None:
        """Switch the scene on in its room."""
        if scene := self.studio.scene_by_id(self.scene_id):
            await self.studio.activate(
                scene["room"],
                f"o:{self.scene_id}",
                transition=kwargs.get(ATTR_TRANSITION),
                context=self._context,
            )
