# Tesla Garage Geo

HACS Custom Integration für automatisches Öffnen und Schließen des Garagentors basierend auf der GPS-Position des Tesla (TeslaLogger, Tessie oder generischer Device Tracker).

**Empfohlener Detection-Weg: Frigate + Google Coral**

## Dokumentation

- [FRIGATE_EXAMPLE.md](FRIGATE_EXAMPLE.md) – Komplettes Beispiel: Bilder sammeln → trainieren → Coral → Frigate → Integration
- [CORAL_OPTIMIZATION.md](CORAL_OPTIMIZATION.md) – Coral TPU Optimierung im Detail
- [TRAINING.md](TRAINING.md) – Allgemeine Trainingsanleitung (alle Varianten)

## Features

- Auswahl der GPS-Quelle (TeslaLogger / Tessie / Device Tracker)
- Auswahl des Cover-Entities (Garagentor)
- Konfigurierbarer Radius mit Hysterese (Open-/Close-Radius)
- Separate Zeitverzögerungen für Ankunft und Abfahrt
- Optionale Zeitfenster
- Optional: nur wenn das Auto sich bewegt
- Enable/Disable-Schalter
- Binary Sensor „Near Garage“ mit Distanz- und Status-Attributen
- **Kamera-Snapshots** vor dem Schließen
- **Blockier-Sensor** (ideal für Frigate Vehicle-Detection)
- **Externer Detection-Endpoint** (eigenes YOLO o. ä.)
- **Active Learning**: unsichere Erkennungen werden automatisch als Trainingsbilder gespeichert
- **Kennzeichen-Unterstützung** als zusätzlicher Öffnungs-Trigger
- Service zum manuellen Speichern von Trainingsbildern

## Frigate + Google Coral (empfohlen)

Siehe [FRIGATE_EXAMPLE.md](FRIGATE_EXAMPLE.md) für den vollständigen Ablauf.

Kurzversion:
1. Bilder mit dem Service `tesla_garage_geo.save_training_image` sammeln
2. Modell trainieren (320×320, ReLU6 für Coral)
3. Für Edge TPU kompilieren
4. In Frigate einbinden
5. Frigate-Binary-Sensor als Blockier-Sensor in der Integration wählen

## Installation

1. HACS → Integrationen → Custom Repositories → diese Repo-URL hinzufügen (Category: Integration)
2. Installieren und Home Assistant neu starten
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → „Tesla Garage Geo“

## Konfiguration

Im Config-Flow:

- GPS-Entity
- Cover-Entity
- Home-Koordinaten (oder Zone Home)
- Radius, Delays, Zeitfenster
- Optional: Kamera
- Optional: Blockier-Sensor (Frigate)
- Optional: Detection-Endpoint + Schwellen
- Optional: Active Learning aktivieren + Unsicher-Bereich
- Optional: Kennzeichen-Entity + erlaubte Kennzeichen

## Hinweise

- Distanzberechnung per Haversine.
- Snapshot-Pfad: `/config/www/tesla_garage_geo/`
- Training-Bilder: `/config/tesla_garage_geo/training/`

## Roadmap

- Echte Bild-Upload-Optimierungen
- Weitere Öffnungs-Trigger
- Translations (de/en)
- Automatische Modell-Update-Hinweise

Feedback und PRs willkommen!
