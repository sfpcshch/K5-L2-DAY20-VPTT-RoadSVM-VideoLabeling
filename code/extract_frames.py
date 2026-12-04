#!/usr/bin/env python3
"""Download 4s+ buffer segments from CC-BY YouTube videos in sources.csv,
extract 20 frames @ 5fps (1280px wide) via ffmpeg, and build contact sheets.
"""
from __future__ import annotations

import argparse
import csv
import math
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SOURCES_CSV = ROOT / "sources.csv"
RAW_DIR = ROOT / "raw"
FRAMES_DIR = ROOT / "frames"
SHEETS_DIR = ROOT / "contact_sheets"
MASTER_SHEET = ROOT / "contact_sheet.jpg"


def hms_to_sec(hms: str) -> int:
    parts = [int(p) for p in hms.strip().split(":")]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0]


def sec_to_hms(sec: int) -> str:
    sec = max(0, sec)
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def extract_url(url_or_owner: str) -> str:
    return url_or_owner.split("|")[0].strip()


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=check)


def download_segment(url: str, start_hms: str, out_path: Path, force: bool = False) -> int:
    """Download a 10-second segment starting at start_hms using yt-dlp -g + ffmpeg -tls_verify 0.
    Returns offset=0 inside the saved segment.
    """
    if out_path.exists() and not force:
        print(f"  [skip download] {out_path.name} exists")
        return 0

    if out_path.exists():
        out_path.unlink()

    url_cmd = [
        "uvx",
        "yt-dlp",
        "--no-playlist",
        "-g",
        "-f",
        "bv*[height<=1080][protocol=https][ext=mp4]/bv*[height<=1080][protocol=https]/bv*[height<=1080][ext=mp4]/bv*[height<=1080]",
        url,
    ]
    print("+", " ".join(url_cmd), flush=True)
    res = subprocess.run(url_cmd, check=True, capture_output=True, text=True)
    direct_url = next((line.strip() for line in res.stdout.splitlines() if line.strip()), "")
    if not direct_url:
        raise RuntimeError(f"Failed to resolve direct stream URL for {url}")

    if "m3u8" in direct_url:
        # Download directly via yt-dlp (Python TLS) when only HLS manifest is offered
        full_tmp = out_path.with_suffix(".full.mp4")
        dl_cmd = [
            "uvx",
            "yt-dlp",
            "--no-playlist",
            "-f",
            "bv*[height<=1080][ext=mp4]/bv*[height<=1080]/b[height<=1080]",
            "-o",
            str(full_tmp),
            url,
        ]
        run(dl_cmd)
        ff_cmd = [
            "ffmpeg",
            "-y",
            "-ss",
            start_hms.strip(),
            "-i",
            str(full_tmp),
            "-t",
            "8",
            "-c:v",
            "libx264",
            "-crf",
            "18",
            "-preset",
            "fast",
            "-an",
            str(out_path),
        ]
        run(ff_cmd)
        if full_tmp.exists():
            full_tmp.unlink()
        return 0

    ff_cmd = [
        "ffmpeg",
        "-y",
        "-tls_verify",
        "0",
        "-ss",
        start_hms.strip(),
        "-i",
        direct_url,
        "-t",
        "8",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-preset",
        "fast",
        "-an",
        str(out_path),
    ]
    run(ff_cmd)
    return 0


