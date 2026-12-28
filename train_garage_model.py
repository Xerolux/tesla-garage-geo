#!/usr/bin/env python3
"""
Ultralytics YOLO Training Script for Tesla Garage Geo / Frigate + Coral

Usage:
    python train_garage_model.py --data data.yaml --epochs 100 --imgsz 320 --export-tflite

Optimized TFLite INT8 export for Google Coral Edge TPU.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ultralytics import YOLO


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train YOLO model for garage vehicle detection")
    parser.add_argument("--data", type=str, required=True, help="Path to data.yaml")
    parser.add_argument("--model", type=str, default="yolo11n.pt", help="Base model")
    parser.add_argument("--epochs", type=int, default=100, help="Number of training epochs")
    parser.add_argument("--imgsz", type=int, default=320, help="Image size (320 recommended for Coral)")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    parser.add_argument("--name", type=str, default="garage_vehicle", help="Run name")
    parser.add_argument("--device", type=str, default="", help="Device ('' = auto)")
    parser.add_argument("--export-tflite", action="store_true", help="Export best model to TFLite INT8")
    parser.add_argument("--calibration-images", type=int, default=100, help="Number of images for INT8 calibration")
    return parser.parse_args()


def export_for_coral(weights_path: Path, data_yaml: Path, imgsz: int, calibration_images: int) -> None:
    """Export model optimized for Coral Edge TPU."""
    print("\n=== Coral-optimized TFLite INT8 Export ===")
    model = YOLO(str(weights_path))

    # INT8 quantization with representative dataset from data.yaml
    export_path = model.export(
        format="tflite",
        imgsz=imgsz,
        int8=True,
        data=str(data_yaml),
        nms=False,          # NMS stays on CPU (better for Edge TPU)
        simplify=True,
        half=False,         # INT8 preferred over FP16 for Coral
    )

    print(f"TFLite model exported: {export_path}")
    print("\nNext steps for Coral:")
    print("  1. edgetpu_compiler <exported_model>_int8.tflite -o .")
    print("  2. Copy *_edgetpu.tflite into Frigate models folder")
    print("  3. Set model_type: yolo-generic and width/height: 320 in Frigate config")
    print("\nTips:")
    print("  - ReLU6 activation improves quantization (consider model YAML modification)")
    print("  - Keep class count low (only 'vehicle') for better Coral performance")
    print("  - Test inference time in Frigate after compilation")


def main() -> None:
    args = parse_args()

    data_path = Path(args.data)
    if not data_path.exists():
        raise FileNotFoundError(f"data.yaml not found: {data_path}")

    print(f"Loading base model: {args.model}")
    model = YOLO(args.model)

    print(f"Starting training for {args.epochs} epochs at {args.imgsz}px ...")
    results = model.train(
        data=str(data_path),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        name=args.name,
        device=args.device or None,
        exist_ok=True,
        pretrained=True,
        optimizer="auto",
        verbose=True,
        patience=20,
        save=True,
        save_period=10,
        plots=True,
    )

    best_weights = Path(results.save_dir) / "weights" / "best.pt"
    print(f"\nTraining finished.")
    print(f"Best weights: {best_weights}")

    if args.export_tflite:
        export_for_coral(
            weights_path=best_weights,
            data_yaml=data_path,
            imgsz=args.imgsz,
            calibration_images=args.calibration_images,
        )


if __name__ == "__main__":
    main()
