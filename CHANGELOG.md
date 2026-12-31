# Changelog

## 0.5.0 (2026-12-31)

### Added
- Circle for whites, warm at the top and cold at the bottom, in the range of the lamp. Lamps without colors show it instead of the color wheel
- **Undo** below the circle takes back color, white, brightness, on and off, and scenes, step by step for each room
- **Random** gives the lamps that are on colors that go together, or random whites on the circle for whites
- Two small round symbols to change between colors and whites for lamps that have both. The lamp only changes once you choose something
- "Fade in small steps" is also there for lamps with adjustable white, and their white now fades along with the brightness
- Category for the Marketplace

### Changed
- All texts are in language files now, English and German so far. The page follows the language of the person who is signed in, also for numbers
- Errors show in the language of the person instead of in English, and so do the names of the scenes when you hover over them
- The circle for whites replaces the slider for whites
- Whites have more natural colors on the screen, from amber over cream to a touch of blue
- "Add lamp" also counts new lamps with adjustable white

## 0.4.1 (2026-12-30)

### Changed
- The description in the Marketplace leaves out the steps for installation and development, setup has its own section
- The checks for the Marketplace also run every day

Nothing changes in the integration itself.

## 0.4.0 (2026-12-30)

### Added
- Gallery group "Celebrations" with 16 new scenes made for Light Studio, from New Year's Eve, carnival and Easter to Pride, Diwali and Advent

### Changed
- Pictures of the description also show in the Marketplace, with a link that opens Light Studio there
- NOTICE contains the full license text of Lit, which the interface is built with
- The active gallery scene shows its group below the name
- New pictures with lamps of different brands

## 0.3.0 (2026-12-30)

### Changed
- Lichtstudio is now called **Light Studio**. The integration is `light_studio`, its actions are `light_studio.*`, the page is `/light-studio` and the card is `custom:ha-light-studio-card`

### Fixed
- Gradient light strips flashed when a scene with one color for the strip was followed by a scene with a color for each segment

### Upgrading from Lichtstudio
1. Copy the folder `light_studio` to `custom_components`, keep the old folder `lichtstudio` for now and restart Home Assistant
2. Add the integration "Light Studio". It takes over lamps, favorites and settings
3. Change the card type in your dashboards, and the entity IDs of scenes in your automations
4. Remove the integration "Lichtstudio", then its folder

## 0.2.1 (2026-12-30)

### Added
- Card option "Show brightness" (`brightness`), which hides or shows the brightness slider

### Changed
- The small card ("Favorites only") no longer shows "Gallery" or the number of lamps below each favorite
- The card picker describes the card in English or German
- README, pictures and release notes are in English

## 0.2.0 (2026-12-30)

### Added
- Gradient light strips: each segment has its own color, in scenes, while colors wander and on the color wheel
- Star a gallery scene to make it a favorite of the room. It spreads to new lamps by itself
- Card option "Favorites only" (`favorites_only`) for a small card with nothing else to choose

### Changed
- Your own scenes are now called favorites and are grouped by room as devices such as "Lichtstudio – Living room". Existing scenes keep their entity IDs
- Finer interface with clearly separated areas

## 0.1.0 (2026-12-30)

First version.

- Gallery with 166 scenes in 25 groups
- Save the current light as a scene, with scene entities for automations and voice
- Wandering colors with adjustable interval and fade
- Add, replace and remove lamps. New lamps are offered a fitting color for each existing scene
- Page in the sidebar and dashboard card in the active theme, on desktop and phone
- Actions `activate`, `save_scene`, `wander` and `stop`