def extract_frames(video_path: Path, offset_s: int, clip_id: str, force: bool = False) -> list[Path]:
    clip_dir = FRAMES_DIR / clip_id
    clip_dir.mkdir(parents=True, exist_ok=True)
    existing = sorted(clip_dir.glob(f"vptt_{clip_id}_*.jpg"))
    if len(existing) == 20 and not force:
        print(f"  [skip extract] {clip_id} already has 20 frames")
        return existing

    for p in existing:
        p.unlink()

    pattern = str(clip_dir / f"vptt_{clip_id}_%03d.jpg")
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        sec_to_hms(offset_s),
        "-i",
        str(video_path),
        "-vf",
        "fps=5,scale=1280:-2",
        "-frames:v",
        "20",
        "-q:v",
        "2",
        pattern,
    ]
    run(cmd)
    frames = sorted(clip_dir.glob(f"vptt_{clip_id}_*.jpg"))
    if len(frames) != 20:
        # Retry from 00:00:00 in case segment was cut slightly shorter
        print(f"  [retry] got {len(frames)} frames at offset {offset_s}s; retrying from 0s", flush=True)
        for p in frames:
            p.unlink()
        cmd[3] = "00:00:00"
        run(cmd)
        frames = sorted(clip_dir.glob(f"vptt_{clip_id}_*.jpg"))
    return frames


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        Path("/usr/share/fonts/noto/NotoSans-Bold.ttf"),
        Path("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    try:
        import matplotlib

        candidates.append(Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf" / "DejaVuSans-Bold.ttf")
    except Exception:
        pass
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def build_clip_contact_sheet(clip_id: str, frames: list[Path], out_path: Path, meta: dict) -> None:
    cols, rows = 5, 4
    thumb_w, thumb_h = 320, 180
    header_h = 44
    canvas = Image.new("RGB", (cols * thumb_w, header_h + rows * thumb_h), (18, 22, 28))
    draw = ImageDraw.Draw(canvas)
    font_title = load_font(18)
    font_small = load_font(13)

    title = (
        f"Team VPTT · {clip_id} · {meta['scene']} ({meta['conditions']}) · "
        f"Overlap: {meta['overlap']} · {meta['location']}"
    )
    draw.text((12, 11), title, fill=(245, 248, 250), font=font_title)

    for idx, fpath in enumerate(frames[:20]):
        r, c = divmod(idx, cols)
        with Image.open(fpath) as im:
            im_resized = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        x0, y0 = c * thumb_w, header_h + r * thumb_h
        canvas.paste(im_resized, (x0, y0))
        draw.rectangle([x0 + 4, y0 + 4, x0 + 48, y0 + 24], fill=(0, 0, 0))
        draw.text((x0 + 8, y0 + 6), f"f{idx+1:02d}", fill=(255, 220, 80), font=font_small)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=90)


def build_master_contact_sheet(rows_meta: list[dict], all_frames: dict[str, list[Path]]) -> None:
    """Build 10x4 master contact sheet showing f01, f07, f14, f20 for each clip."""
    sample_indices = [0, 6, 13, 19]
    thumb_w, thumb_h = 320, 180
    label_w = 290
    header_h = 54
    canvas_w = label_w + len(sample_indices) * thumb_w
    canvas_h = header_h + len(rows_meta) * thumb_h
    canvas = Image.new("RGB", (canvas_w, canvas_h), (15, 20, 26))
    draw = ImageDraw.Draw(canvas)
    font_hdr = load_font(22)
    font_lbl = load_font(15)
    font_sub = load_font(13)

    draw.text(
        (16, 14),
        "AI20K K5 · Lab Day 20 · Team VPTT · Master Contact Sheet (10 Clips × 20 Frames = 200 Frames)",
        fill=(255, 255, 255),
        font=font_hdr,
    )

    for row_idx, meta in enumerate(rows_meta):
        cid = meta["clip_id"]
        frames = all_frames[cid]
        y0 = header_h + row_idx * thumb_h
        bg = (26, 33, 44) if row_idx % 2 == 0 else (20, 26, 35)
        draw.rectangle([0, y0, label_w, y0 + thumb_h], fill=bg)
        ov_tag = " [OVERLAP]" if meta["overlap"].lower() == "yes" else ""
        draw.text((12, y0 + 18), f"{cid.upper()}{ov_tag}", fill=(110, 215, 255), font=font_lbl)
        draw.text((12, y0 + 46), f"Cảnh: {meta['scene']}", fill=(235, 240, 245), font=font_sub)
        draw.text((12, y0 + 70), f"ĐK: {meta['conditions']}", fill=(210, 220, 230), font=font_sub)
        draw.text((12, y0 + 94), f"Vị trí: {meta['location'][:28]}", fill=(180, 195, 210), font=font_sub)
        draw.text((12, y0 + 118), f"Start: {meta['start_time']} | 20 frames", fill=(150, 230, 170), font=font_sub)

        for col_idx, f_idx in enumerate(sample_indices):
            x0 = label_w + col_idx * thumb_w
            with Image.open(frames[f_idx]) as im:
                im_r = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            canvas.paste(im_r, (x0, y0))
            draw.rectangle([x0 + 4, y0 + 4, x0 + 46, y0 + 22], fill=(0, 0, 0))
            draw.text((x0 + 8, y0 + 5), f"f{f_idx+1:02d}", fill=(255, 220, 80), font=font_sub)

    canvas.save(MASTER_SHEET, quality=90)
    print(f"Saved master contact sheet -> {MASTER_SHEET}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clips", nargs="*", help="Optional subset of clip_ids e.g. c01 c02")
    parser.add_argument("--force", action="store_true", help="Re-download and re-extract")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)

    with SOURCES_CSV.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    target_set = set(args.clips) if args.clips else {r["clip_id"] for r in rows}
    all_frames: dict[str, list[Path]] = {}

    for row in rows:
        cid = row["clip_id"]
        clip_dir = FRAMES_DIR / cid
        if cid in target_set:
            print(f"\n=== Processing {cid} ({row['location']} | {row['scene']} | {row['start_time']}) ===")
            url = extract_url(row["url_or_owner"])
            raw_path = RAW_DIR / row["video_file"]
            offset_s = download_segment(url, row["start_time"], raw_path, force=args.force)
            frames = extract_frames(raw_path, offset_s, cid, force=args.force)
            if len(frames) != 20:
                print(f"ERROR: {cid} produced {len(frames)} frames instead of 20!", file=sys.stderr)
                return 1
            build_clip_contact_sheet(cid, frames, SHEETS_DIR / f"vptt_{cid}_sheet.jpg", row)
            all_frames[cid] = frames
        else:
            frames = sorted(clip_dir.glob(f"vptt_{cid}_*.jpg"))
            if len(frames) == 20:
                all_frames[cid] = frames

    if len(all_frames) == len(rows):
        build_master_contact_sheet(rows, all_frames)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
