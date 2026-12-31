"""Light Studio: light scenes for all color lamps in Home Assistant."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.translation import async_get_translations
from homeassistant.helpers.typing import ConfigType

from .const import CONF_LAMPS, DOMAIN, VERSION
from .presets import PRESETS_FILE, load_gallery
from .services import async_setup_services
from .studio import Studio
from .websocket_api import async_setup_websocket

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type LightStudioConfigEntry = ConfigEntry[Studio]

PLATFORMS = [Platform.SCENE]
STATIC_URL = f"/{DOMAIN}_static"
SCRIPT_URL = f"{STATIC_URL}/light-studio.js?v={VERSION}"
PANEL_URL = "light-studio"
PRESETS_URL = f"{STATIC_URL}/presets.json"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up what stays for as long as Home Assistant runs."""
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                f"{STATIC_URL}/light-studio.js",
                str(Path(__file__).parent / "frontend" / "light-studio.js"),
                True,
            ),
            StaticPathConfig(PRESETS_URL, str(PRESETS_FILE), True),
        ]
    )
    async_setup_services(hass)
    async_setup_websocket(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: LightStudioConfigEntry) -> bool:
    """Set up Light Studio."""
    gallery = await hass.async_add_executor_job(load_gallery)
    # Names of rooms need the translations, from here on they are in the cache.
    await async_get_translations(hass, hass.config.language, "selector", [DOMAIN])
    studio = Studio(hass, gallery)
    await studio.async_load(entry.data.get(CONF_LAMPS, []))
    entry.runtime_data = studio

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name="ha-light-studio-panel",
        sidebar_title="Light Studio",
        sidebar_icon="mdi:palette",
        module_url=SCRIPT_URL,
        require_admin=False,
    )
    # The dashboard card lives in the same file.
    frontend.add_extra_js_url(hass, SCRIPT_URL)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: LightStudioConfigEntry
) -> bool:
    """Unload Light Studio."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    frontend.async_remove_panel(hass, PANEL_URL)
    frontend.remove_extra_js_url(hass, SCRIPT_URL)
    await entry.runtime_data.async_unload()
    return True


async def async_remove_entry(
    hass: HomeAssistant, entry: LightStudioConfigEntry
) -> None:
    """Delete the stored scenes together with the integration."""
    gallery = await hass.async_add_executor_job(load_gallery)
    await Studio(hass, gallery).async_remove()
