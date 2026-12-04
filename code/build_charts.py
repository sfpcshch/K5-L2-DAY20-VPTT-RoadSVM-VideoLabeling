#!/usr/bin/env python3
"""Generate publication-quality charts directly from verified JSON outputs."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CHARTS_DIR = ROOT / "charts"
TMP_DIR = ROOT / "tmp_preview"


def setup_font() -> None:
    noto_loaded = False
    for p in ("/usr/share/fonts/noto/NotoSans-Regular.ttf", "/usr/share/fonts/noto/NotoSans-Bold.ttf"):
        if Path(p).exists():
            font_manager.fontManager.addfont(p)
            noto_loaded = True
    plt.rcParams["font.family"] = "Noto Sans" if noto_loaded else "DejaVu Sans"
    plt.rcParams["axes.edgecolor"] = "#CBD5E1"
    plt.rcParams["axes.linewidth"] = 0.8


def build_iaa_chart(iaa_json: Path, out_png: Path) -> None:
    data = json.loads(iaa_json.read_text(encoding="utf-8"))
    v0 = data["v0_iaa"]
    v1 = data["v1_iaa"]

    labels = [
        "drivable\nF1",
        "lane\nF1",
        "road_curb\nF1",
        "traffic_light\nF1",
        "traffic_sign\nF1",
        "Tổng thể\nF1",
        "Kappa TB\n(thuộc tính)",
    ]
    v0_vals = [
        v0["per_class"]["drivable"]["f1"],
        v0["per_class"]["lane"]["f1"],
        v0["per_class"]["road_curb"]["f1"],
        v0["per_class"]["traffic_light"]["f1"],
        v0["per_class"]["traffic_sign"]["f1"],
        v0["overall"]["f1"],
        v0["overall"]["mean_attr_kappa"],
    ]
    v1_vals = [
        v1["per_class"]["drivable"]["f1"],
        v1["per_class"]["lane"]["f1"],
        v1["per_class"]["road_curb"]["f1"],
        v1["per_class"]["traffic_light"]["f1"],
        v1["per_class"]["traffic_sign"]["f1"],
        v1["overall"]["f1"],
        v1["overall"]["mean_attr_kappa"],
    ]

    x = np.arange(len(labels))
    w = 0.36
    fig, ax = plt.subplots(figsize=(9.5, 4.4), dpi=200)
    b0 = ax.bar(x - w / 2, v0_vals, width=w, label="Round 1 (v0)", color="#94A3B8", edgecolor="#475569")
    b1 = ax.bar(x + w / 2, v1_vals, width=w, label="Round 2 (v1)", color="#0F766E", edgecolor="#134E4A")

    ax.axhline(0.85, color="#DC2626", linestyle="--", linewidth=1.1, label="Ngưỡng F1 Gold (0,85)")
    ax.axhline(0.80, color="#D97706", linestyle=":", linewidth=1.2, label="Ngưỡng Kappa tốt (0,80)")

    for bar in b0:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.015, f"{h:.2f}", ha="center", va="bottom", fontsize=8.5, color="#334155")
    for bar in b1:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.015, f"{h:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#0F766E")

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylim(0.0, 1.13)
    ax.set_ylabel("Giá trị chỉ số (0–1)", fontsize=10)
    ax.set_title("Team VPTT · Đồng thuận IAA theo lớp & thuộc tính: Round 1 (v0) -> Round 2 (v1)", fontsize=11.5, fontweight="bold", pad=10)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="lower right", frameon=True, fontsize=8.5, ncol=2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=200)
    plt.close(fig)
    print(f"Saved {out_png}")


def build_prelabel_chart(pre_json: Path, out_png: Path) -> None:
    data = json.loads(pre_json.read_text(encoding="utf-8"))
    clips = ["c03 (Hải Phòng)", "c01 (Hà Đông)", "c02 (Quận 5)"]
    keys = ["c03", "c01", "c02"]

    keep = [data[k]["keep_count"] for k in keys]
    edit = [data[k]["edit_count"] for k in keys]
    delete = [data[k]["delete_count"] for k in keys]
    missed = [data[k]["missed_count"] for k in keys]

    y = np.arange(len(clips))
    fig, ax = plt.subplots(figsize=(7.6, 3.6), dpi=200)
    p1 = ax.barh(y, keep, label="Giữ (Accept)", color="#10B981")
    p2 = ax.barh(y, edit, left=keep, label="Sửa (Edit)", color="#3B82F6")
    left_del = [k + e for k, e in zip(keep, edit)]
    p3 = ax.barh(y, delete, left=left_del, label="Xoá (Delete)", color="#EF4444")
    left_mis = [ld + d for ld, d in zip(left_del, delete)]
    p4 = ax.barh(y, missed, left=left_mis, label="Bỏ sót (Missed)", color="#F59E0B")

    for i in range(len(clips)):
        segs = [(keep[i], 0), (edit[i], keep[i]), (delete[i], left_del[i]), (missed[i], left_mis[i])]
        for val, start in segs:
            if val > 0:
                ax.text(start + val / 2, y[i], str(val), ha="center", va="center", color="white", fontweight="bold", fontsize=9)

    ax.set_yticks(y)
    ax.set_yticklabels(clips, fontsize=9.5)
    ax.invert_yaxis()
    ax.set_xlabel("Số lượng track (pre-label + người vẽ bổ sung)", fontsize=9.5)
    ax.set_title("Đánh giá Pre-label (SegFormer-B2 + YOLO26s) trên dữ liệu Việt Nam", fontsize=11, fontweight="bold", pad=10)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.legend(loc="lower right", ncol=2, fontsize=8.5, frameon=True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    fig.savefig(out_png, dpi=200)
    plt.close(fig)
    print(f"Saved {out_png}")


def main() -> int:
    setup_font()
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    code_dir = ROOT / "code"
    if not (TMP_DIR / "iaa_summary.json").exists():
        subprocess.run(
            [sys.executable, str(code_dir / "compute_iaa.py"), "--verify-all", "--out-json", str(TMP_DIR / "iaa_summary.json")],
            check=True,
        )
    if not (TMP_DIR / "prelabel_eval.json").exists():
        subprocess.run(
            [sys.executable, str(code_dir / "eval_prelabel.py"), "--out-json", str(TMP_DIR / "prelabel_eval.json")],
            check=True,
        )
    build_iaa_chart(TMP_DIR / "iaa_summary.json", CHARTS_DIR / "iaa_v0_vs_v1.png")
    build_prelabel_chart(TMP_DIR / "prelabel_eval.json", CHARTS_DIR / "prelabel_breakdown.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
