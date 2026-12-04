#!/usr/bin/env python3
"""Task 2 Pre-labeling pipeline for Vietnamese road video frames:
Combines YOLO26s (COCO classes 9=traffic_light, 11=stop sign) with
SegFormer-B2 Cityscapes semantic segmentation + OpenCV lane-marking extractor
to generate CVAT for video 1.1 pre-label XMLs in cvat_export/vptt_<clip>_prelabel.xml.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import AutoImageProcessor, SegformerForSemanticSegmentation
from ultralytics import YOLO

from cvat_xml import CvatVideoAnnotation, ShapeSample, Track, write_cvat_xml

ROOT = Path(__file__).resolve().parent.parent
FRAMES_DIR = ROOT / "frames"
EXPORT_DIR = ROOT / "cvat_export"


def resolve_yolo_weights() -> str:
    env_path = os.environ.get("YOLO_WEIGHTS", "").strip()
    if env_path and Path(env_path).exists():
        return env_path
    local_weights = ROOT / "models" / "yolo26s.pt"
    if local_weights.exists():
        return str(local_weights)
    return "yolo26s.pt"


YOLO_WEIGHTS = resolve_yolo_weights()
SEG_MODEL = "nvidia/segformer-b2-finetuned-cityscapes-1024-1024"

# Cityscapes label IDs: 0=road, 1=sidewalk, 6=traffic light, 7=traffic sign


def iou_box(a: list[float], b: list[float]) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0:
        return 0.0
    aa = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    ab = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    return inter / max(1e-6, aa + ab - inter)


def extract_road_polygon(road_mask: np.ndarray, w: int, h: int) -> list[tuple[float, float]] | None:
    mask_u8 = (road_mask.astype(np.uint8)) * 255
    mask_u8[int(h * 0.93) :, :] = 0
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    mask_u8 = cv2.morphologyEx(mask_u8, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    largest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(largest) < 12000:
        return None
    eps = 0.010 * cv2.arcLength(largest, True)
    approx = cv2.approxPolyDP(largest, eps, True)
    pts = [(float(p[0][0]), float(p[0][1])) for p in approx]
    return pts if len(pts) >= 4 else None


def extract_curb_polylines(road_mask: np.ndarray, sidewalk_mask: np.ndarray, w: int, h: int) -> list[list[tuple[float, float]]]:
    """Extract left/right curb polylines where road meets sidewalk (or road edges)."""
    rm = road_mask.astype(np.uint8)
    sm = sidewalk_mask.astype(np.uint8)
    border = cv2.dilate(rm, np.ones((7, 7), np.uint8)) & cv2.dilate(sm, np.ones((7, 7), np.uint8))
    if border.sum() < 250:
        border = cv2.morphologyEx(rm, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8))
    border[: int(h * 0.44), :] = 0
    border[int(h * 0.92) :, :] = 0

    num, labels, stats, _ = cv2.connectedComponentsWithStats(border)
    out = []
    for cid in range(1, num):
        area = stats[cid, cv2.CC_STAT_AREA]
        bh = stats[cid, cv2.CC_STAT_HEIGHT]
        if area < 200 or bh < 50:
            continue
        ys, xs = np.where(labels == cid)
        y_bins = np.linspace(float(ys.max()), float(ys.min()), 6)
        poly = []
        for yb in y_bins:
            sel = xs[np.abs(ys - yb) <= 12]
            if len(sel) > 0:
                poly.append((float(np.median(sel)), float(yb)))
        if len(poly) >= 3:
            out.append((poly, area))
    out.sort(key=lambda x: x[1], reverse=True)
    return [p for p, _ in out[:2]]


def extract_lane_polylines(img_bgr: np.ndarray, road_mask: np.ndarray, w: int, h: int) -> list[tuple[list[tuple[float, float]], str, str]]:
    """Detect bright white/yellow lane paint strips inside predicted road mask."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    # White markings: low S, high V; Yellow markings: H 15-35, S>=50, V>=110
    white_m = (hsv[:, :, 1] < 65) & (hsv[:, :, 2] > 175)
    yellow_m = (hsv[:, :, 0] >= 14) & (hsv[:, :, 0] <= 36) & (hsv[:, :, 1] >= 55) & (hsv[:, :, 2] >= 115)
    paint = ((white_m | yellow_m) & road_mask).astype(np.uint8)
    paint[: int(h * 0.48), :] = 0
    paint[int(h * 0.91) :, :] = 0
    paint = cv2.morphologyEx(paint, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))

    num, labels, stats, _ = cv2.connectedComponentsWithStats(paint)
    candidates = []
    for cid in range(1, num):
        area = stats[cid, cv2.CC_STAT_AREA]
        bw = stats[cid, cv2.CC_STAT_WIDTH]
        bh = stats[cid, cv2.CC_STAT_HEIGHT]
        if area < 220 or bh < 45 or bw > w * 0.35:
            continue
        ys, xs = np.where(labels == cid)
        y_bins = np.linspace(float(ys.max()), float(ys.min()), 6)
        pts = []
        for yb in y_bins:
            sel = xs[np.abs(ys - yb) <= 10]
            if len(sel) > 0:
                pts.append((float(np.median(sel)), float(yb)))
        if len(pts) >= 3:
            x_bot = pts[0][0]
            pos = "L1" if x_bot < w * 0.48 else ("R1" if x_bot < w * 0.85 else "R2")
            y_frac = float(yellow_m[labels == cid].mean())
            color = "yellow" if y_frac > 0.35 else "white"
            candidates.append((pts, pos, color, area))
    candidates.sort(key=lambda x: x[3], reverse=True)
    return [(pts, pos, color) for pts, pos, color, _ in candidates[:3]]


