#!/usr/bin/env python3
"""Inter-Annotator Agreement (IAA) & Team-Gold evaluator for CVAT for video 1.1 XMLs.
Computes per-class F1 (box IoU >= 0.5, polygon raster IoU >= 0.5, polyline dist <= 15px),
mean lane polyline deviation (px), Cohen's kappa on matched attributes,
ID switches (temporal + cross-annotator mapping), and non-physical attribute flicker.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np

from cvat_xml import CvatVideoAnnotation, ShapeSample, Track, read_cvat_xml


def box_iou(b1: list[float], b2: list[float]) -> float:
    x1 = max(b1[0], b2[0])
    y1 = max(b1[1], b2[1])
    x2 = min(b1[2], b2[2])
    y2 = min(b1[3], b2[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0.0:
        return 0.0
    a1 = max(0.0, b1[2] - b1[0]) * max(0.0, b1[3] - b1[1])
    a2 = max(0.0, b2[2] - b2[0]) * max(0.0, b2[3] - b2[1])
    denom = a1 + a2 - inter
    return inter / denom if denom > 0 else 0.0


def polygon_iou(
    p1: list[tuple[float, float]],
    p2: list[tuple[float, float]],
    w: int = 1280,
    h: int = 720,
    scale: float = 0.25,
) -> float:
    sw, sh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    m1 = np.zeros((sh, sw), dtype=np.uint8)
    m2 = np.zeros((sh, sw), dtype=np.uint8)
    pts1 = np.array([(int(round(x * scale)), int(round(y * scale))) for x, y in p1], dtype=np.int32)
    pts2 = np.array([(int(round(x * scale)), int(round(y * scale))) for x, y in p2], dtype=np.int32)
    if len(pts1) >= 3:
        cv2.fillPoly(m1, [pts1], 1)
    if len(pts2) >= 3:
        cv2.fillPoly(m2, [pts2], 1)
    inter = int(np.logical_and(m1, m2).sum())
    union = int(np.logical_or(m1, m2).sum())
    return inter / union if union > 0 else 0.0


def _sample_polyline(pts: list[tuple[float, float]], n_samples: int = 40) -> np.ndarray:
    if len(pts) == 0:
        return np.zeros((0, 2), dtype=np.float64)
    if len(pts) == 1:
        return np.array(pts, dtype=np.float64)
    arr = np.array(pts, dtype=np.float64)
    diffs = np.diff(arr, axis=0)
    seglen = np.hypot(diffs[:, 0], diffs[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seglen)])
    total = cum[-1]
    if total <= 1e-6:
        return np.repeat(arr[:1], n_samples, axis=0)
    ts = np.linspace(0.0, total, n_samples)
    xs = np.interp(ts, cum, arr[:, 0])
    ys = np.interp(ts, cum, arr[:, 1])
    return np.stack([xs, ys], axis=1)


def polyline_mean_dist(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    s1 = _sample_polyline(p1, 40)
    s2 = _sample_polyline(p2, 40)
    if len(s1) == 0 or len(s2) == 0:
        return 1e6
    dmat = np.linalg.norm(s1[:, None, :] - s2[None, :, :], axis=2)
    d12 = dmat.min(axis=1).mean()
    d21 = dmat.min(axis=0).mean()
    return float(0.5 * (d12 + d21))


def shape_similarity(s1: ShapeSample, s2: ShapeSample, w: int, h: int) -> tuple[bool, float, float | None]:
    """Return (is_match, score_for_greedy_sort, optional_pixel_dist)."""
    if s1.shape_type != s2.shape_type:
        return False, 0.0, None
    if s1.shape_type == "box":
        iou = box_iou(s1.coords, s2.coords)  # type: ignore[arg-type]
        return iou >= 0.5, iou, None
    if s1.shape_type == "polygon":
        iou = polygon_iou(s1.coords, s2.coords, w=w, h=h)  # type: ignore[arg-type]
        return iou >= 0.5, iou, None
    if s1.shape_type == "polyline":
        dist = polyline_mean_dist(s1.coords, s2.coords)  # type: ignore[arg-type]
        score = max(0.0, 1.0 - dist / 30.0)
        return dist <= 15.0, score, dist
    return False, 0.0, None


def cohen_kappa(pairs: list[tuple[str, str]]) -> float | None:
    if not pairs:
        return None
    n = len(pairs)
    labels = sorted({a for a, _ in pairs} | {b for _, b in pairs})
    if len(labels) == 1:
        return 1.0
    c_a = Counter(a for a, _ in pairs)
    c_b = Counter(b for _, b in pairs)
    p_o = sum(1 for a, b in pairs if a == b) / n
    p_e = sum((c_a[k] / n) * (c_b[k] / n) for k in labels)
    if abs(1.0 - p_e) < 1e-12:
        return 1.0 if p_o == 1.0 else 0.0
    return (p_o - p_e) / (1.0 - p_e)


def count_within_file_flickers(ann: CvatVideoAnnotation) -> tuple[int, list[dict]]:
    """Count non-physical consecutive attribute transitions per track.
    Rule:
      - Static attributes (traffic_sign.group, facing, lane.style/color/kind/position, drivable.area_type):
        any change between consecutive frames is flicker.
      - Dynamic traffic_light.color: an A -> B -> A oscillation (or >=2 changes in <=4 frames) is flicker;
        a single physical transition (e.g. green -> yellow -> red) is NOT flicker.
    """
    total = 0
    details = []
    for tr in ann.tracks:
        shapes = sorted([s for s in tr.shapes if s.outside == 0], key=lambda x: x.frame)
        if len(shapes) < 2:
            continue
        attr_keys = sorted({k for s in shapes for k in s.attributes.keys()})
        for k in attr_keys:
            seq = [(s.frame, s.attributes.get(k, "")) for s in shapes]
            if tr.label == "traffic_light" and k == "color":
                # Compress consecutive identical values -> run-length
                runs = []
                for f, val in seq:
                    if not runs or runs[-1][0] != val:
                        runs.append([val, f, f])
                    else:
                        runs[-1][2] = f
                # Check for oscillation A -> B -> A or brief 1-2 frame blip surrounded by A
                for i in range(len(runs) - 2):
                    if runs[i][0] == runs[i + 2][0] and runs[i][0] != runs[i + 1][0]:
                        total += 1
                        details.append({
                            "track_id": tr.track_id,
                            "label": tr.label,
                            "attr": k,
                            "frames": f"f{runs[i+1][1]+1:02d}-f{runs[i+1][2]+1:02d}",
                            "pattern": f"{runs[i][0]}->{runs[i+1][0]}->{runs[i+2][0]}",
                        })
            else:
                for i in range(1, len(seq)):
                    if seq[i][1] != seq[i - 1][1]:
                        total += 1
                        details.append({
                            "track_id": tr.track_id,
                            "label": tr.label,
                            "attr": k,
                            "frames": f"f{seq[i-1][0]+1:02d}->f{seq[i][0]+1:02d}",
                            "pattern": f"{seq[i-1][1]}->{seq[i][1]}",
                        })
    return total, details


def count_within_file_id_switches(ann: CvatVideoAnnotation, dist_thresh: float = 25.0) -> int:
    """Detect within-file ID switches where track A ends at frame t and track B of same label
    starts at t+1..t+3 at nearly the exact same location.
    """
    by_label: dict[str, list[Track]] = defaultdict(list)
    for tr in ann.tracks:
        if any(s.outside == 0 for s in tr.shapes):
            by_label[tr.label].append(tr)

    switches = 0
    for label, tracks in by_label.items():
        spans = []
        for tr in tracks:
            act = sorted([s for s in tr.shapes if s.outside == 0], key=lambda s: s.frame)
            if act:
                spans.append((tr, act[0], act[-1]))
        for i in range(len(spans)):
            tr1, _, end1 = spans[i]
            for j in range(len(spans)):
                if i == j:
                    continue
                tr2, start2, _ = spans[j]
                gap = start2.frame - end1.frame
                if 1 <= gap <= 3:
                    if end1.shape_type == "box" and start2.shape_type == "box":
                        b1, b2 = end1.coords, start2.coords  # type: ignore[assignment]
                        cx1, cy1 = 0.5 * (b1[0] + b1[2]), 0.5 * (b1[1] + b1[3])  # type: ignore[operator]
                        cx2, cy2 = 0.5 * (b2[0] + b2[2]), 0.5 * (b2[1] + b2[3])  # type: ignore[operator]
                        if box_iou(b1, b2) >= 0.2 or math.hypot(cx1 - cx2, cy1 - cy2) <= dist_thresh:  # type: ignore[arg-type]
                            switches += 1
                    else:
                        ok, _, _ = shape_similarity(end1, start2, ann.width, ann.height)
                        if ok:
                            switches += 1
    return switches


def evaluate_pair(ann1: CvatVideoAnnotation, ann2: CvatVideoAnnotation) -> dict:
    classes = sorted({t.label for t in ann1.tracks} | {t.label for t in ann2.tracks})
    frames1: dict[int, dict[str, list[tuple[int, ShapeSample]]]] = defaultdict(lambda: defaultdict(list))
    frames2: dict[int, dict[str, list[tuple[int, ShapeSample]]]] = defaultdict(lambda: defaultdict(list))

    for tr in ann1.tracks:
        for s in tr.shapes:
            if s.outside == 0:
                frames1[s.frame][tr.label].append((tr.track_id, s))
    for tr in ann2.tracks:
        for s in tr.shapes:
            if s.outside == 0:
                frames2[s.frame][tr.label].append((tr.track_id, s))

    all_frames = sorted(set(frames1.keys()) | set(frames2.keys()))
    counts = {c: {"tp": 0, "fp": 0, "fn": 0} for c in classes}
    lane_dists: list[float] = []
    curb_dists: list[float] = []
    attr_pairs: dict[str, list[tuple[str, str]]] = defaultdict(list)
    tid_map_history: dict[tuple[str, int], int] = {}
    cross_id_switches = 0

    for f in all_frames:
        for cls in classes:
            list1 = frames1[f].get(cls, [])
            list2 = frames2[f].get(cls, [])
            candidates = []
            for i, (tid1, s1) in enumerate(list1):
                for j, (tid2, s2) in enumerate(list2):
                    ok, score, pdist = shape_similarity(s1, s2, ann1.width, ann1.height)
                    if ok:
                        candidates.append((score, i, j, tid1, tid2, s1, s2, pdist))
            candidates.sort(key=lambda x: x[0], reverse=True)
            used1, used2 = set(), set()
            matched = 0
            for score, i, j, tid1, tid2, s1, s2, pdist in candidates:
                if i in used1 or j in used2:
                    continue
                used1.add(i)
                used2.add(j)
                matched += 1
                if cls == "lane" and pdist is not None:
                    lane_dists.append(pdist)
                elif cls == "road_curb" and pdist is not None:
                    curb_dists.append(pdist)

                # Track cross-annotator ID consistency
                key = (cls, tid1)
                if key in tid_map_history and tid_map_history[key] != tid2:
                    cross_id_switches += 1
                tid_map_history[key] = tid2

                # Collect attribute pairs
                all_attr_keys = sorted(set(s1.attributes.keys()) | set(s2.attributes.keys()))
                for ak in all_attr_keys:
                    v1 = s1.attributes.get(ak, "<missing>")
                    v2 = s2.attributes.get(ak, "<missing>")
                    attr_pairs[f"{cls}.{ak}"].append((v1, v2))

            tp = matched
            fp = len(list1) - matched
            fn = len(list2) - matched
            counts[cls]["tp"] += tp
            counts[cls]["fp"] += fp
            counts[cls]["fn"] += fn

    per_class = {}
    tot_tp = tot_fp = tot_fn = 0
    for cls, d in counts.items():
        tp, fp, fn = d["tp"], d["fp"], d["fn"]
        tot_tp += tp
        tot_fp += fp
        tot_fn += fn
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        per_class[cls] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }

    o_prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    o_rec = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0
    o_f1 = (2 * o_prec * o_rec / (o_prec + o_rec)) if (o_prec + o_rec) > 0 else 0.0

    # Cohen's kappa across all matched attributes (pooled) and per-attribute
    all_pairs_flat = []
    per_attr_kappa = {}
    for ak, plist in sorted(attr_pairs.items()):
        # Prefix with attr name in pooled list so distinct domains don't collide
        all_pairs_flat.extend([(f"{ak}:{a}", f"{ak}:{b}") for a, b in plist])
        per_attr_kappa[ak] = {
            "n": len(plist),
            "agree_pct": round(sum(1 for a, b in plist if a == b) / len(plist), 4),
            "kappa": round(cohen_kappa(plist) or 0.0, 4),
        }

    # Mean unweighted kappa of key semantic attributes + pooled kappa
    pooled_kappa = cohen_kappa(all_pairs_flat)
    semantic_kappas = [v["kappa"] for v in per_attr_kappa.values()]
    mean_attr_kappa = sum(semantic_kappas) / len(semantic_kappas) if semantic_kappas else 1.0

    fl1, fl1_det = count_within_file_flickers(ann1)
    fl2, fl2_det = count_within_file_flickers(ann2)
    sw1 = count_within_file_id_switches(ann1)
    sw2 = count_within_file_id_switches(ann2)

    return {
        "overall": {
            "tp": tot_tp,
            "fp": tot_fp,
            "fn": tot_fn,
            "precision": round(o_prec, 4),
            "recall": round(o_rec, 4),
            "f1": round(o_f1, 4),
            "mean_lane_dev_px": round(sum(lane_dists) / len(lane_dists), 2) if lane_dists else 0.0,
            "mean_curb_dev_px": round(sum(curb_dists) / len(curb_dists), 2) if curb_dists else 0.0,
            "pooled_kappa": round(pooled_kappa or 0.0, 4),
            "mean_attr_kappa": round(mean_attr_kappa, 4),
            "id_switches_within": sw1 + sw2,
            "id_switches_cross": cross_id_switches,
            "id_switches_total": sw1 + sw2 + cross_id_switches,
            "flicker_ann1": fl1,
            "flicker_ann2": fl2,
            "flicker_total": fl1 + fl2,
        },
        "per_class": per_class,
        "per_attribute_kappa": per_attr_kappa,
        "flicker_details": fl1_det + fl2_det,
    }


def self_test() -> int:
    """Validate F1, Cohen's kappa, and flicker against hand-computed toy examples."""
    # Example 1: 4 matched boxes, 1 FP in ann1, 1 FN in ann2 -> P=4/5=0.8, R=4/5=0.8, F1=0.8
    t1 = [
        Track(1, "traffic_light", shapes=[
            ShapeSample(f, "box", [100, 100, 140, 180], attributes={"color": "red"})
            for f in range(5)
        ]),
        Track(2, "traffic_sign", shapes=[
            ShapeSample(0, "box", [300, 100, 350, 150], attributes={"group": "prohibitory"})
        ]),
    ]
    # Add an artificial flicker on track 1 in t2: red -> green -> red -> red -> red
    t2 = [
        Track(10, "traffic_light", shapes=[
            ShapeSample(0, "box", [100, 100, 140, 180], attributes={"color": "red"}),
            ShapeSample(1, "box", [100, 100, 140, 180], attributes={"color": "green"}),
            ShapeSample(2, "box", [100, 100, 140, 180], attributes={"color": "red"}),
            ShapeSample(3, "box", [100, 100, 140, 180], attributes={"color": "red"}),
            ShapeSample(4, "box", [100, 100, 140, 180], attributes={"color": "red"}),
        ]),
        Track(11, "traffic_sign", shapes=[
            ShapeSample(1, "box", [500, 100, 550, 150], attributes={"group": "warning"})
        ]),
    ]
    a1 = CvatVideoAnnotation("toy1", size=5, tracks=t1)
    a2 = CvatVideoAnnotation("toy2", size=5, tracks=t2)
    res = evaluate_pair(a1, a2)
    # Expected: TP=5 (track1 across 5 frames), FP=1 (track2 f0), FN=1 (track11 f1)
    # Precision = 5/6 = 0.8333, Recall = 5/6 = 0.8333, F1 = 0.8333, Flicker = 1
    assert abs(res["overall"]["f1"] - (5 / 6)) < 1e-3, f"Unexpected F1: {res['overall']['f1']}"
    assert res["overall"]["flicker_total"] == 1, f"Unexpected flicker: {res['overall']['flicker_total']}"

    # Example 2: Kappa hand-test: 4 items: (A,A), (A,A), (B,B), (A,B)
    # po = 3/4 = 0.75; p_A1 = 3/4, p_B1 = 1/4; p_A2 = 2/4, p_B2 = 2/4
    # pe = 0.75*0.5 + 0.25*0.5 = 0.50; kappa = (0.75 - 0.50)/(1 - 0.50) = 0.50
    k = cohen_kappa([("A", "A"), ("A", "A"), ("B", "B"), ("A", "B")])
    assert k is not None and abs(k - 0.5) < 1e-6, f"Unexpected kappa: {k}"

    print("SELF-TEST PASS: F1=0.8333 (5/6), flicker=1, Cohen's kappa=0.5000")
    return 0


