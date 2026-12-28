# Coral TPU Optimierung für Frigate

Google Coral (Edge TPU) ist besonders effizient bei INT8-quantisierten TFLite-Modellen.  
Standard-YOLO-Modelle laufen nicht gut, weil sie SiLU-Aktivierungen und Operationen nutzen, die der Edge TPU nicht effizient abbilden kann.

## Wichtige Erkenntnisse

| Thema | Empfehlung | Grund |
|-------|------------|-------|
| Aktivierung | **ReLU6** statt SiLU | Bessere Quantisierung, kleinere Modelle |
| Auflösung | **320×320** | Guter Kompromiss aus Speed und Accuracy (~6–11 ms) |
| Post-Processing | NMS + Sigmoid auf CPU | Coral kann das nicht effizient |
| Modellgröße | YOLO-s / slim | Weniger Off-Chip-Memory, schnellere Inference |
| Quantisierung | INT8 mit Kalibrierungsbildern | Pflicht für Edge TPU |

## Empfohlene fertige Modelle

Das Projekt [dbro/frigate-detector-edgetpu-yolo9](https://github.com/dbro/frigate-detector-edgetpu-yolo9) liefert speziell optimierte YOLOv9-Modelle für Coral.

**Aktuell empfohlen (v2.x):**
- `yolov9-s-relu6-sl22_320_int8_edgetpu.tflite` (ca. 6–7 ms)
- Bessere Accuracy als das Standard-MobileDet von Frigate

### Installation in Frigate

```yaml
detectors:
  coral:
    type: edgetpu
    device: usb   # oder pci

model:
  model_type: yolo-generic
  width: 320
  height: 320
  path: /config/models/yolov9-s-relu6-sl22_320_int8_edgetpu.tflite
  labelmap_path: /config/models/labels-coco17plus1.txt
```

## Eigenes Modell für Coral optimieren

1. **Training mit ReLU6**  
   Beim Feintuning die Aktivierung auf ReLU6 umstellen (Ultralytics unterstützt das über Model-YAML oder Post-Processing).

2. **Export zu TFLite INT8**

```python
from ultralytics import YOLO

model = YOLO("best.pt")
model.export(
    format="tflite",
    imgsz=320,
    int8=True,
    data="data.yaml",   # für Kalibrierung
)
```

3. **Edge TPU Compiler**

```bash
edgetpu_compiler best_int8.tflite -o .
```

4. In Frigate einbinden (siehe Config oben).

## Active Learning + Coral

Bei aktiviertem Active Learning mit Erkennungsdienst speichert die Integration unsichere Fälle unter

```
/config/tesla_garage_geo/training/
```

Diese Bilder kannst du:
- labeln
- in ein neues YOLO-Modell trainieren (mit ReLU6)
- für Coral quantisieren und in Frigate einsetzen

## Tipps für maximale Coral-Performance

- Nur die benötigten Klassen trainieren (z. B. nur `car` / `vehicle`)
- 320×320 bevorzugen
- Zone in Frigate eng setzen (weniger unnötige Inference)
- Frigate `detect` FPS an die Kamera anpassen (nicht höher als nötig)
- Bei mehreren Kameras: Coral kann mehrere Streams bedienen, solange die Gesamtlast passt

## Grenzen

- Nicht alle YOLO-Operationen laufen nativ auf dem Edge TPU → ein Teil geht auf die CPU.
- Sehr große Modelle (yolo-m/l/x) lohnen sich selten auf Coral.
- Für neue Installationen empfehlen viele inzwischen Hailo oder andere NPUs; dein vorhandener Coral ist aber weiterhin sehr gut nutzbar.

## Weiterführende Links

- [dbro/frigate-detector-edgetpu-yolo9](https://github.com/dbro/frigate-detector-edgetpu-yolo9)
- [Frigate Object Detectors Docs](https://docs.frigate.video/configuration/object_detectors/)
- Ultralytics Edge TPU Export Dokumentation
