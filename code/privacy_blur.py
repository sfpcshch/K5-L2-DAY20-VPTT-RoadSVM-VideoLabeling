#!/usr/bin/env python3
"""QCD-26 Privacy Blur helper:
Uses YOLO26s to detect vehicles (car/motorcycle/bus/truck) and persons,
blurs upper head/face regions of pedestrians/riders and lower license-plate
regions of vehicles, and optionally masks dashcam HUD timestamp/GPS bars.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent


def resolve_default_model() -> str:
    env_path = os.environ.get("YOLO_WEIGHTS", "").strip()
    if env_path and Path(env_path).exists():
        return env_path
    local_weights = ROOT / "models" / "yolo26s.pt"
    if local_weights.exists():
        return str(local_weights)
    return "yolo26s.pt"


DEFAULT_MODEL = resolve_default_model()

# COCO classes: 0=person, 1=bicycle, 2=car, 3=motorcycle, 5=bus, 7=truck
PERSON_CLASSES = {0}
VEHICLE_CLASSES = {2, 3, 5, 7}


def blur_region(img: np.ndarray, x1: int, y1: int, x2: int, y2: int, ksize: int = 51) -> None:
    h, w = img.shape[:2]
    x1 = max(0, min(w - 1, x1))
    y1 = max(0, min(h - 1, y1))
    x2 = max(x1 + 1, min(w, x2))
    y2 = max(y1 + 1, min(h, y2))
    roi = img[y1:y2, x1:x2]
    if roi.size == 0:
        return
    kw = ksize if ksize % 2 == 1 else ksize + 1
    blurred = cv2.GaussianBlur(roi, (kw, kw), 20)
    img[y1:y2, x1:x2] = blurred


def anonymize_image(
    img: np.ndarray,
    model: YOLO,
    mask_hud_bottom: bool = False,
    conf: float = 0.25,
) -> tuple[np.ndarray, dict]:
    out = img.copy()
    h, w = out.shape[:2]
    res = model.predict(out, conf=conf, classes=[0, 1, 2, 3, 5, 7], verbose=False)[0]
    faces_blurred = 0
    plates_blurred = 0

    if res.boxes is not None:
        for box in res.boxes:
            cls_id = int(box.cls[0].item())
            x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]
            bw, bh = x2 - x1, y2 - y1
            if cls_id in PERSON_CLASSES:
                # Upper 40% covers head/face of pedestrian or motorbike rider
                blur_region(out, int(x1), int(y1), int(x2), int(y1 + 0.42 * bh), ksize=45)
                faces_blurred += 1
            elif cls_id in VEHICLE_CLASSES:
                # Middle-to-lower band covers both bumper plates and SUV/hatchback tailgate plates
                px1 = int(x1 + 0.12 * bw)
                px2 = int(x2 - 0.12 * bw)
                py1 = int(y1 + 0.35 * bh)
                py2 = int(y2)
                blur_region(out, px1, py1, px2, py2, ksize=45)
                plates_blurred += 1

    if mask_hud_bottom:
        # Blur bottom-left/bottom strip where dashcam date/time/GPS/speed text sits
        blur_region(out, 0, int(h * 0.90), w, h, ksize=51)
        cv2.putText(
            out,
            "[HUD/GPS MASKED - QCD-26]",
            (20, int(h * 0.96)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (230, 230, 230),
            2,
            cv2.LINE_AA,
        )

    return out, {"faces_blurred": faces_blurred, "plates_blurred": plates_blurred, "hud_masked": mask_hud_bottom}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mask-hud", action="store_true")
    parser.add_argument("--extra-blur", nargs="*", default=[], help="Extra boxes x1,y1,x2,y2")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL)
    args = parser.parse_args()

    model = YOLO(args.model)
    img = cv2.imread(str(args.input))
    if img is None:
        raise FileNotFoundError(args.input)
    out, stats = anonymize_image(img, model, mask_hud_bottom=args.mask_hud)
    for box_s in args.extra_blur:
        x1, y1, x2, y2 = [int(v) for v in box_s.split(",")]
        blur_region(out, x1, y1, x2, y2, ksize=51)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(args.output), out, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(f"Saved {args.output}: {stats} extra={len(args.extra_blur)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