def extract_seg_boxes(mask: np.ndarray, min_h: int = 12, min_w: int = 10) -> list[list[float]]:
    num, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    boxes = []
    for cid in range(1, num):
        x = float(stats[cid, cv2.CC_STAT_LEFT])
        y = float(stats[cid, cv2.CC_STAT_TOP])
        bw = float(stats[cid, cv2.CC_STAT_WIDTH])
        bh = float(stats[cid, cv2.CC_STAT_HEIGHT])
        area = int(stats[cid, cv2.CC_STAT_AREA])
        if bh >= min_h and bw >= min_w and area >= 100 and bw < 350 and bh < 300:
            boxes.append([x, y, x + bw, y + bh])
    return boxes


def run_on_clip(
    clip_id: str,
    processor: AutoImageProcessor,
    seg_model: SegformerForSemanticSegmentation,
    device: str,
) -> tuple[Path, dict]:
    frames = sorted((FRAMES_DIR / clip_id).glob(f"vptt_{clip_id}_*.jpg"))
    if len(frames) != 20:
        raise RuntimeError(f"Expected 20 frames for {clip_id}, found {len(frames)}")

    # 1. YOLO26s + ByteTrack on COCO traffic_light (9) & stop sign (11)
    yolo_tracks: dict[int, tuple[str, list[ShapeSample]]] = {}
    yolo_model = YOLO(YOLO_WEIGHTS)
    for f_idx, fp in enumerate(frames):
        res = yolo_model.track(
            str(fp),
            persist=True,
            tracker="bytetrack.yaml",
            classes=[9, 11],
            conf=0.20,
            verbose=False,
        )[0]
        if res.boxes is not None and res.boxes.id is not None:
            for box, tid_t, cls_t in zip(res.boxes.xyxy, res.boxes.id, res.boxes.cls):
                tid = int(tid_t.item())
                cls_id = int(cls_t.item())
                label = "traffic_light" if cls_id == 9 else "traffic_sign"
                x1, y1, x2, y2 = [float(v) for v in box.tolist()]
                if (y2 - y1) < 8:
                    continue
                attrs = (
                    {"color": "unknown", "type": "vehicle", "facing": "front"}
                    if label == "traffic_light"
                    else {"group": "other", "facing": "front"}
                )
                sample = ShapeSample(
                    frame=f_idx,
                    shape_type="box",
                    coords=[x1, y1, x2, y2],
                    outside=0,
                    occluded=0,
                    keyframe=1,
                    attributes=attrs,
                )
                if tid not in yolo_tracks:
                    yolo_tracks[tid] = (label, [])
                yolo_tracks[tid][1].append(sample)

    # 2. SegFormer-B2 Cityscapes
    drivable_samples: list[ShapeSample] = []
    curb_tracks: list[list[ShapeSample]] = []
    lane_tracks: list[tuple[str, list[ShapeSample]]] = []
    seg_sign_tracks: list[list[ShapeSample]] = []

    for f_idx, fp in enumerate(frames):
        img_bgr = cv2.imread(str(fp))
        h, w = img_bgr.shape[:2]
        pil_img = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
        inputs = processor(images=pil_img, return_tensors="pt")
        if device == "cuda":
            inputs = {k: v.to(device) for k, v in inputs.items()}
        with torch.inference_mode():
            if device == "cuda":
                with torch.amp.autocast("cuda"):
                    logits = seg_model(**inputs).logits
            else:
                logits = seg_model(**inputs).logits
        up = F.interpolate(logits.float(), size=(h, w), mode="bilinear", align_corners=False)
        pred = up.argmax(dim=1)[0].cpu().numpy()

        road_mask = pred == 0
        sidewalk_mask = pred == 1
        sign_mask = pred == 7

        poly = extract_road_polygon(road_mask, w, h)
        if poly is not None:
            drivable_samples.append(
                ShapeSample(
                    frame=f_idx,
                    shape_type="polygon",
                    coords=poly,
                    outside=0,
                    occluded=0,
                    keyframe=1,
                    attributes={"area_type": "direct"},
                )
            )

        for c_pts in extract_curb_polylines(road_mask, sidewalk_mask, w, h):
            placed = False
            for tr_s in curb_tracks:
                if tr_s[-1].frame >= f_idx - 2:
                    prev_x = tr_s[-1].coords[0][0]  # type: ignore[index]
                    if abs(prev_x - c_pts[0][0]) < 140:
                        tr_s.append(ShapeSample(f_idx, "polyline", c_pts, keyframe=1))
                        placed = True
                        break
            if not placed:
                curb_tracks.append([ShapeSample(f_idx, "polyline", c_pts, keyframe=1)])

        for l_pts, pos, l_color in extract_lane_polylines(img_bgr, road_mask, w, h):
            placed = False
            for t_pos, tr_s in lane_tracks:
                if tr_s[-1].frame >= f_idx - 2 and t_pos == pos:
                    prev_x = tr_s[-1].coords[0][0]  # type: ignore[index]
                    if abs(prev_x - l_pts[0][0]) < 140:
                        tr_s.append(
                            ShapeSample(
                                f_idx,
                                "polyline",
                                l_pts,
                                keyframe=1,
                                attributes={"position": pos, "style": "dashed", "color": l_color, "kind": "single"},
                            )
                        )
                        placed = True
                        break
            if not placed:
                lane_tracks.append(
                    (
                        pos,
                        [
                            ShapeSample(
                                f_idx,
                                "polyline",
                                l_pts,
                                keyframe=1,
                                attributes={"position": pos, "style": "dashed", "color": l_color, "kind": "single"},
                            )
                        ],
                    )
                )

        for sbox in extract_seg_boxes(sign_mask):
            placed = False
            for tr_s in seg_sign_tracks:
                if tr_s[-1].frame >= f_idx - 2 and iou_box(tr_s[-1].coords, sbox) >= 0.25:  # type: ignore[arg-type]
                    tr_s.append(
                        ShapeSample(
                            f_idx,
                            "box",
                            sbox,
                            keyframe=1,
                            attributes={"group": "other", "facing": "front"},
                        )
                    )
                    placed = True
                    break
            if not placed:
                seg_sign_tracks.append(
                    [
                        ShapeSample(
                            f_idx,
                            "box",
                            sbox,
                            keyframe=1,
                            attributes={"group": "other", "facing": "front"},
                        )
                    ]
                )

    tracks: list[Track] = []
    next_id = 1
    if drivable_samples:
        tracks.append(Track(next_id, "drivable", source="auto", shapes=drivable_samples))
        next_id += 1
    for _, l_samples in lane_tracks:
        if len(l_samples) >= 2:
            tracks.append(Track(next_id, "lane", source="auto", shapes=l_samples))
            next_id += 1
    for c_samples in curb_tracks:
        if len(c_samples) >= 2:
            tracks.append(Track(next_id, "road_curb", source="auto", shapes=c_samples))
            next_id += 1
    for _, (lbl, shs) in sorted(yolo_tracks.items()):
        if len(shs) >= 2:
            tracks.append(Track(next_id, lbl, source="auto", shapes=shs))
            next_id += 1
    for s_samples in seg_sign_tracks:
        if len(s_samples) >= 3:
            tracks.append(Track(next_id, "traffic_sign", source="auto", shapes=s_samples))
            next_id += 1

    out_xml = EXPORT_DIR / f"vptt_{clip_id}_prelabel.xml"
    ann = CvatVideoAnnotation(
        task_name=f"vptt_{clip_id}_prelabel",
        size=20,
        width=w,
        height=h,
        tracks=tracks,
    )
    write_cvat_xml(ann, out_xml)
    stats = {
        "clip_id": clip_id,
        "xml": out_xml.name,
        "total_tracks": len(tracks),
        "by_label": {
            lbl: sum(1 for t in tracks if t.label == lbl)
            for lbl in sorted({t.label for t in tracks})
        },
    }
    return out_xml, stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clips", nargs="+", default=["c01", "c02", "c03"])
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()

    device = "cpu" if args.cpu or not torch.cuda.is_available() else "cuda"
    print(f"Loading SegFormer-B2 Cityscapes on {device}...", flush=True)
    processor = AutoImageProcessor.from_pretrained(SEG_MODEL, local_files_only=True)
    seg_model = SegformerForSemanticSegmentation.from_pretrained(SEG_MODEL, local_files_only=True).to(device)
    seg_model.eval()

    t0 = time.time()
    for cid in args.clips:
        _, st = run_on_clip(cid, processor, seg_model, device)
        print(json.dumps(st, ensure_ascii=False), flush=True)
    print(f"Pre-labeling finished in {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
