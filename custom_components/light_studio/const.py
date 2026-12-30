"""Constants for Light Studio."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "light_studio"
VERSION: Final = "0.4.0"

CONF_LAMPS: Final = "lamps"

STORAGE_KEY: Final = DOMAIN
# The integration was called Lichtstudio up to version 0.2.
OLD_STORAGE_KEY: Final = "lichtstudio"
STORAGE_VERSION: Final = 1

# Pseudo rooms next to the areas of Home Assistant.
ROOM_HOME: Final = "home"
ROOM_NONE: Final = "none"

DEFAULT_INTERVAL: Final = 15.0
DEFAULT_FADE: Final = 4.0
MIN_INTERVAL: Final = 2.0
MAX_INTERVAL: Final = 3600.0

# Transition in seconds when a scene is switched on.
START_TRANSITION: Final = 1.0
# A scene of the day moves on to its next look this slowly.
DAY_TRANSITION: Final = 60.0

# A Zigbee network and the Hue bridge take roughly ten light commands per second.
# Light Studio stays below that, for large rooms by changing colors less often.
MAX_COMMANDS_PER_SECOND: Final = 8.0

# Smallest gap between two steps when Light Studio does the fade itself.
SOFT_STEP: Final = 0.5
SOFT_MAX_STEPS: Final = 40