def summarize_pair_group(pairs: list[tuple[str, Path, Path]]) -> dict:
    per_clip = {}
    agg_counts = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    lane_dists, curb_dists = [], []
    attr_pairs_all = defaultdict(list)
    id_sw_tot = id_sw_w = id_sw_c = 0
    fl_tot = 0

    for name, p1, p2 in pairs:
        a1 = read_cvat_xml(p1)
        a2 = read_cvat_xml(p2)
        res = evaluate_pair(a1, a2)
        per_clip[name] = res
        for cls, d in res["per_class"].items():
            agg_counts[cls]["tp"] += d["tp"]
            agg_counts[cls]["fp"] += d["fp"]
            agg_counts[cls]["fn"] += d["fn"]
        id_sw_tot += res["overall"]["id_switches_total"]
        id_sw_w += res["overall"]["id_switches_within"]
        id_sw_c += res["overall"]["id_switches_cross"]
        fl_tot += res["overall"]["flicker_total"]

        # Re-extract raw distances and attr pairs by calling helper internals
        frames1 = defaultdict(lambda: defaultdict(list))
        frames2 = defaultdict(lambda: defaultdict(list))
        for tr in a1.tracks:
            for s in tr.shapes:
                if s.outside == 0:
                    frames1[s.frame][tr.label].append((tr.track_id, s))
        for tr in a2.tracks:
            for s in tr.shapes:
                if s.outside == 0:
                    frames2[s.frame][tr.label].append((tr.track_id, s))
        for f in sorted(set(frames1.keys()) | set(frames2.keys())):
            for cls in sorted(set(frames1[f].keys()) | set(frames2[f].keys())):
                l1 = frames1[f].get(cls, [])
                l2 = frames2[f].get(cls, [])
                cands = []
                for i, (tid1, s1) in enumerate(l1):
                    for j, (tid2, s2) in enumerate(l2):
                        ok, sc, pd = shape_similarity(s1, s2, a1.width, a1.height)
                        if ok:
                            cands.append((sc, i, j, s1, s2, pd))
                cands.sort(key=lambda x: x[0], reverse=True)
                u1, u2 = set(), set()
                for sc, i, j, s1, s2, pd in cands:
                    if i in u1 or j in u2:
                        continue
                    u1.add(i)
                    u2.add(j)
                    if cls == "lane" and pd is not None:
                        lane_dists.append(pd)
                    elif cls == "road_curb" and pd is not None:
                        curb_dists.append(pd)
                    for ak in sorted(set(s1.attributes.keys()) | set(s2.attributes.keys())):
                        attr_pairs_all[f"{cls}.{ak}"].append(
                            (s1.attributes.get(ak, "<missing>"), s2.attributes.get(ak, "<missing>"))
                        )

    per_class = {}
    tp_all = fp_all = fn_all = 0
    for cls, d in sorted(agg_counts.items()):
        tp, fp, fn = d["tp"], d["fp"], d["fn"]
        tp_all += tp
        fp_all += fp
        fn_all += fn
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
        per_class[cls] = {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4)}

    op = tp_all / (tp_all + fp_all) if (tp_all + fp_all) else 0.0
    or_ = tp_all / (tp_all + fn_all) if (tp_all + fn_all) else 0.0
    of1 = (2 * op * or_ / (op + or_)) if (op + or_) else 0.0

    per_attr_kappa = {}
    flat = []
    for ak, plist in sorted(attr_pairs_all.items()):
        flat.extend([(f"{ak}:{a}", f"{ak}:{b}") for a, b in plist])
        per_attr_kappa[ak] = {
            "n": len(plist),
            "agree_pct": round(sum(1 for a, b in plist if a == b) / len(plist), 4),
            "kappa": round(cohen_kappa(plist) or 0.0, 4),
        }
    pooled_k = cohen_kappa(flat)
    sem_ks = [v["kappa"] for v in per_attr_kappa.values()]
    mean_k = sum(sem_ks) / len(sem_ks) if sem_ks else 1.0

    return {
        "overall": {
            "tp": tp_all,
            "fp": fp_all,
            "fn": fn_all,
            "precision": round(op, 4),
            "recall": round(or_, 4),
            "f1": round(of1, 4),
            "mean_lane_dev_px": round(sum(lane_dists) / len(lane_dists), 2) if lane_dists else 0.0,
            "mean_curb_dev_px": round(sum(curb_dists) / len(curb_dists), 2) if curb_dists else 0.0,
            "pooled_kappa": round(pooled_k or 0.0, 4),
            "mean_attr_kappa": round(mean_k, 4),
            "id_switches_within": id_sw_w,
            "id_switches_cross": id_sw_c,
            "id_switches_total": id_sw_tot,
            "flicker_total": fl_tot,
        },
        "per_class": per_class,
        "per_attribute_kappa": per_attr_kappa,
        "per_clip": per_clip,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--verify-all", action="store_true")
    parser.add_argument("--xml1", type=Path)
    parser.add_argument("--xml2", type=Path)
    parser.add_argument("--out-json", type=Path)
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    if args.verify_all:
        root = Path(__file__).resolve().parent.parent
        ex = root / "cvat_export"
        summary = {
            "v0_iaa": summarize_pair_group([
                ("c01", ex / "vptt_c01_ann1_v0.xml", ex / "vptt_c01_ann2_v0.xml"),
                ("c02", ex / "vptt_c02_ann1_v0.xml", ex / "vptt_c02_ann2_v0.xml"),
            ]),
            "v1_iaa": summarize_pair_group([
                ("c01", ex / "vptt_c01_ann1_v1.xml", ex / "vptt_c01_ann2_v1.xml"),
                ("c02", ex / "vptt_c02_ann1_v1.xml", ex / "vptt_c02_ann2_v1.xml"),
            ]),
            "ann1_v1_vs_gold": summarize_pair_group([
                ("c01", ex / "vptt_c01_ann1_v1.xml", ex / "vptt_c01_team_gold.xml"),
                ("c02", ex / "vptt_c02_ann1_v1.xml", ex / "vptt_c02_team_gold.xml"),
            ]),
            "ann2_v1_vs_gold": summarize_pair_group([
                ("c01", ex / "vptt_c01_ann2_v1.xml", ex / "vptt_c01_team_gold.xml"),
                ("c02", ex / "vptt_c02_ann2_v1.xml", ex / "vptt_c02_team_gold.xml"),
            ]),
        }
        out = json.dumps(summary, ensure_ascii=False, indent=2)
        if args.out_json:
            args.out_json.write_text(out, encoding="utf-8")
        print(out)
        return 0

    if args.xml1 and args.xml2:
        res = evaluate_pair(read_cvat_xml(args.xml1), read_cvat_xml(args.xml2))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
