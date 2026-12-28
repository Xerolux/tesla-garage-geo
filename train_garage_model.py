#!/usr/bin/env python3
"""
Ultralytics YOLO Training Script for Tesla Garage Geo / Frigate + Coral

Usage:
    python train_garage_model.py --data data.yaml --epochs 100 --imgsz 320

After training it exports to TFLite INT8 (ready for Edge TPU compiler).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ultralytics import YOLO


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train YOLO model for garage vehicle detection")
    parser.add_argument("--data", type=str, required=True, help="Path to data.yaml")
    parser.add_argument("--model", type=str, default="yolo11n.pt", help="Base model (yolo11n.pt, yolov8n.pt, yolov9s.pt)")
    parser.add_argument("--epochs", type=int, default=100, help="Number of training epochs")
    parser.add_argument("--imgsz", type=int, default=320, help="Image size (320 recommended for Coral)")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    parser.add_argument("--name", type=str, default="garage_vehicle", help="Run name")
    parser.add_argument("--device", type=str, default="", help="Device ('' = auto, '0' = GPU 0, 'cpu')")
    parser.add_argument("--export-tflite", action="store_true", help="Export best model to TFLite INT8 after training")
    return parser.parse_args()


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
        # Helpful for small datasets / home automation
        patience=20,
        save=True,
        save_period=10,
        plots=True,
    )

    best_weights = Path(results.save_dir) / "weights" / "best.pt"
    print(f"\nTraining finished.")
    print(f"Best weights: {best_weights}")

    if args.export_tflite:
        print("\nExporting to TFLite INT8 (for Coral)...")
        export_model = YOLO(str(best_weights))
        export_model.export(
            format="tflite",
            imgsz=args.imgsz,
            int8=True,
            data=str(data_path),
        )
        print("TFLite export done. Run the Edge TPU compiler next:")
        print("  edgetpu_compiler best_int8.tflite -o .")


if __name__ == "__main__":
    main()
