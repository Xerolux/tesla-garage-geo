# Training-Anleitung – Tesla Garage Geo Detection

Diese Anleitung beschreibt alle Möglichkeiten, ein Detection-System (Fahrzeug in der Einfahrt / Garage) zu trainieren und mit der Integration zu nutzen.

## 1. Überblick der Varianten

| Variante | Wo trainiert? | Wo läuft Inference? | Selbstlernend? | Aufwand |
|----------|---------------|---------------------|----------------|---------|
| **Frigate + Custom YOLO** | Extern (Roboflow / lokal) | Frigate | Nein (manuell nachtrainieren) | Mittel |
| **Externer HTTP-Endpoint** | Extern | Eigenes Container/Server | Optional | Mittel |
| **HA-intern (einfach)** | – | HA (nur Binary-Sensoren) | Nein | Gering |
| **KI-gestützt (z. B. lokal LLM/Vision)** | – | Externer Vision-Service | Teilweise | Mittel–Hoch |
| **Active Learning** | Kontinuierlich | Beliebig | Ja (mit Review) | Höher |

## 2. Bilder für das Training sammeln

Die Integration bietet den Service `tesla_garage_geo.save_training_image`.

### Manuell in HA aufrufen

```yaml
service: tesla_garage_geo.save_training_image
data:
  label: vehicle_present   # oder clear, partial, night, etc.
```

Bilder landen unter:
```
/config/tesla_garage_geo/training/
```

### Empfohlene Labels

- `vehicle_present` – Auto klar sichtbar
- `clear` – Einfahrt/Garage frei
- `partial` – Auto halb drin / am Rand
- `night` / `rain` – schwierige Bedingungen
- `obstruction` – andere Hindernisse

Sammle 200–500 Bilder unter verschiedenen Bedingungen.

## 3. Extern trainieren (empfohlen)

### Mit Roboflow + Ultralytics YOLO

1. Bilder aus `/config/tesla_garage_geo/training/` nach Roboflow hochladen
2. Labeln (Bounding Boxes)
3. Dataset als YOLOv8 / YOLO11 exportieren
4. Trainieren:

```bash
pip install ultralytics
yolo detect train data=data.yaml model=yolo11n.pt epochs=100 imgsz=640
```

5. Modell exportieren:

```python
from ultralytics import YOLO
model = YOLO("runs/detect/train/weights/best.pt")
model.export(format="onnx")
```

### Inference-Server (Beispiel FastAPI)

```python
from fastapi import FastAPI, File, UploadFile
from ultralytics import YOLO
import io
from PIL import Image

app = FastAPI()
model = YOLO("best.pt")

@app.post("/detect")
async def detect(image: UploadFile = File(...)):
    contents = await image.read()
    img = Image.open(io.BytesIO(contents))
    results = model(img)
    detected = len(results[0].boxes) > 0
    conf = float(results[0].boxes.conf.max()) if detected else 0.0
    return {"vehicle_detected": detected, "confidence": conf}
```

Diesen Endpoint in der Integration als **Detection Endpoint** eintragen.

## 4. Frigate mit Custom Model

1. ONNX/TensorRT-Modell in Frigate konfigurieren
2. Zone + Object `car` / `vehicle` anlegen
3. Den Frigate-Binary-Sensor als **Blockier-Sensor** in der Integration wählen

## 5. Selbstlernend / ohne manuelles Labeln?

Vollständig automatisch ist schwierig und fehleranfällig. Praktische Ansätze:

### A) Active Learning (empfohlen)
- Bei aktiviertem Active Learning mit Erkennungsdienst speichert die Integration bei unsicheren Fällen automatisch ein Bild
- Du labelst nur die schwierigen Fälle nach
- Modell wird periodisch neu trainiert

### B) Vortrainiertes Modell + Feintuning
- Starte mit einem COCO-pretrained YOLO (erkennt schon `car`)
- Sammle nur deine speziellen Fehlfälle
- Feintune mit wenigen Epochen

### C) Vision-KI (lokal oder Cloud)
- Snapshot an ein lokales Vision-Modell (z. B. über Ollama + LLaVA, oder einen kleinen Classifier) schicken
- Weniger genau als dediziertes YOLO, aber kein Labeln nötig
- Kann als zusätzlicher Endpoint genutzt werden

### D) Rein regelbasiert
- Nur Frigate-Standardmodell oder Motion + GPS
- Kein Training nötig

## 6. Kombination in der Integration

Du kannst gleichzeitig nutzen:

- GPS (Haupt-Trigger)
- Frigate Binary-Sensor (Sicherheit)
- Externer HTTP-Endpoint mit eigenem YOLO (Sicherheit)
- Kennzeichen-Entity (zusätzliche Bestätigung bei GPS-Ankunft)
- Alle konfigurierten Prüfungen müssen vor dem Schließen freigeben.

## 7. Nächste Schritte

1. Kamera in der Integration konfigurieren
2. Einige Training-Bilder mit dem Service sammeln
3. Modell trainieren (Roboflow + YOLO oder Frigate)
4. Endpoint oder Frigate-Sensor eintragen
5. Testen und bei Fehlfällen weitere Bilder sammeln

Die Integration ist so gebaut, dass du jederzeit zwischen den Varianten wechseln oder sie kombinieren kannst.
