# Ultralytics Training für Tesla Garage Geo / Coral

## Voraussetzungen

```bash
pip install ultralytics
```

Optional für Coral-Export:
- Edge TPU Compiler (`edgetpu_compiler`)

## Dataset-Struktur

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
path: /absolute/path/to/dataset
train: images/train
val: images/val

names:
  0: vehicle
```

## Training starten

```bash
python train_garage_model.py \
  --data /path/to/data.yaml \
  --model yolo11n.pt \
  --epochs 100 \
  --imgsz 320 \
  --batch 16 \
  --name garage_coral \
  --export-tflite
```

## Nach dem Training

1. Beste Gewichte liegen unter `runs/detect/garage_coral/weights/best.pt`
2. Bei `--export-tflite` entsteht eine `*_int8.tflite`
3. Für Coral kompilieren:

```bash
edgetpu_compiler best_int8.tflite -o .
```

4. Die `*_edgetpu.tflite` in Frigate einbinden (siehe `FRIGATE_EXAMPLE.md`)

## Tipps

- 320×320 ist der empfohlene Kompromiss für Coral
- Für bessere Coral-Kompatibilität später ReLU6-Aktivierung erwägen
- Mit Active-Learning-Bildern aus `/config/tesla_garage_geo/training/` nachtrainieren
- Starte mit einem kleinen Modell (`yolo11n` / `yolov8n`) und erhöhe nur bei Bedarf
