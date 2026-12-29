[![Tests](https://github.com/Xerolux/tesla-garage-geo/actions/workflows/tests.yml/badge.svg)](https://github.com/Xerolux/tesla-garage-geo/actions/workflows/tests.yml)
[![HACS validation](https://github.com/Xerolux/tesla-garage-geo/actions/workflows/hacs.yml/badge.svg)](https://github.com/Xerolux/tesla-garage-geo/actions/workflows/hacs.yml)
[![HACS](https://img.shields.io/badge/HACS-custom-41BDF5.svg)](https://hacs.xyz/)
[![Release](https://img.shields.io/github/v/release/Xerolux/tesla-garage-geo?display_name=tag&color=0369a1)](https://github.com/Xerolux/tesla-garage-geo/releases/latest)
[![MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

<p align="center">
  <strong>Dein Tesla parkt von selbst ein. Ich baue das in meiner Freizeit – danke für jeden Stern und jeden Kaffee! ☕</strong><br>
  <a href="https://github.com/Xerolux/tesla-garage-geo"><img src="https://img.shields.io/github/stars/Xerolux/tesla-garage-geo?style=for-the-badge&logo=github&logoColor=white&label=Stern%20geben&color=f7b52c" alt="Stern auf GitHub geben"></a>
  <a href="https://github.com/sponsors/xerolux"><img src="https://img.shields.io/badge/Sponsor%20on%20GitHub-ea4aaa?logo=githubsponsors&logoColor=white&style=for-the-badge" alt="Sponsor on GitHub"></a>
  <a href="https://www.patreon.com/c/Xerolux"><img src="https://img.shields.io/badge/Join%20on-Patreon-141518?logo=patreon&logoColor=white&style=for-the-badge" alt="Join on Patreon"></a>
  <a href="https://ko-fi.com/xerolux"><img src="https://img.shields.io/badge/Tip%20on-Ko--fi-ff5e5b?logo=ko-fi&logoColor=white&style=for-the-badge" alt="Tip on Ko-fi"></a>
  <a href="https://www.buymeacoffee.com/xerolux"><img src="https://img.shields.io/badge/Buy%20Me%20A%20Coffee-xerolux-ffdd00?logo=buy-me-a-coffee&logoColor=black&style=for-the-badge" alt="Buy Me A Coffee"></a>
  <a href="https://paypal.me/xerolux"><img src="https://img.shields.io/badge/PayPal-xerolux-0070ba?logo=paypal&logoColor=white&style=for-the-badge" alt="PayPal"></a>
  <a href="https://ts.la/sebastian564489"><img src="https://img.shields.io/badge/Tesla-Referral-cc0000?logo=tesla&logoColor=white&style=for-the-badge" alt="Tesla-Empfehlungslink"></a>
</p>

*[English version](README.md)*


Home-Assistant-Integration für ein GPS-gesteuertes Garagentor. Ein Eintrag verwaltet ein Tor und einen oder mehrere Tracker. TeslaLogger, Tessie und andere Quellen funktionieren, wenn ihre HA-Entitäten die unten genannten Attribute liefern.

**Testversion 0.2.0b1 · Simulation ist voreingestellt, auch nach einem Update von 0.1.0.** In der Simulation sendet die Integration keine Torbefehle und keine Benachrichtigungen. Konfigurierte Kameras, Bildspeicherung und die Übertragung zum Erkennungsdienst bleiben aktiv.

## Installation und erste Fahrt

1. In HACS das [Repository](https://github.com/Xerolux/tesla-garage-geo) als benutzerdefinierte Integration hinzufügen, installieren und Home Assistant neu starten. Für lokale Tests den Ordner `custom_components/tesla_garage_geo` in den entsprechenden Konfigurationsordner kopieren.
2. Unter Einstellungen → Geräte & Dienste → Integration hinzufügen nach Tesla Garage Geo suchen. Pro Tor einen Eintrag anlegen. Weitere Fahrzeuge am selben Tor über „Weitere GPS-Entitäten“ hinzufügen.
3. Automatik und Simulation eingeschaltet lassen. Zu Hause und außerhalb starten, jeweils eine Ankunft und Abfahrt beobachten. Der Sensor für die letzte Entscheidung sollte einmal `would_open` bzw. `would_close` melden. Die Simulation bewegt das Tor nicht. Um Schließen zu simulieren, muss das Cover bereits offen gemeldet sein.
4. Über „Konfigurieren“ lassen sich Parameter ändern. Vor dem Abschalten der Simulation die unten genannten Ausfallfälle prüfen. Der Automatikschalter bleibt nach einem Neustart in seiner letzten Stellung. Ausschalten verwirft ausstehende Aktionen. Ein bereits ausgelöster Motorlauf wird dadurch nicht gestoppt.

Die Integration setzt einen für den Betrieb geeigneten Torantrieb mit eigenständigen Schutzeinrichtungen voraus. Lichtschranke, Hinderniserkennung und manuelle Bedienung müssen unabhängig funktionieren. Frigate und GPS sind zusätzliche Entscheidungshilfen.

## Wie die Entscheidung fällt

- Alle 10 Sekunden prüft die Integration die HA-Zustände. Nach Start, Reaktivierung oder Datenverlust legt die erste eindeutige Position nur den Ausgangszustand fest. Eine geparkte Position löst keine wiederholten Befehle aus.
- Jeder Tracker braucht `latitude`, `longitude` und `gps_accuracy` in Metern. HA muss seinen Zustand innerhalb der letzten 60 Sekunden aktualisiert haben. Das ist kein Nachweis für das Alter des GPS-Fixes beim Anbieter. Schlafende oder selten aktualisierte Tracker können die gesamte Automatik dieses Tors aussetzen.
- Innen gilt Distanz plus Genauigkeitsradius ≤ Öffnungsradius (Standard 30 m). Außen gilt Distanz minus Genauigkeitsradius > Schließradius (Standard Öffnungsradius plus 10 m). Dazwischen bleibt die bisherige Zone erhalten. Die Genauigkeit muss kleiner als der Innenradius sein.
- Nach dem Wechsel ist eine weitere HA-Aktualisierung auf derselben Seite erforderlich. Standardverzögerung 5 s bei Ankunft und 10 s bei Abfahrt. Auch bei 0 s bleibt die Bestätigung erforderlich. Der optionale Bewegungsfilter verlangt beim Wechsel `speed > 1` in der Einheit der Quelle.
- Öffnen erfordert ein geschlossenes Tor. Das optionale Zeitfenster gilt auch über Mitternacht. Bei konfiguriertem Kennzeichen muss der Sensor seit dem Start innerhalb der letzten 30 s auf einen erlaubten Wert gewechselt haben. Eine Meldung wird nur einmal genutzt. Ein Kennzeichen allein öffnet nie.
- Schließen erfordert ein offenes Tor, alle Fahrzeuge eindeutig außerhalb und mindestens einen Blockiersensor oder Erkennungsdienst. Alle konfigurierten Prüfungen müssen freigeben. Die alte Einstellung `require_all_clear` entfällt. Änderungen am Tor während der Wartezeit und fehlgeschlagene Prüfungen verwerfen den Versuch. Es gibt keinen automatischen Wiederholungsversuch.
- Distanz und Richtung beziehen sich auf das nächste Fahrzeug. „Near Garage“ zeigt den gemeinsamen Zustand und das Attribut `reason`. Beispiele sind `baseline` (Ausgangslage), `awaiting_confirmation`, `invalid_or_stale_gps`, `sensor_blocked_or_unknown` und `camera_blocked_or_unknown`. `requested_open` und `requested_close` bestätigen den Dienstaufruf. Die tatsächliche Bewegung lässt sich am Cover prüfen.

## Kamera, Frigate und Benachrichtigungen

Als Blockiersensor eignet sich ein gemeinsamer Binärsensor für Fahrzeuge, Personen und Tiere im Torbereich. Nur `off` gibt frei. Der Sensor muss bei Ausfall seiner Quellen ebenfalls ausfallen oder blockieren. Ein fälschlich stehen gebliebenes `off` erkennt die Integration nicht.

Ein optionaler externer Dienst erhält vor einem Schließversuch ein Kamerabild als Multipart-Feld `image`. Nur einen vertrauenswürdigen Dienst verwenden. Erwartet wird HTTP 200 mit z. B. `{"vehicle_detected": false, "confidence": 0.0}`. Der Zahlenwert von 0 bis 1 bezeichnet den Fahrzeugverdacht. Erkennung, unsicherer Bereich, überschrittener oder erreichter Grenzwert, Timeout und ungültige Antworten verhindern das Schließen.

- Bilder liegen unter `/config/tesla_garage_geo/snapshots/` und `/config/tesla_garage_geo/training/`. Keine automatische Löschung. Alte Aufnahmen unter `/config/www/` bleiben beim Update unverändert.
- Active Learning speichert bei aktiviertem Erkennungsdienst das tatsächlich analysierte unsichere Bild. Manuelle Aufnahmen über `tesla_garage_geo.save_training_image` brauchen bei mehreren Toren das Feld `cover`.
- Optional den Dienstnamen z. B. `mobile_app_mein_handy` angeben. Nach dem Torbefehl erhält dieser Dienst eine Nachricht mit Kamera-Proxy-Link, sofern eine Kamera konfiguriert ist. Bildanzeige hängt vom Client und dessen HA-Zugriff ab.

Weitere Hinweise zu [Frigate](FRIGATE_EXAMPLE.md), [Training](TRAINING.md) und [Coral](CORAL_OPTIMIZATION.md).

## Tests

In einer isolierten Python-3.14-Umgebung mit Home Assistant 2026.12.0 und pytest `python -m pytest -q` ausführen. Die Tests verwenden simulierte Geräte und eine lokale HA-Zustandsverwaltung. Für den Feldtest zusätzlich GPS-Ausfall, Frigate-Ausfall, manuelle Bedienung, Neustart und gleichzeitige Fahrten im Simulationsmodus prüfen.

## Unterstützung

Die Integration ist und bleibt kostenlos und Open Source. Wenn sie dir den Weg zum Garagentor erspart, freue ich mich über einen Stern, einen Fehlerbericht oder einen Kaffee.

- ⭐ Stern auf GitHub geben
- 🐛 [Fehler melden](https://github.com/Xerolux/tesla-garage-geo/issues)
- ☕ Sponsor werden auf [GitHub Sponsors](https://github.com/sponsors/Xerolux), [Patreon](https://www.patreon.com/c/Xerolux), [Ko-fi](https://ko-fi.com/xerolux), [Buy Me a Coffee](https://www.buymeacoffee.com/xerolux) oder [PayPal](https://paypal.me/xerolux)
- 🚗 Du kaufst einen Tesla? Nutze meinen [Empfehlungslink](https://ts.la/sebastian564489)

## Lizenz

[MIT](LICENSE) © Xerolux
