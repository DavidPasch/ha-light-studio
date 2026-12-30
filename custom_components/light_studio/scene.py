"""Own scenes as scene entities, for automations, voice and dashboards."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ATTR_TRANSITION
from homeassistant.components.scene import Scene
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import slugify

from . import LightStudioConfigEntry
from .const import DOMAIN
from .studio import Studio


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LightStudioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Keep one scene entity for each own scene, grouped by room."""
    studio = entry.runtime_data
    entities: dict[str, OwnScene] = {}

    @callback
    def sync_rooms() -> None:
        """Keep one device for each room with scenes, it groups them everywhere."""
        devices, registry = dr.async_get(hass), er.async_get(hass)
        rooms = {scene["room"] for scene in studio.scenes}
        wanted = {_identifier(entry.entry_id, room): room for room in rooms}
        known = {
            identifier
            for device in dr.async_entries_for_config_entry(devices, entry.entry_id)
            for identifier in device.identifiers
        }
        for identifier, room in wanted.items():
            device = devices.async_get_or_create(
                config_entry_id=entry.entry_id,
                identifiers={identifier},
                name=_device_name(studio, room),
                entry_type=dr.DeviceEntryType.SERVICE,
            )
            if identifier not in known and ar.async_get(hass).async_get_area(room):
                devices.async_update_device(device.id, area_id=room)
            # Scenes of version 0.1 were all on one device.
            for scene in studio.scenes:
                if scene["room"] == room and (
                    entity_id := registry.async_get_entity_id(
                        "scene", DOMAIN, scene["id"]
                    )
                ):
                    registry.async_update_entity(entity_id, device_id=device.id)
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
            if not any(item in wanted for item in device.identifiers):
                devices.async_remove_device(device.id)

    @callback
    def sync() -> None:
        sync_rooms()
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

    # Entities of scenes that were deleted while Light Studio was not loaded.
    known = {scene["id"] for scene in studio.scenes}
    registry = er.async_get(hass)
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if item.unique_id not in known:
            registry.async_remove(item.entity_id)

    sync()
    entry.async_on_unload(studio.listen(sync))


def _identifier(entry_id: str, room: str) -> tuple[str, str]:
    return (DOMAIN, f"{entry_id}_{room}")


def _device_name(studio: Studio, room: str) -> str:
    return f"Light Studio – {studio.room_name(room)}"


class OwnScene(Scene):
    """A scene saved in Light Studio."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:palette"

    def __init__(self, studio: Studio, entry_id: str, scene: dict[str, Any]) -> None:
        """Initialize."""
        self.studio = studio
        self.scene_id: str = scene["id"]
        self._attr_unique_id = scene["id"]
        self._attr_name = scene["name"]
        # Without it, some scenes get the room twice in their entity id.
        room = studio.room_name(scene["room"])
        self.entity_id = f"scene.{slugify(f'{DOMAIN} {room} {scene["name"]}')}"
        self._attr_device_info = DeviceInfo(
            identifiers={_identifier(entry_id, scene["room"])},
            name=_device_name(studio, scene["room"]),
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
