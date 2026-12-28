# Komplettes Beispiel: Frigate + Coral + Tesla Garage Geo

Dieses Beispiel zeigt den gesamten Ablauf von der Bildersammlung über das Training bis zum Einspielen in Frigate und der Anbindung an die Tesla-Garage-Geo-Integration.

## 1. Voraussetzungen

- Home Assistant mit Frigate-Addon
- Google Coral (USB oder M.2) an Frigate angebunden
- Tesla-Garage-Geo-Integration installiert
- Kamera, die die Einfahrt/Garage sieht

## 2. Bilder mit der Integration sammeln

In der Tesla-Garage-Geo-Integration:

1. Kamera-Entity auswählen
2. Active Learning aktivieren (optional)
3. Manuell Bilder speichern:

```yaml
service: tesla_garage_geo.save_training_image
data:
  label: vehicle_present
```

oder

```yaml
service: tesla_garage_geo.save_training_image
data:
  label: clear
```

Bilder landen unter:
```
/config/tesla_garage_geo/training/
```

## 3. Dataset vorbereiten (Roboflow oder lokal)

### Option A: Roboflow (einfach)

1. Bilder hochladen
2. Labeln (Bounding Boxes um Fahrzeuge)
3. Dataset als YOLOv8 / YOLO11 exportieren
4. `data.yaml` merken

### Option B: Lokal (YOLO-Format)

```
dataset/
├── images/
│   ├── train/
│   └── val/
├── labels/
│   ├── train/
│   └── val/
└── data.yaml
```

Beispiel `data.yaml`:

```yaml
path: /path/to/dataset
train: images/train
val: images/val

names:
  0: vehicle
```

## 4. Modell trainieren (mit ReLU6-Vorbereitung für Coral)

```bash
pip install ultralytics
```

```python
from ultralytics import YOLO

model = YOLO("yolo11n.pt")  # oder yolov8n.pt / yolov9s.pt

results = model.train(
    data="data.yaml",
    epochs=100,
    imgsz=320,          # wichtig für Coral
    batch=16,
    name="garage_coral"
)
```

## 5. Für Coral exportieren und kompilieren

```python
from ultralytics import YOLO

model = YOLO("runs/detect/garage_coral/weights/best.pt")

# TFLite INT8 Export
model.export(
    format="tflite",
    imgsz=320,
    int8=True,
    data="data.yaml"
)
```

Danach mit dem Edge TPU Compiler:

```bash
edgetpu_compiler best_int8.tflite -o .
```

Du erhältst eine Datei wie `best_int8_edgetpu.tflite`.

## 6. Modell in Frigate einspielen

1. Datei nach `/config/frigate/models/` (oder deinen Model-Pfad) kopieren
2. Labelmap anlegen (z. B. `labels.txt`):

```
vehicle
```

3. Frigate `config.yml` anpassen:

```yaml
detectors:
  coral:
    type: edgetpu
    device: usb

model:
  model_type: yolo-generic
  width: 320
  height: 320
  path: /config/models/best_int8_edgetpu.tflite
  labelmap_path: /config/models/labels.txt

cameras:
  driveway:
    ffmpeg:
      inputs:
        - path: rtsp://...
          roles:
            - detect
    objects:
      track:
        - vehicle
    zones:
      garage_zone:
        coordinates: 0,0,1,0,1,1,0,1
        objects:
          - vehicle
```

4. Frigate neu starten.

## 7. Anbindung an Tesla Garage Geo

In der Integration:

- **Blockier-Sensor**: den Frigate-Sensor wählen  
  (z. B. `binary_sensor.driveway_vehicle` oder `binary_sensor.garage_zone_vehicle`)
- Optional Kamera für Snapshots / Active Learning
- GPS-Entity und Cover-Entity wie gewohnt

### Ergebnis

- GPS-Grenzübertritte lösen nach Bestätigung zunächst simulierte Entscheidungen aus
- Frigate (auf Coral) blockiert das Schließen, solange ein Fahrzeug erkannt wird
- Active Learning mit separatem Detection-Endpoint speichert unsichere Fälle für das nächste Training

## 8. Workflow wiederholen

1. Neue unsichere Bilder aus `/config/tesla_garage_geo/training/` labeln
2. Modell nachtrainieren
3. Neu für Coral kompilieren
4. In Frigate austauschen
5. Frigate neu starten

Damit bleibt das Modell über die Zeit an deine Kamera und Lichtverhältnisse angepasst.
