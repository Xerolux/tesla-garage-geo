# Ultralytics Training für Tesla Garage Geo / Coral

## Voraussetzungen

```bash
pip install ultralytics
```

Optional für Coral:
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

## Training + optimierter TFLite-Export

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

### Was der optimierte Export macht

- INT8-Quantisierung mit Kalibrierungsbildern aus `data.yaml`
- NMS bleibt auf der CPU (besser für Edge TPU)
- `simplify=True` für weniger unsupported Ops
- Ausgabe bereit für `edgetpu_compiler`

## Nach dem Export

```bash
edgetpu_compiler runs/detect/garage_coral/weights/best_int8.tflite -o .
```

Die entstandene `*_edgetpu.tflite` in Frigate einbinden:

```yaml
model:
  model_type: yolo-generic
  width: 320
  height: 320
  path: /config/models/best_int8_edgetpu.tflite
  labelmap_path: /config/models/labels.txt
```

## Weitere Optimierungen für Coral

| Maßnahme | Wirkung |
|----------|---------|
| Nur 1 Klasse (`vehicle`) | Weniger Post-Processing, schnellere Inference |
| 320×320 | Guter Speed/Accuracy-Kompromiss |
| ReLU6 statt SiLU | Bessere INT8-Quantisierung |
| Enges Zone-Setup in Frigate | Weniger unnötige Detections |
| Gute Kalibrierungsbilder | Stabilere INT8-Genauigkeit |

## Active Learning nutzen

Bilder aus `/config/tesla_garage_geo/training/` in das Dataset aufnehmen und mit dem Skript nachtrainieren.
