# Lichtstudio

Lichtszenen für alle Farblampen in Home Assistant, egal von welchem Hersteller. (*English below.*)

- **Galerie** mit 146 Szenen, die Hue anbietet, in 24 Gruppen, dazu 20 eigene
- **Aktuelles Licht speichern:** was die Lampen gerade zeigen, wird eine eigene Szene
- **Farben wandern lassen:** du bestimmst, wie oft sie wechseln (2 Sekunden bis 10 Minuten) und wie lange sie ineinander übergehen. Das läuft in Home Assistant und geht weiter, wenn die App zu ist
- **Lampen hinzufügen, ersetzen, entfernen:** neue Lampen bekommen in bestehenden Szenen eine passende Farbe vorgeschlagen
- Eigene Seite in der Seitenleiste und eine **Dashboard-Karte**, beide im aktiven Theme, auch am Handy
- Eigene Szenen sind normale Szenen-Entitäten und lassen sich in Automationen und per Sprache verwenden

## Installation

1. Im Marketplace von Home Assistant über „Add from link“ die Adresse dieses Repos eintragen und Lichtstudio installieren. Ohne Marketplace: den Ordner `custom_components/lichtstudio` nach `config/custom_components/` kopieren.
2. Home Assistant neu starten.
3. Unter Einstellungen > Geräte & Dienste die Integration **Lichtstudio** hinzufügen und die Lampen auswählen.

## Karte

```yaml
type: custom:lichtstudio-card
area: wohnzimmer # weglassen für das ganze Haus
own: true        # eigene Szenen
wander: true     # wandernde Farben
gallery: true    # Galerie
group: cozy      # Gruppe, mit der die Galerie öffnet
```

## Aktionen

| Aktion | Zweck |
| --- | --- |
| `lichtstudio.activate` | Szene einschalten, eigene oder aus der Galerie |
| `lichtstudio.save_scene` | aktuelles Licht als Szene speichern |
| `lichtstudio.wander` | wandernde Farben starten oder ihr Tempo ändern |
| `lichtstudio.stop` | wandernde Farben anhalten |

```yaml
action: lichtstudio.activate
data:
  scene: Savannen-Sonnenuntergang
  area_id: wohnzimmer
  dynamic: true
  interval: 30 # neue Farben alle 30 Sekunden
  fade: 10     # Übergang in 10 Sekunden
```

## Gut zu wissen

- Eine Überblendung dauert höchstens so lange wie der Abstand zum nächsten Wechsel. Sind beide gleich, fließen die Farben ohne Pause.
- Lampen, die nicht selbst überblenden können, führt Lichtstudio in kleinen Schritten. Springt eine Lampe trotzdem, hilft in ihren Einstellungen „In kleinen Schritten überblenden“.
- Bei vielen Lampen wechseln die Farben seltener als eingestellt, höchstens etwa acht Befehle pro Sekunde, damit Zigbee und Hue Bridge mitkommen.
- Eine ausgeschaltete Lampe bleibt aus. Wer eine Farbe von Hand ändert, nimmt diese Lampe aus dem Wandern heraus. Änderungen in der Hue-App erkennt Lichtstudio nicht.
- Lichtbänder mit Farbverlauf leuchten in einer Farbe. Ihre Abschnitte, die Home Assistant als ausgeblendete Entitäten anlegt, nutzt Lichtstudio noch nicht.
- Der Tagesverlauf der drei 24-Stunden-Szenen ist nachempfunden, Hue veröffentlicht dafür keine Werte.

## English

Light scenes for all color lamps in Home Assistant, whatever their brand: a gallery of 146 scenes known from Hue and 20 more, saving the current light as a scene, colors that wander with adjustable interval and fade (also with the app closed), a dialog that finds a fitting color for new lamps, a panel and a dashboard card in your theme. The interface is available in German and English.

Install it from this repository through the Marketplace, or copy `custom_components/lichtstudio` to your configuration, restart, and add the integration **Lichtstudio** under Settings > Devices & services.

## Development

```sh
pip install -r requirements_test.txt && pytest
cd frontend && npm ci && npm test && npm run build
```

## License

Apache License 2.0. Scene colors come from [hass-scene_presets](https://github.com/Hypfer/hass-scene_presets) by Sören Beye, see [NOTICE](NOTICE). Not connected to Philips or Signify.
