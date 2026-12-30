"""Set up Light Studio in the user interface."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig
import voluptuous as vol

from .const import CONF_LAMPS, DOMAIN


@callback
def find_lamps(hass: HomeAssistant) -> list[str]:
    """Return all single lamps, without groups, hidden ones and status lights."""
    registry = er.async_get(hass)
    lamps = []
    for state in hass.states.async_all("light"):
        if ATTR_ENTITY_ID in state.attributes or state.attributes.get("is_hue_group"):
            continue
        entry = registry.async_get(state.entity_id)
        if entry and (entry.hidden_by or entry.entity_category):
            continue
        lamps.append(state.entity_id)
    return sorted(lamps)


class LightStudioConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask which lamps Light Studio starts with."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the lamps."""
        if user_input is not None:
            return self.async_create_entry(title="Light Studio", data=user_input)
        schema = vol.Schema(
            {
                vol.Required(CONF_LAMPS, default=find_lamps(self.hass)): EntitySelector(
                    EntitySelectorConfig(domain=["light", "switch"], multiple=True)
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)
