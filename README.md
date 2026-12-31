# Light Studio

Light scenes for every color lamp in Home Assistant, whatever its brand. Lamps with adjustable white and dimmable lamps join in.

![Light Studio on the desktop: color wheel with the segments of a light strip, favorites and scene gallery](docs/desktop-dark.png)

- **Gallery** with 182 scenes in 26 groups, among them winter, Halloween and celebrations through the year. 36 are made for Light Studio
- **Favorites for each room:** save what the lamps are showing, or give a gallery scene a star
- **Gradient light strips:** each segment has its own color, in scenes, while colors wander and on the color wheel
- **Colors and whites:** the color wheel for color lamps, a circle from warm to cold for lamps with adjustable white. Lamps with both have two small symbols to change between them
- **Undo and random:** take back the last changes in a room, or let chance pick colors that go together
- **Wandering colors:** you set how often they change (2 seconds to 10 minutes) and how long they fade into each other. This runs in Home Assistant and goes on when the app is closed
- **Add, replace and remove lamps:** new lamps are offered a fitting color for each existing scene
- A page in the sidebar and a **dashboard card**, both in your active theme, on phones too
- Favorites are regular scene entities, grouped by room ("Light Studio – Living room"), for automations and voice

![Light Studio on a phone: light, scenes and lamps](docs/phone.png)

The pictures show example lamps. The interface is available in English and German and follows the language you use in Home Assistant. Changes in each version are listed in the [changelog](CHANGELOG.md).

<!-- ha-marketplace:exclude-start -->
## Installation

1. Search for **Light Studio** in the Marketplace of Home Assistant (Settings > Marketplace), or [open it there](https://my.home-assistant.io/redirect/hacs_repository/?owner=DavidPasch&repository=ha-light-studio&category=integration), and download it. Without the Marketplace, copy the folder `custom_components/light_studio` to `config/custom_components/`.
2. Restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Setup

Under Settings > Devices & services, add the integration **Light Studio** and choose your lamps.

## Card

![Small card with the favorites of a room](docs/card.png)

"Favorites only" gives you this small card. It shows the brightness and the favorites of the room, with nothing else to choose. "Show brightness" shows or hides the slider:

```yaml
type: custom:ha-light-studio-card
area: living_room
favorites_only: true
brightness: false # without the brightness slider
```

With everything:

```yaml
type: custom:ha-light-studio-card
area: living_room # leave out for the whole home
brightness: true  # brightness slider
own: true         # favorites
wander: true      # wandering colors
gallery: true     # gallery
group: cozy       # group the gallery opens with
```

## Actions

| Action | Purpose |
| --- | --- |
| `light_studio.activate` | turn on a scene, your own or one from the gallery |
| `light_studio.save_scene` | save the current light as a scene |
| `light_studio.wander` | start wandering colors or change their pace |
| `light_studio.stop` | stop wandering colors |

```yaml
action: light_studio.activate
data:
  scene: Savanna sunset
  area_id: living_room
  dynamic: true
  interval: 30 # new colors every 30 seconds
  fade: 10     # fade for 10 seconds
```

## Good to know

- A fade lasts at most as long as the time to the next change. If both are equal, colors flow without a pause.
- Lamps that cannot fade by themselves are led there in small steps. If a lamp still jumps, turn on "Fade in small steps" in its settings.
- With many lamps, colors change less often than set, at about eight commands per second at most, so that Zigbee and the Hue Bridge can keep up.
- A lamp that is off stays off. If you change a color by hand, that lamp stops wandering. Light Studio does not notice scenes and changes made in the app of the lamp maker.
- The segments of a light strip need the hidden entities that the Hue integration creates in recent versions of Home Assistant. Without them the strip shows one color. Brightness and on/off always apply to the whole strip.
- A favorite from the gallery spreads to new lamps by itself. Once you keep a change in it, it becomes a fixed scene of your own.
- The course of the day in the three 24-hour scenes is an approximation.

<!-- ha-marketplace:exclude-start -->
## Development

```sh
pip install -r requirements_test.txt && pytest
cd frontend && npm ci && npm test && npm run build
```

Texts of the page are in `frontend/src/lang`, texts of the integration in `custom_components/light_studio/translations`.
<!-- ha-marketplace:exclude-end -->

## License

Apache License 2.0. Scene colors come from [hass-scene_presets](https://github.com/Hypfer/hass-scene_presets) by Sören Beye, see [NOTICE](NOTICE). Philips Hue is a trademark of Koninklijke Philips N.V. Light Studio is not made, endorsed or supported by Philips or Signify.
