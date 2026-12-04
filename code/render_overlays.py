#!/usr/bin/env python3
"""Render CVAT for video 1.1 XML annotations onto frames for visual inspection."""
from __future__ import annotations

import argparse
from pathlib import Path
import cv2
import numpy as np

from cvat_xml import read_cvat_xml

COLORS = {
    "drivable": (60, 200, 80),
    "lane": (0, 230, 255),
    "road_curb": (255, 140, 40),
    "traffic_light": (80, 80, 255),
    "traffic_sign": (255, 70, 220),
}


def render_frame(img_bgr: np.ndarray, ann, frame_idx: int) -> np.ndarray:
    out = img_bgr.copy()
    overlay = img_bgr.copy()
    for tr in ann.tracks:
        for s in tr.shapes:
            if s.frame != frame_idx or s.outside == 1:
                continue
            color = COLORS.get(tr.label, (200, 200, 200))
            if s.shape_type == "polygon":
                pts = np.array([(int(round(x)), int(round(y))) for x, y in s.coords], dtype=np.int32)
                if len(pts) >= 3:
                    cv2.fillPoly(overlay, [pts], color)
                    cv2.polylines(out, [pts], True, color, 2)
            elif s.shape_type == "polyline":
                pts = np.array([(int(round(x)), int(round(y))) for x, y in s.coords], dtype=np.int32)
                if len(pts) >= 2:
                    thick = 3 if s.occluded == 0 else 2
                    cv2.polylines(out, [pts], False, color, thick)
                    tag = f"#{tr.track_id} {tr.label}"
                    if "position" in s.attributes:
                        tag += f"({s.attributes['position']})"
                    if s.occluded:
                        tag += "[occ]"
                    cv2.putText(out, tag, (pts[0][0], max(18, pts[0][1] - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            elif s.shape_type == "box":
                x1, y1, x2, y2 = [int(round(v)) for v in s.coords]
                cv2.rectangle(out, (x1, y1), (x2, y2), color, 2)
                attr_s = s.attributes.get("color") or s.attributes.get("group") or ""
                tag = f"#{tr.track_id}:{attr_s}"
                cv2.putText(out, tag, (x1, max(16, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    out = cv2.addWeighted(overlay, 0.25, out, 0.75, 0)
    cv2.putText(out, f"{ann.task_name} | f{frame_idx+1:02d}", (16, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clip", required=True)
    parser.add_argument("--xml", type=Path, required=True)
    parser.add_argument("--frames", nargs="+", type=int, default=[0, 9, 19])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    ann = read_cvat_xml(args.xml)
    panels = []
    for f_idx in args.frames:
        fp = root / "frames" / args.clip / f"vptt_{args.clip}_{f_idx+1:03d}.jpg"
        img = cv2.imread(str(fp))
        panels.append(render_frame(img, ann, f_idx))
    grid = np.vstack(panels) if len(panels) > 1 else panels[0]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(args.out), grid, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"Saved overlay -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
