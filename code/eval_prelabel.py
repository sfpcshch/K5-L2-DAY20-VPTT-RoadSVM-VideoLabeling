#!/usr/bin/env python3
"""Evaluate Task 2 Pre-label XML against human-refined XML track-by-track:
Classifies each track as:
  - Keep (giữ): matched track with mean IoU >= 0.85 (or mean polyline dist <= 5px) and identical attributes
  - Edit (sửa): matched track needing geometry adjustment or attribute correction
  - Delete (xoá): pre-label track with no matching human track (false positive)
  - Missed (bỏ sót): human track with no matching pre-label track (false negative)
Also counts pre-edit within-file ID switches.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from compute_iaa import (
    box_iou,
    count_within_file_id_switches,
    polygon_iou,
    polyline_mean_dist,
)
from cvat_xml import Track, read_cvat_xml


def track_similarity(tr_pre: Track, tr_gt: Track, w: int, h: int) -> tuple[bool, float, bool]:
    """Return (matched, avg_geom_score, attrs_equal).
    avg_geom_score: IoU in [0,1] for box/polygon, or max(0, 1 - dist/30) for polyline.
    """
    if tr_pre.label != tr_gt.label:
        return False, 0.0, False
    m_pre = tr_pre.active_shapes()
    m_gt = tr_gt.active_shapes()
    common = sorted(set(m_pre.keys()) & set(m_gt.keys()))
    if not common:
        return False, 0.0, False

    scores = []
    dists = []
    attr_equal = True
    for f in common:
        s1, s2 = m_pre[f], m_gt[f]
        if s1.attributes != s2.attributes:
            attr_equal = False
        if s1.shape_type == "box":
            scores.append(box_iou(s1.coords, s2.coords))  # type: ignore[arg-type]
        elif s1.shape_type == "polygon":
            scores.append(polygon_iou(s1.coords, s2.coords, w=w, h=h))  # type: ignore[arg-type]
        else:
            d = polyline_mean_dist(s1.coords, s2.coords)  # type: ignore[arg-type]
            dists.append(d)
            scores.append(max(0.0, 1.0 - d / 30.0))

    avg_score = sum(scores) / len(scores)
    if tr_pre.label in ("lane", "road_curb"):
        avg_dist = sum(dists) / len(dists)
        matched = avg_dist <= 22.0
        strict_geom = avg_dist <= 5.0 and len(common) == len(m_gt)
    else:
        matched = avg_score >= 0.35
        strict_geom = avg_score >= 0.85 and len(common) == len(m_gt)
    return matched, avg_score, (strict_geom and attr_equal)


def evaluate_prelabel(pre_xml: Path, gt_xml: Path) -> dict:
    pre = read_cvat_xml(pre_xml)
    gt = read_cvat_xml(gt_xml)

    candidates = []
    for i, tp in enumerate(pre.tracks):
        for j, tg in enumerate(gt.tracks):
            ok, sc, exact = track_similarity(tp, tg, gt.width, gt.height)
            if ok:
                candidates.append((sc, i, j, exact))
    candidates.sort(key=lambda x: x[0], reverse=True)

    used_p, used_g = set(), set()
    keep_list, edit_list = [], []
    for sc, i, j, exact in candidates:
        if i in used_p or j in used_g:
            continue
        used_p.add(i)
        used_g.add(j)
        tp, tg = pre.tracks[i], gt.tracks[j]
        entry = {
            "pre_id": tp.track_id,
            "gt_id": tg.track_id,
            "label": tp.label,
            "score": round(sc, 3),
        }
        if exact:
            keep_list.append(entry)
        else:
            edit_list.append(entry)

    delete_list = [
        {"pre_id": pre.tracks[i].track_id, "label": pre.tracks[i].label}
        for i in range(len(pre.tracks))
        if i not in used_p
    ]
    missed_list = [
        {"gt_id": gt.tracks[j].track_id, "label": gt.tracks[j].label}
        for j in range(len(gt.tracks))
        if j not in used_g
    ]

    id_sw = count_within_file_id_switches(pre)
    total_pre = len(pre.tracks)
    return {
        "clip": gt_xml.stem,
        "pre_tracks": total_pre,
        "gt_tracks": len(gt.tracks),
        "keep_count": len(keep_list),
        "edit_count": len(edit_list),
        "delete_count": len(delete_list),
        "missed_count": len(missed_list),
        "keep_rate_of_pre": round(len(keep_list) / max(1, total_pre), 4),
        "edit_rate_of_pre": round(len(edit_list) / max(1, total_pre), 4),
        "delete_rate_of_pre": round(len(delete_list) / max(1, total_pre), 4),
        "pre_id_switches": id_sw,
        "keep_tracks": keep_list,
        "edit_tracks": edit_list,
        "delete_tracks": delete_list,
        "missed_tracks": missed_list,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-json", type=Path)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    ex = root / "cvat_export"
    evals = {
        "c03": evaluate_prelabel(ex / "vptt_c03_prelabel.xml", ex / "vptt_c03_ann1.xml"),
        "c01": evaluate_prelabel(ex / "vptt_c01_prelabel.xml", ex / "vptt_c01_team_gold.xml"),
        "c02": evaluate_prelabel(ex / "vptt_c02_prelabel.xml", ex / "vptt_c02_team_gold.xml"),
    }
    txt = json.dumps(evals, ensure_ascii=False, indent=2)
    if args.out_json:
        args.out_json.write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
