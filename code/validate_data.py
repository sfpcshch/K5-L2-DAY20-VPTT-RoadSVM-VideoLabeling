#!/usr/bin/env python3
"""Validate Lab Day 20 data standards (QCD-25 & QCD-27) on sources.csv and frames/."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCES_CSV = ROOT / "sources.csv"
FRAMES_DIR = ROOT / "frames"

FORBIDDEN_LICENSES = ("standard youtube license", "unknown", "none", "")
ALLOWED_SOURCE_TYPES = {"tu_quay", "dashcam_nguoi_than", "creative_commons"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_dataset() -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    if not SOURCES_CSV.exists():
        return {
            "status": "FAIL",
            "total_clips": 0,
            "total_frames": 0,
            "unique_hashes": 0,
            "scene_counts": {},
            "night_rain_clips": 0,
            "overlap_clips": [],
            "errors": ["QCD-25: sources.csv missing"],
            "warnings": [],
            "clips": [],
        }

    with SOURCES_CSV.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if len(rows) != 10:
        errors.append(f"Expected 10 clips in sources.csv, found {len(rows)}")

    scene_counts = {"giao_lo_den": 0, "vach_ro": 0, "hem_vach_mo": 0, "nhieu_bien": 0}
    night_rain_count = 0
    overlap_clips = []
    seen_urls = set()
    all_hashes: dict[str, str] = {}
    clip_stats = []

    for r in rows:
        cid = r["clip_id"].strip()
        stype = r["source_type"].strip()
        owner = r["url_or_owner"].strip()
        lic = r["licence_or_consent"].strip()
        scene = r["scene"].strip().lower()
        cond = r["conditions"].strip().lower()
        ov = r["overlap"].strip().lower()

        # QCD-25 checks
        if stype not in ALLOWED_SOURCE_TYPES:
            errors.append(f"QCD-25 {cid}: invalid source_type '{stype}'")
        if not owner:
            errors.append(f"QCD-25 {cid}: missing url_or_owner")
        if lic.lower() in FORBIDDEN_LICENSES or "standard youtube" in lic.lower():
            errors.append(f"QCD-25 {cid}: forbidden or empty license '{lic}'")
        url_key = owner.split("|")[0].strip()
        if url_key in seen_urls:
            errors.append(f"QCD-25 {cid}: duplicate source video URL {url_key}")
        seen_urls.add(url_key)

        if "giao lộ" in scene:
            scene_counts["giao_lo_den"] += 1
        if "vạch rõ" in scene:
            scene_counts["vach_ro"] += 1
        if "hẻm" in scene or "vạch mờ" in scene:
            scene_counts["hem_vach_mo"] += 1
        if "nhiều biển" in scene:
            scene_counts["nhieu_bien"] += 1
        if "đêm" in cond or "mưa" in cond:
            night_rain_count += 1
        if ov == "yes":
            overlap_clips.append(cid)

        # QCD-27 checks
        cdir = FRAMES_DIR / cid
        if not cdir.is_dir():
            errors.append(f"QCD-27 {cid}: missing directory {cdir}")
            continue

        files = sorted(cdir.glob("*.jpg"))
        if len(files) != 20:
            errors.append(f"QCD-27 {cid}: expected 20 frames, found {len(files)}")

        widths = set()
        heights = set()
        dup_in_clip = 0
        for idx, fp in enumerate(files, start=1):
            expected_name = f"vptt_{cid}_{idx:03d}.jpg"
            if fp.name != expected_name:
                errors.append(f"QCD-27 {cid}: bad filename '{fp.name}' != '{expected_name}'")
            with Image.open(fp) as im:
                w, h = im.size
            widths.add(w)
            heights.add(h)
            if w != 1280:
                errors.append(f"QCD-27 {cid}/{fp.name}: width {w} != 1280")
            if w <= h:
                errors.append(f"QCD-27 {cid}/{fp.name}: not landscape ({w}x{h})")
            digest = sha256_file(fp)
            if digest in all_hashes:
                dup_in_clip += 1
                errors.append(f"QCD-27 {cid}/{fp.name}: duplicate hash matches {all_hashes[digest]}")
            else:
                all_hashes[digest] = f"{cid}/{fp.name}"

        clip_stats.append({
            "clip_id": cid,
            "frames": len(files),
            "widths": sorted(widths),
            "heights": sorted(heights),
            "duplicate_frames": dup_in_clip,
            "scene": r["scene"],
            "conditions": r["conditions"],
            "overlap": r["overlap"],
        })

    for k, v in scene_counts.items():
        if v < 2:
            errors.append(f"Scene requirement failed: {k} = {v} < 2")
    if night_rain_count < 1:
        errors.append(f"Night/rain requirement failed: {night_rain_count} < 1")
    if len(overlap_clips) != 2:
        errors.append(f"Overlap requirement failed: expected 2 overlap clips, got {overlap_clips}")

    return {
        "status": "PASS" if not errors else "FAIL",
        "total_clips": len(rows),
        "total_frames": sum(c["frames"] for c in clip_stats),
        "unique_hashes": len(all_hashes),
        "scene_counts": scene_counts,
        "night_rain_clips": night_rain_count,
        "overlap_clips": overlap_clips,
        "errors": errors,
        "warnings": warnings,
        "clips": clip_stats,
    }


def main() -> int:
    report = validate_dataset()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
