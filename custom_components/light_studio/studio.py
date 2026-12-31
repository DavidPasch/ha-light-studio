"""The heart of Light Studio: lamps, scenes and wandering colors."""

from __future__ import annotations

import asyncio
from collections import OrderedDict
from collections.abc import Callable, Iterable, Mapping
from copy import deepcopy
from dataclasses import dataclass, field, replace
from datetime import datetime
import logging
import time
from typing import Any
import uuid

from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.const import (
    ATTR_DOMAIN,
    ATTR_ENTITY_ID,
    ATTR_SERVICE,
    ATTR_SERVICE_DATA,
    EVENT_CALL_SERVICE,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Context,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceValidationError,
    Unauthorized,
)
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.helpers.target import (
    TargetSelection,
    async_extract_referenced_entity_ids,
)
from homeassistant.helpers.translation import async_get_cached_translations
from homeassistant.util import dt as dt_util

from .const import (
    DAY_TRANSITION,
    DEFAULT_FADE,
    DEFAULT_INTERVAL,
    DOMAIN,
    MAX_COMMANDS_PER_SECOND,
    MAX_INTERVAL,
    MIN_INTERVAL,
    OLD_STORAGE_KEY,
    ROOM_HOME,
    ROOM_NONE,
    SOFT_MAX_STEPS,
    SOFT_STEP,
    START_TRANSITION,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .lamp import (
    Caps,
    Light,
    available,
    caps_of,
    capture,
    capture_segments,
    color_data,
    mix,
    point,
    service_data,
    spread,
)
from .presets import Gallery, Preset, paint

_LOGGER = logging.getLogger(__name__)

COLOR_KEYS = {
    "color_name",
    "color_temp_kelvin",
    "effect",
    "hs_color",
    "rgb_color",
    "rgbw_color",
    "rgbww_color",
    "white",
    "xy_color",
}
# Name that the Hue integration gives to the parts of a gradient light strip.
SEGMENT_KEY = "gradient_segment"
SETTING_KEYS = ("interval", "fade", "dynamic")


@dataclass
class Fade:
    """A color change that is under way."""

    start: Light
    end: Light
    began: float
    seconds: float

    def now(self) -> Light:
        """Return the light the lamp should show at this moment."""
        if self.seconds <= 0:
            return dict(self.end)
        return mix(self.start, self.end, (time.monotonic() - self.began) / self.seconds)

    @property
    def done(self) -> bool:
        """Return True once the lamp has arrived."""
        return time.monotonic() - self.began >= self.seconds


@dataclass
class Session:
    """A scene that keeps changing: wandering colors or a scene of the day."""

    room: str
    key: str
    lamps: list[str]
    wander: bool
    preset: Preset | None = None
    colors: list[Light] = field(default_factory=list)
    # Where in the colors a lamp starts, and how many of them it shows at once.
    slots: dict[str, tuple[int, int]] = field(default_factory=dict)
    offset: int = 0
    hour: int = 0
    timer: CALLBACK_TYPE | None = None
    closed: bool = False


class Studio:
    """Manage lamps and scenes and keep colors moving, also with the app closed."""

    def __init__(self, hass: HomeAssistant, gallery: Gallery) -> None:
        """Initialize."""
        self.hass = hass
        self.gallery = gallery
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.lamps: dict[str, dict[str, Any]] = {}
        self.scenes: list[dict[str, Any]] = []
        self.settings: dict[str, dict[str, Any]] = {}
        self.active: dict[str, dict[str, Any]] = {}
        self.sessions: dict[str, Session] = {}
        self._fades: dict[str, Fade] = {}
        self._soft: dict[str, asyncio.Task[None]] = {}
        self._contexts: OrderedDict[str, None] = OrderedDict()
        self._listeners: list[Callable[[], None]] = []
        self._unsub: list[CALLBACK_TYPE] = []
        self._unsub_states: CALLBACK_TYPE | None = None
        self._undo: tuple[str, dict[str, Any]] | None = None

    # --- start and stop -------------------------------------------------------

    async def async_load(self, initial_lamps: Iterable[str]) -> None:
        """Load the library, a new one starts with the lamps of the config flow."""
        if (data := await self._store.async_load()) is None:
            old: Store[dict[str, Any]] = Store(
                self.hass, STORAGE_VERSION, OLD_STORAGE_KEY
            )
            data = await old.async_load() or {
                "lamps": {lamp: {} for lamp in initial_lamps}
            }
            await self._store.async_save(data)
        self.lamps = data["lamps"]
        self.scenes = data.get("scenes", [])
        self.settings = data.get("settings", {})
        self.active = data.get("active", {})

        self._unsub += [
            self.hass.bus.async_listen(EVENT_CALL_SERVICE, self._on_service),
            self.hass.bus.async_listen(
                er.EVENT_ENTITY_REGISTRY_UPDATED, self._on_entity_registry
            ),
            self.hass.bus.async_listen(
                dr.EVENT_DEVICE_REGISTRY_UPDATED, self._on_registry
            ),
            self.hass.bus.async_listen(
                ar.EVENT_AREA_REGISTRY_UPDATED, self._on_registry
            ),
            async_at_started(self.hass, self._resume),
        ]
        self._track()

    async def async_unload(self) -> None:
        """Stop everything, the scenes stay stored."""
        for room in list(self.sessions):
            self._close(room)
        for lamp in list(self._soft):
            self._cancel_soft(lamp)
        for unsub in self._unsub:
            unsub()
        self._unsub.clear()
        if self._unsub_states:
            self._unsub_states()
            self._unsub_states = None
        await self._store.async_save(self._data())

    async def async_remove(self) -> None:
        """Delete the library."""
        await self._store.async_remove()

    async def _resume(self, _hass: HomeAssistant) -> None:
        """Let colors wander on after a restart, only where lamps are still on."""
        for room in list(self.active):
            self._reopen(room)
        self.notify()

    @callback
    def _reopen(self, room: str) -> None:
        active = self.active.get(room)
        if (
            active
            and room not in self.sessions
            and not active.get("dirty")
            and self._target(active["key"])
            and self._lit(self.lamps_in(room))
        ):
            self._open(room, active["key"], active.get("wander", False))

    @callback
    def _data(self) -> dict[str, Any]:
        return {
            "lamps": self.lamps,
            "scenes": self.scenes,
            "settings": self.settings,
            "active": self.active,
        }

    # --- listeners ------------------------------------------------------------

    @callback
    def listen(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        """Call a listener after each change."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def notify(self) -> None:
        """Store the library and tell all listeners."""
        self._store.async_delay_save(self._data, 1)
        for listener in list(self._listeners):
            listener()

    @callback
    def view(self) -> dict[str, Any]:
        """Return everything the interface shows."""
        return {
            "lamps": [
                {
                    "id": lamp,
                    "name": conf.get("name"),
                    "room": self.room_of(lamp),
                    "soft": conf.get("soft", False),
                    "segments": self.segments_of(lamp),
                }
                for lamp, conf in self.lamps.items()
            ],
            "scenes": self.scenes,
            "rooms": {s["room"]: self.room_name(s["room"]) for s in self.scenes},
            "settings": {
                room: self.settings_of(room)
                for room in {*self.settings, *self.rooms(), ROOM_HOME}
            },
            "active": {
                room: {
                    "key": active["key"],
                    "dirty": active["dirty"],
                    **self._running(room),
                }
                for room, active in self.active.items()
            },
        }

    def _running(self, room: str) -> dict[str, Any]:
        """Return the pace at which colors really wander in a room."""
        session = self.sessions.get(room)
        if session is None or not session.wander or len(session.colors) < 2:
            return {"wandering": False}
        interval, fade = self.pace(room, len(session.lamps))
        return {"wandering": True, "interval": interval, "fade": fade}

    # --- lamps and rooms ------------------------------------------------------

    @callback
    def room_of(self, lamp: str) -> str:
        """Return the room of a lamp: chosen here, or its area in Home Assistant."""
        room: str | None = self.lamps.get(lamp, {}).get("room")
        if room and (room == ROOM_NONE or ar.async_get(self.hass).async_get_area(room)):
            return room
        entry = er.async_get(self.hass).async_get(lamp)
        if entry is None:
            return ROOM_NONE
        if entry.area_id:
            return entry.area_id
        if entry.device_id:
            device = dr.async_get(self.hass).async_get(entry.device_id)
            if device and device.area_id:
                return device.area_id
        return ROOM_NONE

    @callback
    def segments_of(self, lamp: str) -> list[str]:
        """Return the entities for the parts of a gradient light strip, in order."""
        registry = er.async_get(self.hass)
        entry = registry.async_get(lamp)
        if entry is None or entry.device_id is None:
            return []
        prefix = f"{entry.unique_id}_segment_"
        found = [
            (int(number), item.entity_id)
            for item in er.async_entries_for_device(registry, entry.device_id)
            if item.translation_key == SEGMENT_KEY
            and item.platform == entry.platform
            and item.unique_id.startswith(prefix)
            and (number := item.unique_id.removeprefix(prefix)).isdecimal()
        ]
        return [entity_id for _, entity_id in sorted(found)] if len(found) > 1 else []

    def _segment_states(self, lamp: str) -> list[State]:
        """Return the states of all segments, nothing if one cannot be reached."""
        states = [self.hass.states.get(item) for item in self.segments_of(lamp)]
        if not all(available(state) for state in states):
            return []
        return [state for state in states if state]

    def _caps(self, lamp: str, state: State) -> Caps:
        return replace(caps_of(state), segments=len(self._segment_states(lamp)))

    def _capture(self, lamp: str) -> Light | None:
        """Read the current light of a lamp, with the colors along a strip."""
        light = capture(self.hass.states.get(lamp))
        if (
            light
            and light.get("m") == "c"
            and "h" in light
            and "fx" not in light
            and (colors := capture_segments(self._segment_states(lamp)))
        ):
            light["seg"] = colors
        return light

    @callback
    def rooms(self) -> list[str]:
        """Return all rooms with lamps."""
        return list(dict.fromkeys(self.room_of(lamp) for lamp in self.lamps))

    @callback
    def lamps_in(self, room: str) -> list[str]:
        """Return the lamps of a room."""
        if room == ROOM_HOME:
            return list(self.lamps)
        return [lamp for lamp in self.lamps if self.room_of(lamp) == room]

    def check_room(self, room: str) -> None:
        """Raise an error if there is nothing to control in a room."""
        if not self.lamps_in(room):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="no_lamps",
                translation_placeholders={"room": self.room_name(room)},
            )

    def room_name(self, room: str) -> str:
        """Return the name of a room as people know it."""
        if room in (ROOM_HOME, ROOM_NONE):
            names = async_get_cached_translations(
                self.hass, self.hass.config.language, "selector", DOMAIN
            )
            return names.get(f"component.{DOMAIN}.selector.room.options.{room}", room)
        area = ar.async_get(self.hass).async_get_area(room)
        return area.name if area else room

    def _states(self, lamps: Iterable[str]) -> dict[str, Any]:
        """Return the states of all lamps that can be reached."""
        return {
            lamp: state
            for lamp in lamps
            if available(state := self.hass.states.get(lamp))
        }

    def _lit(self, lamps: Iterable[str]) -> list[str]:
        return [
            lamp
            for lamp, state in self._states(lamps).items()
            if state.state == STATE_ON
        ]

    async def check_control(self, user_id: str | None, lamps: Iterable[str]) -> None:
        """Raise Unauthorized if a user may not control one of the lamps."""
        if user_id is None:
            return
        user = await self.hass.auth.async_get_user(user_id)
        if user is None:
            raise Unauthorized
        for lamp in lamps:
            if not user.permissions.check_entity(lamp, POLICY_CONTROL):
                raise Unauthorized(entity_id=lamp, permission=POLICY_CONTROL)

    # --- library --------------------------------------------------------------

    @callback
    def _remember(self) -> str:
        """Keep the library as it is for one undo."""
        token = uuid.uuid4().hex
        self._undo = (
            token,
            deepcopy(
                {"lamps": self.lamps, "scenes": self.scenes, "active": self.active}
            ),
        )
        return token

    @callback
    def undo(self, token: str) -> bool:
        """Bring the library back to where it was before the last change."""
        if self._undo is None or self._undo[0] != token:
            return False
        for room in list(self.sessions):
            self._close(room)
        data = self._undo[1]
        self._undo = None
        self.lamps, self.scenes = data["lamps"], data["scenes"]
        self.active = data["active"]
        for active in self.active.values():
            active["wander"] = False
        self._track()
        self.notify()
        return True

    @callback
    def add_lamp(
        self,
        lamp: str,
        name: str | None,
        room: str | None,
        lights: Mapping[str, Light | None],
    ) -> str:
        """Add a lamp and give it a light in the scenes named in lights."""
        token = self._remember()
        self.lamps[lamp] = {
            key: value for key, value in (("name", name), ("room", room)) if value
        }
        for scene in self.scenes:
            if light := lights.get(scene["id"]):
                scene["lamps"][lamp] = light
        self._track()
        self.notify()
        return token

    @callback
    def update_lamp(self, lamp: str, changes: Mapping[str, Any]) -> None:
        """Change name, room or kind of fade of a lamp."""
        conf = self.lamps[lamp]
        for key, value in changes.items():
            if value in (None, "", False):
                conf.pop(key, None)
            else:
                conf[key] = value
        self._undo = None
        self.notify()

    @callback
    def replace_lamp(self, old: str, new: str) -> str:
        """Put a new lamp in the place of an old one, in all scenes too."""
        token = self._remember()
        conf = dict(self.lamps[old])
        # The new lamp hangs where the old one did, whatever its area says.
        conf.setdefault("room", self.room_of(old))
        conf.pop("soft", None)
        state = self.hass.states.get(old)
        if "name" not in conf and state is not None:
            conf["name"] = state.name
        self._swap(old, new)
        self.lamps[new] = conf
        self._drop_from_sessions([old])
        self._track()
        self.notify()
        return token

    @callback
    def remove_lamp(self, lamp: str, wipe: bool) -> str:
        """Remove a lamp, its colors stay in the scenes unless they are wiped."""
        token = self._remember()
        del self.lamps[lamp]
        if wipe:
            for scene in self.scenes:
                scene["lamps"].pop(lamp, None)
        self._drop_from_sessions([lamp])
        self._track()
        self.notify()
        return token

    def _swap(self, old: str, new: str) -> None:
        self.lamps = {
            (new if lamp == old else lamp): conf
            for lamp, conf in self.lamps.items()
            if lamp != new
        }
        for scene in self.scenes:
            if old in scene["lamps"]:
                scene["lamps"] = {
                    (new if lamp == old else lamp): light
                    for lamp, light in scene["lamps"].items()
                    if lamp != new
                }

    @callback
    def scene_by_id(self, scene_id: str) -> dict[str, Any] | None:
        """Return a saved scene."""
        return next((s for s in self.scenes if s["id"] == scene_id), None)

    @callback
    def find_scene(self, name: str, room: str | None = None) -> dict[str, Any] | None:
        """Find a saved scene by id or name, in a room first if one is given."""
        if scene := self.scene_by_id(name):
            return scene
        wanted = name.strip().casefold()
        hits = [s for s in self.scenes if s["name"].casefold() == wanted]
        if room is None:
            return hits[0] if hits else None
        return next((s for s in hits if s["room"] == room), None)

    @callback
    def save_scene(
        self, name: str, room: str, lamps: Iterable[str] | None = None
    ) -> dict[str, Any]:
        """Save the light that is on right now as a scene.

        A scene of the same name in the same room is replaced.
        """
        self.check_room(room)
        wanted = set(self.lamps_in(room) if lamps is None else lamps)
        lights = self._snapshot(lamp for lamp in self.lamps_in(room) if lamp in wanted)
        if not lights:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="nothing_to_save"
            )
        name = name.strip()
        scene = next(
            (
                s
                for s in self.scenes
                if s["room"] == room and s["name"].casefold() == name.casefold()
            ),
            None,
        )
        if scene is None:
            scene = {"id": uuid.uuid4().hex, "name": name, "room": room}
            self.scenes.append(scene)
        scene["lamps"] = lights
        scene.pop("preset", None)
        self._undo = None
        key = f"o:{scene['id']}"
        wander = self.settings_of(room)["dynamic"]
        self._set_active(room, key, wander)
        self._open(room, key, wander)
        self.notify()
        return scene

    @callback
    def add_favorite(self, room: str, preset_id: str) -> dict[str, Any]:
        """Put a gallery scene next to the own scenes of a room.

        It spreads over the lamps of the room like in the gallery, new lamps included.
        """
        self.check_room(room)
        if (preset := self.gallery.presets.get(preset_id)) is None:
            raise _unknown_scene(preset_id)
        for scene in self.scenes:
            if scene["room"] == room and scene.get("preset") == preset_id:
                return scene
        scene = {
            "id": uuid.uuid4().hex,
            "name": preset.title(self.hass.config.language),
            "room": room,
            "preset": preset_id,
            "lamps": {},
        }
        self.scenes.append(scene)
        self._undo = None
        self.notify()
        return scene

    @callback
    def overwrite_scene(self, scene_id: str) -> None:
        """Take over the current light into a scene, for the lamps it has.

        A favorite from the gallery becomes a scene of its own that way.
        """
        scene = self._own(scene_id)
        lamps = self.lamps_in(scene["room"]) if "preset" in scene else scene["lamps"]
        lights = self._snapshot(lamp for lamp in lamps if lamp in self.lamps)
        if "preset" in scene and not lights:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="nothing_to_save"
            )
        scene["lamps"] = {**scene["lamps"], **lights}
        scene.pop("preset", None)
        self._undo = None
        if active := self.active.get(scene["room"]):
            active["dirty"] = False
        self.notify()

    @callback
    def rename_scene(self, scene_id: str, name: str) -> None:
        """Rename a scene."""
        self._own(scene_id)["name"] = name.strip()
        self._undo = None
        self.notify()

    @callback
    def delete_scene(self, scene_id: str) -> str:
        """Delete a scene."""
        scene = self._own(scene_id)
        token = self._remember()
        self.scenes.remove(scene)
        for room, active in list(self.active.items()):
            if active["key"] == f"o:{scene_id}":
                if preset := scene.get("preset"):
                    # The light stays what it is, a scene of the gallery.
                    active["key"] = f"p:{preset}"
                    if session := self.sessions.get(room):
                        session.key = active["key"]
                    continue
                self._close(room)
                del self.active[room]
        self.notify()
        return token

    def _own(self, scene_id: str) -> dict[str, Any]:
        if (scene := self.scene_by_id(scene_id)) is None:
            raise _unknown_scene(scene_id)
        return scene

    def _snapshot(self, lamps: Iterable[str]) -> dict[str, Light]:
        """Read the light as the eye sees it, also in the middle of a fade."""
        lights: dict[str, Light] = {}
        for lamp in lamps:
            if (light := self._capture(lamp)) is None:
                continue
            fade = self._fades.get(lamp)
            if fade and not fade.done and light["on"] and light.get("m") == "c":
                now = fade.now()
                light.pop("xy", None)
                light.pop("seg", None)
                light |= {key: now[key] for key in ("h", "s", "seg") if key in now}
            lights[lamp] = light
        return lights

    # --- settings -------------------------------------------------------------

    @callback
    def settings_of(self, room: str) -> dict[str, Any]:
        """Return the pace of a room."""
        return {
            "interval": DEFAULT_INTERVAL,
            "fade": DEFAULT_FADE,
            "dynamic": False,
            **self.settings.get(room, {}),
        }

    async def async_set(self, room: str, **changes: Any) -> None:
        """Change pace, fade or wandering of a room, also while colors wander."""
        changes = {
            key: value
            for key, value in changes.items()
            if key in SETTING_KEYS and value is not None
        }
        if "interval" in changes:
            changes["interval"] = max(
                MIN_INTERVAL, min(MAX_INTERVAL, float(changes["interval"]))
            )
        if "fade" in changes:
            changes["fade"] = max(0.0, min(MAX_INTERVAL, float(changes["fade"])))
        self.settings[room] = {**self.settings.get(room, {}), **changes}

        session = self.sessions.get(room)
        active = self.active.get(room)
        wandering = session is not None and session.wander
        wanted = changes.get("dynamic", wandering)
        if active and wanted and not wandering:
            if self._lit(self.lamps_in(room)):
                self._open(room, active["key"], True)
                if running := self.sessions.get(room):
                    # Show right away that something is moving now.
                    self._schedule(running, 0.2)
        elif session and wandering and not wanted:
            self._open(room, session.key, False)
            await self._freeze(session.lamps)
        elif session:
            self._schedule(session)
        self.notify()

    @callback
    def pace(self, room: str, count: int) -> tuple[float, float]:
        """Return interval and fade in seconds that really apply to a room."""
        settings = self.settings_of(room)
        interval = max(settings["interval"], count / MAX_COMMANDS_PER_SECOND)
        return interval, min(settings["fade"], interval)

    # --- scenes ---------------------------------------------------------------

    def _target(self, key: str) -> dict[str, Any] | Preset | None:
        """Return the scene behind a key: o:<id> for own scenes, p:<id> for presets."""
        kind, _, ident = key.partition(":")
        if kind == "o":
            scene = self.scene_by_id(ident)
            if scene is None or "preset" not in scene:
                return scene
            ident = scene["preset"]
        return self.gallery.presets.get(ident)

    async def activate(
        self,
        room: str,
        key: str,
        *,
        dynamic: bool | None = None,
        transition: float | None = None,
        brightness: float = 100,
        offset: int = 0,
        context: Context | None = None,
    ) -> None:
        """Switch a scene on in a room, with wandering colors if wanted."""
        target = self._target(key)
        if target is None:
            raise _unknown_scene(key.partition(":")[2])
        self.check_room(room)
        lamps = self.lamps_in(room)
        states = self._states(lamps)
        if isinstance(target, Preset):
            caps = {lamp: self._caps(lamp, state) for lamp, state in states.items()}
            lights = paint(caps, target.look(dt_util.now().hour), offset)
        else:
            lights = {
                lamp: light for lamp, light in target["lamps"].items() if lamp in states
            }
        if brightness != 100:
            lights = {
                lamp: {**light, "b": max(1, min(100, light["b"] * brightness / 100))}
                if "b" in light
                else light
                for lamp, light in lights.items()
            }
        if context is not None:
            await self.check_control(context.user_id, lights)

        self._leave(room, lights)
        if dynamic is not None:
            self.settings[room] = {**self.settings.get(room, {}), "dynamic": dynamic}
        wander = self.settings_of(room)["dynamic"]
        self._set_active(room, key, wander)
        self.notify()
        await self._send(
            lights,
            START_TRANSITION if transition is None else transition,
            full=True,
            context=context,
        )
        # Another scene may have been chosen while the commands were on their way.
        if self.active.get(room, {}).get("key") == key and room not in self.sessions:
            self._open(room, key, wander, offset)
        self.notify()

    async def shuffle(self, room: str) -> None:
        """Give every lamp the next color of the active scene right away."""
        active = self.active.get(room)
        if active is None:
            return
        session = self.sessions.get(room) or self._build(room, active["key"], True)
        if session is None or not session.colors:
            return
        session.offset += 1
        await self._recolor(session, min(1.0, self.settings_of(room)["fade"]))
        if room in self.sessions:
            self._schedule(session)

    async def stop(self, room: str | None = None) -> None:
        """Stop wandering colors in a room or everywhere, the light stays on."""
        for name in [room] if room else list(self.sessions):
            if (session := self.sessions.get(name)) and session.wander:
                await self.async_set(name, dynamic=False)

    @callback
    def _set_active(self, room: str, key: str, wander: bool) -> None:
        """Mark a scene as active; the whole home and single rooms exclude each other."""
        if room == ROOM_HOME:
            self.active.clear()
        else:
            self.active.pop(ROOM_HOME, None)
        self.active[room] = {"key": key, "dirty": False, "wander": wander}

    @callback
    def _leave(self, room: str, lamps: Iterable[str]) -> None:
        """End what is running on lamps that get a new scene."""
        self._close(room)
        lamps = list(lamps)
        self._drop_from_sessions(lamps)
        for lamp in lamps:
            self._cancel_soft(lamp)

    # --- wandering ------------------------------------------------------------

    @callback
    def _build(
        self, room: str, key: str, wander: bool, offset: int = 0
    ) -> Session | None:
        """Prepare a session, None if nothing in this scene can change."""
        target = self._target(key)
        # Lamps out of reach belong to it too, they join in when they come back.
        states = {
            lamp: state
            for lamp in self.lamps_in(room)
            if (state := self.hass.states.get(lamp))
        }
        color_lamps = [lamp for lamp, state in states.items() if caps_of(state).color]
        if isinstance(target, Preset):
            hour = dt_util.now().hour
            look = target.look(hour)
            daily = len(target.looks) > 1
            if not daily and (not wander or len(look.colors) < 2):
                return None
            lamps = list(states) if daily else color_lamps
            return Session(
                room=room,
                key=key,
                lamps=lamps,
                slots={
                    lamp: (index, max(1, len(self.segments_of(lamp))))
                    for index, lamp in enumerate(lamps)
                },
                wander=wander,
                preset=target,
                colors=list(look.colors),
                offset=offset,
                hour=hour,
            )
        if target is None or not wander:
            return None
        colored = {
            lamp: light
            for lamp, light in target["lamps"].items()
            if lamp in color_lamps
            and light["on"]
            and light.get("m") == "c"
            and "h" in light
            and "fx" not in light
        }
        # The colors move from lamp to lamp and through the segments of a strip.
        colors: list[Light] = []
        slots = {}
        for lamp, light in colored.items():
            parts = light.get("seg") or [light]
            slots[lamp] = (len(colors), len(parts))
            colors += [{"m": "c", **point(part)} for part in parts]
        if len({(color["h"], color["s"]) for color in colors}) < 2:
            return None
        return Session(
            room=room,
            key=key,
            lamps=list(colored),
            wander=True,
            colors=colors,
            slots=slots,
            offset=offset,
        )

    @callback
    def _open(self, room: str, key: str, wander: bool, offset: int = 0) -> None:
        """Start changing colors."""
        self._close(room)
        if room in self.active:
            self.active[room]["wander"] = wander
        if session := self._build(room, key, wander, offset):
            self.sessions[room] = session
            self._schedule(session)

    @callback
    def _close(self, room: str) -> None:
        if session := self.sessions.pop(room, None):
            session.closed = True
            if session.timer:
                session.timer()
                session.timer = None

    @callback
    def _drop_from_sessions(self, lamps: Iterable[str]) -> None:
        """Take lamps out of all sessions, a session without lamps ends."""
        gone = set(lamps)
        for room, session in list(self.sessions.items()):
            if gone.isdisjoint(session.lamps):
                continue
            session.lamps = [lamp for lamp in session.lamps if lamp not in gone]
            if not session.lamps:
                self._close(room)
                if room in self.active:
                    self.active[room]["wander"] = False

    @callback
    def _schedule(
        self, session: Session, delay: float | None = None, elapsed: float = 0
    ) -> None:
        """Set the timer for the next change, elapsed is what the last one took."""
        if session.closed:
            return
        if session.timer:
            session.timer()
            session.timer = None
        if delay is None:
            delays = []
            if session.wander and len(session.colors) > 1:
                interval = self.pace(session.room, len(session.lamps))[0]
                delays.append(max(0.5, interval - elapsed))
            if session.preset and (change := session.preset.next_change(session.hour)):
                now = dt_util.now()
                past = now.hour * 3600 + now.minute * 60 + now.second
                delays.append(max(1.0, change * 3600 - past + 1.0))
            if not delays:
                return
            delay = min(delays)

        @callback
        def _start_step(_now: datetime) -> None:
            session.timer = None
            self.hass.async_create_background_task(
                self._step(session), f"{DOMAIN} {session.room}"
            )

        session.timer = async_call_later(self.hass, delay, _start_step)

    async def _step(self, session: Session) -> None:
        """Change the colors once and plan the next change."""
        if session.closed:
            return
        began = time.monotonic()
        hour = dt_util.now().hour
        preset = session.preset
        new_look = preset and preset.look(hour) != preset.look(session.hour)
        session.hour = hour
        try:
            if preset and new_look:
                look = preset.look(hour)
                session.colors = list(look.colors)
                caps = {
                    lamp: self._caps(lamp, state)
                    for lamp, state in self._states(session.lamps).items()
                }
                lights = paint(caps, look, session.offset)
                await self._send(lights, DAY_TRANSITION, full=True, only_lit=True)
            elif session.wander and session.colors:
                session.offset += 1
                fade = self.pace(session.room, len(session.lamps))[1]
                await self._recolor(session, fade)
        except HomeAssistantError as err:
            _LOGGER.debug("Colors in %s did not change: %s", session.room, err)
        self._schedule(session, elapsed=time.monotonic() - began)

    async def _recolor(self, session: Session, fade: float) -> None:
        """Give every lamp of a session its next color, brightness stays as it is."""
        count = len(session.colors)
        lights: dict[str, Light] = {}
        for lamp in session.lamps:
            start, parts = session.slots[lamp]
            color, *more = (
                session.colors[(start + part + session.offset) % count]
                for part in range(parts)
            )
            lights[lamp] = {"on": True, "m": color["m"], **point(color)}
            if more and count > 1:
                lights[lamp]["seg"] = [point(color), *map(point, more)]
        await self._send(lights, fade, full=False, only_lit=True)

    async def _freeze(self, lamps: Iterable[str]) -> None:
        """Hold colors where they are in the middle of a fade."""
        lights = {}
        for lamp in lamps:
            self._cancel_soft(lamp)
            if (fade := self._fades.get(lamp)) and not fade.done:
                lights[lamp] = fade.now()
        if lights:
            await self._send(lights, 0.4, full=False, only_lit=True)

    # --- commands -------------------------------------------------------------

    @callback
    def _context(self, parent: Context | None = None) -> Context:
        """Return a context by which own commands are recognized later."""
        context = Context(
            user_id=parent.user_id if parent else None,
            parent_id=parent.id if parent else None,
        )
        self._contexts[context.id] = None
        while len(self._contexts) > 500:
            self._contexts.popitem(last=False)
        return context

    async def _send(
        self,
        lights: Mapping[str, Light],
        seconds: float,
        *,
        full: bool,
        only_lit: bool = False,
        context: Context | None = None,
    ) -> None:
        """Send lights to the lamps, each lamp for itself so that none holds up others."""
        own = self._context(context)
        jobs = []
        for lamp, light in lights.items():
            state = self.hass.states.get(lamp)
            if state is None or not available(state):
                continue
            if only_lit and state.state != STATE_ON:
                continue
            jobs.append(self._send_one(lamp, light, seconds, full, own))
        results = await asyncio.gather(*jobs, return_exceptions=True)
        errors = [result for result in results if isinstance(result, Exception)]
        for error in errors:
            if isinstance(error, Unauthorized):
                raise error
            _LOGGER.warning("A lamp did not follow: %s", error or type(error).__name__)
        if errors and len(errors) == len(results):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="no_lamp_followed"
            ) from errors[0]

    async def _send_one(
        self, lamp: str, light: Light, seconds: float, full: bool, context: Context
    ) -> None:
        state = self.hass.states.get(lamp)
        assert state is not None
        domain = state.domain
        caps = caps_of(state)
        self._cancel_soft(lamp)
        before = self._fades.pop(lamp, None)
        fades = domain == "light" and caps.transition
        data: dict[str, Any] = {ATTR_ENTITY_ID: lamp}

        if not light["on"]:
            if state.state == STATE_OFF:
                return
            if fades:
                data["transition"] = seconds
            await self._call(domain, "turn_off", data, context)
            return
        if domain != "light":
            await self._call(domain, "turn_on", data, context)
            return

        start = before.now() if before and not before.done else self._capture(lamp)
        if start and start.get("m") == "c" and light.get("m") == "c" and "h" in start:
            self._fades[lamp] = Fade(start, light, time.monotonic(), seconds)

        soft = not caps.transition or self.lamps.get(lamp, {}).get("soft")
        if soft and seconds >= 2 * SOFT_STEP and not full and lamp in self._fades:
            self._soft[lamp] = self.hass.async_create_background_task(
                self._soft_fade(lamp, self._fades[lamp], context), f"{DOMAIN} {lamp}"
            )
            return
        data |= service_data(light, state) if full else color_data(light, caps)
        if fades:
            data["transition"] = seconds
        await self._turn_on(lamp, light, data, context)

    async def _turn_on(
        self, lamp: str, light: Light, data: dict[str, Any], context: Context
    ) -> None:
        """Switch a lamp on, a strip with a color for each of its segments.

        Commands to all segments at the same moment reach the Hue bridge as one.
        A single color goes to the segments too: Hue strips flash when they change
        from one color for the whole strip to colors for the segments.
        """
        colors = light.get("seg")
        if not colors and light.get("m") == "c" and "h" in light and "fx" not in light:
            colors = [point(light)]
        segments = self._segment_states(lamp) if colors else []
        if not segments:
            await self._call("light", "turn_on", data, context)
            return
        shared = {k: v for k, v in data.items() if k in ("brightness", "transition")}
        if "effect" in data:
            await self._call(
                "light",
                "turn_on",
                {ATTR_ENTITY_ID: lamp, "effect": data["effect"]},
                context,
            )
        await asyncio.gather(
            *(
                self._call(
                    "light",
                    "turn_on",
                    {
                        ATTR_ENTITY_ID: state.entity_id,
                        **color_data({"m": "c", **color}, caps_of(state)),
                        **shared,
                    },
                    context,
                )
                for state, color in zip(
                    segments, spread(colors, len(segments)), strict=True
                )
            )
        )

    async def _soft_fade(self, lamp: str, fade: Fade, context: Context) -> None:
        """Fade a lamp in small steps that cannot do it on its own."""
        count = max(1, sum(not task.done() for task in self._soft.values()))
        gap = max(
            SOFT_STEP, count / MAX_COMMANDS_PER_SECOND, fade.seconds / SOFT_MAX_STEPS
        )
        try:
            while True:
                await asyncio.sleep(gap)
                state = self.hass.states.get(lamp)
                if state is None or state.state != STATE_ON:
                    return
                caps = caps_of(state)
                light = fade.now()
                data = {ATTR_ENTITY_ID: lamp, **color_data(light, caps)}
                if caps.transition:
                    data["transition"] = round(gap, 2)
                last = fade.done
                await self._turn_on(lamp, light, data, context)
                if last:
                    return
        except HomeAssistantError as err:
            _LOGGER.debug("Fade of %s ended early: %s", lamp, err)
        finally:
            if self._soft.get(lamp) is asyncio.current_task():
                del self._soft[lamp]

    @callback
    def _cancel_soft(self, lamp: str) -> None:
        if task := self._soft.pop(lamp, None):
            task.cancel()

    async def _call(
        self, domain: str, service: str, data: dict[str, Any], context: Context
    ) -> None:
        await self.hass.services.async_call(
            domain, service, data, blocking=True, context=context
        )

    # --- what happens outside of Light Studio ------------------------------------

    @callback
    def _track(self) -> None:
        """Follow the states of all lamps."""
        if self._unsub_states:
            self._unsub_states()
        self._unsub_states = async_track_state_change_event(
            self.hass, list(self.lamps), self._on_state
        )

    @callback
    def _on_state(self, event: Event[EventStateChangedData]) -> None:
        """Let go of a lamp that is switched off, it must never come on again by itself."""
        new, old = event.data["new_state"], event.data["old_state"]
        if (
            new
            and new.state == STATE_ON
            and not available(old)
            and self.hass.is_running
        ):
            # Lamps can take longer to come back after a restart than Home Assistant.
            for room in (self.room_of(event.data["entity_id"]), ROOM_HOME):
                self._reopen(room)
            return
        if (
            new is None
            or new.state != STATE_OFF
            or old is None
            or old.state != STATE_ON
        ):
            return
        lamp = event.data["entity_id"]
        self._cancel_soft(lamp)
        self._fades.pop(lamp, None)
        self._drop_from_sessions([lamp])
        changed = False
        for room in (self.room_of(lamp), ROOM_HOME):
            if room in self.active and not self._lit(self.lamps_in(room)):
                self._close(room)
                del self.active[room]
                changed = True
        if changed:
            self.notify()

    @callback
    def _on_service(self, event: Event) -> None:
        """Notice when somebody else changes a lamp."""
        if (
            event.data[ATTR_DOMAIN] not in ("light", "switch")
            or event.data[ATTR_SERVICE] not in ("turn_on", "turn_off", "toggle")
            or event.context.id in self._contexts
            or not self.active
        ):
            return
        data = event.data[ATTR_SERVICE_DATA] or {}
        selected = async_extract_referenced_entity_ids(self.hass, TargetSelection(data))
        named = selected.referenced | selected.indirectly_referenced
        touched = {
            lamp
            for lamp in self.lamps
            if lamp in named or not named.isdisjoint(self.segments_of(lamp))
        }
        if data.get(ATTR_ENTITY_ID) == "all":
            touched = {
                lamp for lamp in self.lamps if lamp.startswith(event.data[ATTR_DOMAIN])
            }
        if not touched:
            return
        if COLOR_KEYS & set(data):
            for lamp in touched:
                self._cancel_soft(lamp)
                self._fades.pop(lamp, None)
            self._drop_from_sessions(touched)
        for room, active in self.active.items():
            if not touched.isdisjoint(self.lamps_in(room)):
                active["dirty"] = True
        self.notify()

    @callback
    def _on_entity_registry(
        self, event: Event[er.EventEntityRegistryUpdatedData]
    ) -> None:
        """Keep up with new entity ids and rooms."""
        entity_id = event.data["entity_id"]
        old = event.data.get("old_entity_id")
        if old and old in self.lamps:
            self._swap(str(old), entity_id)
            self._drop_from_sessions([str(old)])
            self._undo = None
            self._track()
            self.notify()
        elif entity_id in self.lamps or (
            (entry := er.async_get(self.hass).async_get(entity_id))
            and entry.translation_key == SEGMENT_KEY
        ):
            self.notify()

    @callback
    def _on_registry(self, _event: Event) -> None:
        for listener in list(self._listeners):
            listener()


def _unknown_scene(name: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="unknown_scene",
        translation_placeholders={"scene": name},
    )
