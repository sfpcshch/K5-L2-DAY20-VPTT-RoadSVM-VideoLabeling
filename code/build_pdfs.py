#!/usr/bin/env python3
"""Build crisp Vietnamese PDFs using ReportLab + DejaVuSans (full Vietnamese + math/arrow glyphs):
  - guideline_v0.pdf (strictly 1 page A4)
  - guideline_v1.pdf (2 pages A4 with [CR-VPTT-01..04] highlights)
  - present.pdf (5 widescreen 16:9 slides matching Task 7 outline, with QCD-26 blurred evidence)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.pdfgen import canvas as rl_canvas

ROOT = Path(__file__).resolve().parent.parent
CHARTS_DIR = ROOT / "charts"
EVIDENCE_DIR = ROOT / "evidence"
TMP_DIR = ROOT / "tmp_preview"

TEAL = colors.HexColor("#0F766E")
TEAL_DARK = colors.HexColor("#134E4A")
TEAL_LIGHT = colors.HexColor("#CCFBF1")
SLATE = colors.HexColor("#1E293B")
MUTED = colors.HexColor("#475569")
BG_LIGHT = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
AMBER_BG = colors.HexColor("#FEF3C7")
GREEN_BG = colors.HexColor("#DCFCE7")


def _find_font(filename: str) -> str:
    """Locate DejaVu TTF fonts across Linux, macOS, Windows, and matplotlib bundle."""
    candidates = [
        Path("/usr/share/fonts/TTF") / filename,
        Path("/usr/share/fonts/truetype/dejavu") / filename,
        Path("/usr/share/fonts/dejavu") / filename,
    ]
    try:
        import matplotlib

        candidates.append(Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf" / filename)
    except Exception:
        pass
    for p in candidates:
        if p.exists():
            return str(p)
    raise FileNotFoundError(f"Cannot locate {filename} in system fonts or matplotlib bundle.")


def register_fonts() -> None:
    pdfmetrics.registerFont(TTFont("DV", _find_font("DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DV-Bold", _find_font("DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("DV-Oblique", _find_font("DejaVuSans-Oblique.ttf")))
    pdfmetrics.registerFont(TTFont("DV-BoldOblique", _find_font("DejaVuSans-BoldOblique.ttf")))
    pdfmetrics.registerFont(TTFont("DV-Mono", _find_font("DejaVuSansMono.ttf")))
    registerFontFamily("DV", normal="DV", bold="DV-Bold", italic="DV-Oblique", boldItalic="DV-BoldOblique")


def ensure_summary_jsons() -> None:
    """Auto-generate tmp_preview JSON summaries if missing (e.g. fresh git clone)."""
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
    if not (TMP_DIR / "qc2_summary.json").exists():
        subprocess.run(
            [sys.executable, str(code_dir / "qc_video_check.py"), "--out-json", str(TMP_DIR / "qc2_summary.json")],
            check=True,
        )


def make_styles() -> dict[str, ParagraphStyle]:
    return {
        "title": ParagraphStyle("title", fontName="DV-Bold", fontSize=14, leading=17, textColor=colors.white),
        "subtitle": ParagraphStyle("subtitle", fontName="DV", fontSize=8.5, leading=11, textColor=TEAL_LIGHT),
        "h2": ParagraphStyle("h2", fontName="DV-Bold", fontSize=10.5, leading=13, textColor=TEAL_DARK, spaceBefore=6, spaceAfter=3),
        "body": ParagraphStyle("body", fontName="DV", fontSize=8.3, leading=11.5, textColor=SLATE),
        "small": ParagraphStyle("small", fontName="DV", fontSize=7.6, leading=10.2, textColor=SLATE),
        "th": ParagraphStyle("th", fontName="DV-Bold", fontSize=8.0, leading=10.2, textColor=colors.white),
        "td": ParagraphStyle("td", fontName="DV", fontSize=7.7, leading=10.0, textColor=SLATE),
    }


def banner(title: str, subtitle: str, width: float, styles: dict[str, ParagraphStyle]) -> Table:
    tbl = Table(
        [[Paragraph(title, styles["title"])], [Paragraph(subtitle, styles["subtitle"])]],
        colWidths=[width],
    )
    tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), TEAL_DARK),
            ("TOPPADDING", (0, 0), (0, 0), 8),
            ("BOTTOMPADDING", (0, 0), (0, 0), 2),
            ("TOPPADDING", (0, 1), (0, 1), 1),
            ("BOTTOMPADDING", (0, 1), (0, 1), 7),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ])
    )
    return tbl


def build_guideline_v0(styles: dict[str, ParagraphStyle]) -> None:
    out_pdf = ROOT / "guideline_v0.pdf"
    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=A4,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
    )
    w = A4[0] - 24 * mm
    story = [
        banner(
            "GUIDELINE ROAD v0 · TEAM VPTT (LAB DAY 20)",
            "AI20K K5 · Dữ liệu: 10 clip × 20 frame = 200 frame (1280 px, 5 fps) · Thành viên: Nguyễn Khánh Tùng, Võ Tiến Phát, Phạm Đức Thọ, Đinh Thành Vinh",
            w,
            styles,
        ),
        Spacer(1, 5),
        Paragraph("1. Năm lớp nhãn chính chọn từ Road v2.0 & lý do (không gán xe máy, ô tô, người đi bộ)", styles["h2"]),
    ]

    rows = [
        [Paragraph("Lớp", styles["th"]), Paragraph("Dạng", styles["th"]), Paragraph("Thuộc tính bắt buộc", styles["th"]), Paragraph("Lý do chọn cho 10 clip của Team VPTT", styles["th"])],
        [Paragraph("<b>lane</b>", styles["td"]), Paragraph("polyline", styles["td"]), Paragraph("position (L1,R1,L2,R2,other), style (solid,dashed), color (white,yellow,other), kind (single,double)", styles["td"]), Paragraph("6/10 clip có vạch làn hoặc giao lộ có vạch (c01, c03–c07); định vị tim đường & làn xe chạy", styles["td"])],
        [Paragraph("<b>drivable</b>", styles["td"]), Paragraph("polygon", styles["td"]), Paragraph("area_type (direct, alternative)", styles["td"]), Paragraph("2/10 clip là hẻm/đường nhỏ không vạch (c02, c08) và đường mưa (c07), cần vùng xe chạy được", styles["td"])],
        [Paragraph("<b>road_curb</b>", styles["td"]), Paragraph("polyline", styles["td"]), Paragraph("(không có thuộc tính riêng)", styles["td"]), Paragraph("Phân tách mép vỉa hè/lề đường tại hẻm (c02, c08) và giao lộ đô thị (c01, c04, c10)", styles["td"])],
        [Paragraph("<b>traffic_light</b>", styles["td"]), Paragraph("box", styles["td"]), Paragraph("color (red,yellow,green,off,unknown), type (vehicle,pedestrian,beacon), facing (front,side,back)", styles["td"]), Paragraph("3/10 clip là giao lộ có đèn ngày & đêm (c01, c03, c04); quyết định trực tiếp tín hiệu dừng/đi", styles["td"])],
        [Paragraph("<b>traffic_sign</b>", styles["td"]), Paragraph("box", styles["td"]), Paragraph("group (prohibitory,mandatory,warning,information,supplementary,other), facing (front,side,back)", styles["td"]), Paragraph("4/10 clip nhiều biển báo (c09, c10, c01, c03) theo quy chuẩn QCVN 41:2024/BGTVT", styles["td"])],
    ]
    tbl = Table(rows, colWidths=[w * 0.14, w * 0.11, w * 0.36, w * 0.39])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(tbl)

    story.append(Paragraph("2. Năm quy tắc chuỗi frame cho video (Temporal Rules)", styles["h2"]))
    rules = [
        "<b>1) Giữ một ID suốt clip (QCV-21):</b> Mỗi vạch, bó vỉa, đèn, biển giữ duy nhất 1 track ID từ khi xuất hiện đến khi rời khung hình; không gộp 2 vật vào 1 ID.",
        "<b>2) Xử lý bị xe che khuất (occluded):</b> Khi vạch bị xe máy/ô tô che ngắn, nối liền polyline qua chỗ che và bật <i>occluded=\"1\"</i>. Nếu che nhiều frame mà không chắc vị trí cũ, tạm kết thúc hoặc mở track mới <i>(ngưỡng số frame chưa chốt ở v0)</i>.",
        "<b>3) Vòng đời track (QCV-24):</b> Mở track khi đèn/biển cao ≥ 8 px hoặc vạch vào nửa dưới hình; đặt <i>outside=\"1\"</i> ở frame ngay sau khi vật rời khung hình.",
        "<b>4) Keyframe & nội suy (QCV-23, QC1-04):</b> Đặt keyframe ở điểm đổi góc, để CVAT nội suy tuyến tính phần giữa; sửa frame lệch để giật giữa 2 frame ≤ 10 px, lệch tâm vạch ≤ 5 px.",
        "<b>5) Ổn định thuộc tính theo thời gian (QCV-22):</b> Chỉ đổi <i>traffic_light.color</i> tại đúng frame đèn đổi màu thực tế; tuyệt đối không để flicker qua lại.",
    ]
    for r in rules:
        story.append(Paragraph(r, styles["small"]))
        story.append(Spacer(1, 2))

    story.append(Paragraph("3. Vùng không gán & Danh sách ca chưa rõ tại v0 (đưa vào Edge-case log)", styles["h2"]))
    story.append(Paragraph(
        "<b>Vùng không gán:</b> Chữ giờ, tốc độ, tọa độ GPS dashcam in trên hình (c01); nắp ca-pô/taplo/gương xe máy (c02); cần gạt nước & giọt mưa bám kính (c07); biển quảng cáo cửa hàng hoặc hình phản chiếu trên kính/thùng xe.",
        styles["small"],
    ))
    story.append(Spacer(1, 2))
    story.append(Paragraph(
        "<b>4 ca chưa rõ ở v0:</b> (i) Ô đếm ngược cạnh cụm đèn (c01, c03) gộp chung hay tách beacon riêng? · (ii) Vạch lane bị xe che tối đa bao nhiêu frame vẫn giữ ID cũ? · (iii) Biển ghép chỉ dẫn & mũi tên phân làn trên giá long môn (c01, c09, c10) xếp group nào? · (iv) Hẻm đông xe máy đỗ sát lề (c02, c08) vẽ road_curb theo bó vỉa gốc hay thân xe đỗ?",
        styles["small"],
    ))

    doc.build(story)
    print(f"Saved {out_pdf}")


def build_guideline_v1(styles: dict[str, ParagraphStyle]) -> None:
    out_pdf = ROOT / "guideline_v1.pdf"
    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )
    w = A4[0] - 28 * mm
    story = [
        banner(
            "GUIDELINE ROAD v1 · TEAM VPTT (ĐÃ DUYỆT QUA FORM)",
            "Cập nhật có kiểm soát từ v0 → v1 sau Task 5 · Mọi quy tắc mới gắn mã CR-VPTT-01..04 do Coach duyệt",
            w,
            styles,
        ),
        Spacer(1, 6),
        Paragraph("1. Năm lớp nhãn chính & chuẩn hóa thuộc tính (v1)", styles["h2"]),
    ]

    rows = [
        [Paragraph("Lớp", styles["th"]), Paragraph("Dạng", styles["th"]), Paragraph("Quy tắc & thuộc tính chuẩn hóa (cập nhật v1)", styles["th"])],
        [Paragraph("<b>lane</b>", styles["td"]), Paragraph("polyline", styles["td"]), Paragraph("position (L1,R1,L2,R2,other), style (solid,dashed), color (white,yellow,other), kind (single,double). Tâm vệt sơn lệch ≤ 5 px. <b>[CR-VPTT-02]</b> Bật occluded=\"1\" khi che ≤ 8 frame.", styles["td"])],
        [Paragraph("<b>drivable</b>", styles["td"]), Paragraph("polygon", styles["td"]), Paragraph("area_type (direct, alternative). Đi được nếu đường trống (không khoét lỗ quanh xe). <b>[CR-VPTT-04]</b> Trong hẻm kéo tới mép bó vỉa/chân tường cố định.", styles["td"])],
        [Paragraph("<b>road_curb</b>", styles["td"]), Paragraph("polyline", styles["td"]), Paragraph("<b>[CR-VPTT-04]</b> Luôn bám mép bó vỉa/chân tường cố định; không vẽ vòng quanh thân xe máy đỗ sát lề; bật occluded=\"1\" tại đoạn bị che khuất.", styles["td"])],
        [Paragraph("<b>traffic_light</b>", styles["td"]), Paragraph("box", styles["td"]), Paragraph("color, type, facing. <b>[CR-VPTT-01]</b> Không tạo track beacon riêng cho ô số đếm ngược gắn cạnh đèn; giữ 1 track cho cụm đèn chính.", styles["td"])],
        [Paragraph("<b>traffic_sign</b>", styles["td"]), Paragraph("box", styles["td"]), Paragraph("group, facing (QCVN 41:2024). <b>[CR-VPTT-03]</b> Biển địa danh giá long môn = information; biển mũi tên phân làn = mandatory; biển phụ nhỏ = hộp riêng supplementary.", styles["td"])],
    ]
    tbl = Table(rows, colWidths=[w * 0.16, w * 0.12, w * 0.72])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(tbl)

    story.append(Paragraph("2. Quy tắc chuỗi frame cập nhật (Temporal Rules v1)", styles["h2"]))
    v1_rules = [
        "<b>• QCV-21 & [CR-VPTT-02] Ngưỡng che khuất 8 frame:</b> Giữ nguyên ID cũ và bật <i>occluded=\"1\"</i> nếu vạch <i>lane</i> hoặc <i>road_curb</i> bị xe máy/ô tô che liên tiếp <b>≤ 8 frame (1,6 giây @ 5 fps)</b> và hai đầu thẳng hàng lệch ≤ 10 px. Che > 8 frame mới kết thúc track cũ và mở track mới.",
        "<b>• [CR-VPTT-01] Đèn tín hiệu & ô đếm ngược:</b> Đồng hồ đếm ngược gắn chung khung/giá đỡ không tách thành hộp riêng để tránh lệch số lượng track và giảm F1.",
        "<b>• [CR-VPTT-03] Phân nhóm biển giá long môn:</b> Bảng chỉ hướng địa danh nền xanh = <i>information</i>; tấm mũi tên từng làn = <i>mandatory</i>; biển phụ bên dưới tách hộp riêng = <i>supplementary</i>; hạn chế tối đa <i>other</i>.",
        "<b>• [CR-VPTT-04] Hẻm đông xe máy đỗ lề:</b> Vẽ <i>road_curb</i> xuyên suốt theo mép vỉa hè/tường cố định + <i>occluded=\"1\"</i>.",
        "<b>• QCV-22 / QCV-23 / QCV-24:</b> Không flicker thuộc tính; giật giữa 2 frame liên tiếp không do xe chạy ≤ 10 px; đóng track bằng <i>outside=\"1\"</i> khi rời khung.",
    ]
    for r in v1_rules:
        story.append(Paragraph(r, styles["body"]))
        story.append(Spacer(1, 3))

    story.append(Paragraph("3. Vùng không gán (bổ sung lỗi Loại D từ Task 5) & Nhật ký Form đã duyệt", styles["h2"]))
    story.append(Paragraph(
        "<b>Vùng không gán (cập nhật Loại D):</b> HUD VIETMAP G39 / tốc độ / GPS ở cạnh dưới (c01, y ≥ 620); watermark <i>\"IN THIS VIDEO..\"</i> góc dưới trái (c04, y ≥ 660); gương chiếu hậu & cụm đồng hồ xe máy (c02); cần gạt nước kính lái (c07 f14).",
        styles["body"],
    ))
    story.append(Spacer(1, 5))

    cr_rows = [
        [Paragraph("Mã Form", styles["th"]), Paragraph("Người đề xuất", styles["th"]), Paragraph("Nội dung thay đổi cốt lõi", styles["th"]), Paragraph("Trạng thái", styles["th"])],
        [Paragraph("<b>CR-VPTT-01</b>", styles["td"]), Paragraph("Võ Tiến Phát", styles["td"]), Paragraph("Không tách hộp đồng hồ đếm ngược gắn cạnh cụm đèn chính (c01 f01–f16)", styles["td"]), Paragraph("Approve", styles["td"])],
        [Paragraph("<b>CR-VPTT-02</b>", styles["td"]), Paragraph("Phạm Đức Thọ", styles["td"]), Paragraph("Chốt ngưỡng nối track bị che tối đa ≤ 8 frame (1,6 s) & lệch ≤ 10 px (c01, c02)", styles["td"]), Paragraph("Approve", styles["td"])],
        [Paragraph("<b>CR-VPTT-03</b>", styles["td"]), Paragraph("Nguyễn Khánh Tùng", styles["td"]), Paragraph("Phân nhóm QCVN 41 biển địa danh (information) & mũi tên làn (mandatory) trên giá long môn", styles["td"]), Paragraph("Approve*", styles["td"])],
        [Paragraph("<b>CR-VPTT-04</b>", styles["td"]), Paragraph("Đinh Thành Vinh", styles["td"]), Paragraph("Vẽ road_curb theo bó vỉa cố định với occluded=1 khi có xe máy đỗ lấn lề (c02)", styles["td"]), Paragraph("Approve", styles["td"])],
    ]
    cr_tbl = Table(cr_rows, colWidths=[w * 0.16, w * 0.21, w * 0.49, w * 0.14])
    cr_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL_DARK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GREEN_BG]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(cr_tbl)
    story.append(Spacer(1, 3))
    story.append(Paragraph("<i>*CR-VPTT-03 được duyệt sau khi bổ sung ước lượng tác động 3 track / 52 cặp frame theo yêu cầu 'Need info' của Coach.</i>", styles["small"]))

    doc.build(story)
    print(f"Saved {out_pdf}")


def build_present_slides() -> None:
    """Build 5 widescreen 16:9 slides (960 x 540 pt) with exact verified metrics & blurred images."""
    out_pdf = ROOT / "present.pdf"
    W, H = 960.0, 540.0
    c = rl_canvas.Canvas(str(out_pdf), pagesize=(W, H))

    ensure_summary_jsons()
    iaa = json.loads((TMP_DIR / "iaa_summary.json").read_text(encoding="utf-8"))
    pre = json.loads((TMP_DIR / "prelabel_eval.json").read_text(encoding="utf-8"))
    qc2 = json.loads((TMP_DIR / "qc2_summary.json").read_text(encoding="utf-8"))

    def draw_header(slide_num: int, title: str, subtitle: str) -> None:
        c.setFillColor(BG_LIGHT)
        c.rect(0, 0, W, H, stroke=0, fill=1)
        c.setFillColor(TEAL_DARK)
        c.rect(0, H - 64, W, 64, stroke=0, fill=1)
        c.setFillColor(TEAL)
        c.rect(0, H - 68, W, 4, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("DV-Bold", 19)
        c.drawString(26, H - 30, title)
        c.setFillColor(TEAL_LIGHT)
        c.setFont("DV", 10.5)
        c.drawString(26, H - 50, subtitle)
        c.setFillColor(TEAL)
        c.roundRect(W - 118, H - 46, 94, 24, 5, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("DV-Bold", 10)
        c.drawCentredString(W - 71, H - 38, f"VPTT · {slide_num}/5")
        # Footer
        c.setFillColor(MUTED)
        c.setFont("DV", 8.5)
        c.drawString(26, 14, "AI20K K5 · Lab Ngày 20: Xưởng nhãn video Road/SVM · Nhóm VPTT (Vinh – Phát – Thọ – Tùng)")
        c.drawRightString(W - 26, 14, "Ngày: 2026-12-04 · 10 clip × 20 frame = 200 frame (1280 px)")

    def draw_card(x: float, y: float, w: float, h: float, title: str, header_col=TEAL) -> None:
        c.setFillColor(colors.white)
        c.setStrokeColor(BORDER)
        c.setLineWidth(1)
        c.roundRect(x, y, w, h, 8, stroke=1, fill=1)
        c.setFillColor(header_col)
        c.roundRect(x, y + h - 28, w, 28, 8, stroke=0, fill=1)
        c.rect(x, y + h - 28, w, 10, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("DV-Bold", 11)
        c.drawString(x + 12, y + h - 19, title)

    def draw_para(text: str, x: float, y_top: float, w: float, size: float = 10, leading: float = 14) -> float:
        p = Paragraph(text, ParagraphStyle("s", fontName="DV", fontSize=size, leading=leading, textColor=SLATE))
        _, ph = p.wrap(w, 400)
        p.drawOn(c, x, y_top - ph)
        return y_top - ph

    # ---------------- SLIDE 1: DỮ LIỆU & PRE-LABEL ----------------
    draw_header(1, "Slide 1 · Dữ liệu Thu thập & Đánh giá Pre-label", "10 video Creative Commons giao thông Việt Nam (200 frame) · SegFormer-B2 Cityscapes + YOLO26s")
    draw_card(26, 42, 420, 412, "1. Dữ liệu chuẩn hoá (sources.csv · QCD-25 & QCD-27)")
    y = 414
    bullets_s1 = [
        "<b>• Nguồn hợp lệ 100%:</b> <b>10/10 clip</b> từ 10 video YouTube giấy phép <i>Creative Commons Attribution</i> (khớp 10/10 trong <i>sources.csv</i>); 0 tự quay, 0 Standard License.",
        "<b>• Quy cách QCD-27:</b> 10 clip × 20 frame = <b>200 frame</b> (5 fps, rộng <b>1280 px</b>), <b>0</b> frame trùng SHA-256.",
        "<b>• Đủ 4 loại cảnh + Đêm/Mưa:</b> 3 giao lộ có đèn (c01, c03, c04 đêm) · 3 đường vạch rõ (c05, c06, c07 mưa) · 2 hẻm-vạch mờ (c02, c08) · 2 nhiều biển báo (c09, c10).",
        "<b>• Overlap clips (2 clip khó nhất):</b> <b>c01</b> (Hà Đông — đèn giá long môn, xe buýt che làn, HUD GPS) & <b>c02</b> (Quận 5 — hẻm xe máy đỗ lề, vạch mờ).",
        "<b>• Đã loại 3 ứng viên:</b> đường đất không vạch (YjR7oU36Kdk), hẻm đêm lóa pha (jXScELvhzy8), clip Standard License.",
    ]
    for b in bullets_s1:
        y = draw_para(b, 38, y, 396, size=9.8, leading=14) - 8

    draw_card(464, 42, 470, 412, "2. Đánh giá Pre-label trên clip c03 (Hải Phòng) & đối chứng", TEAL_DARK)
    c.drawImage(str(CHARTS_DIR / "prelabel_breakdown.png"), 474, 218, width=450, height=202, preserveAspectRatio=True, mask="auto")
    y2 = 212
    pre_bullets = [
        f"<b>• Kết quả trên c03 (8 pre-track đầu):</b> Giữ <b>{pre['c03']['keep_count']} (0%)</b> · Sửa <b>{pre['c03']['edit_count']} (50%)</b> · Xoá <b>{pre['c03']['delete_count']} (50%)</b> · Bỏ sót <b>{pre['c03']['missed_count']}</b> track · <b>{pre['c03']['pre_id_switches']} ID switch</b> (đèn xanh #3→#5 đứt tại f03).",
        "<b>• Lỗi đặc trưng cảnh Việt Nam:</b> (1) YOLO COCO không đọc màu đèn & bỏ sót đèn giá long môn c01; (2) Segmentation khoét lỗ <i>drivable</i> quanh ô tô & nhận nhầm thùng hàng xe máy thành biển báo; (3) Bỏ sót vạch làn dưới bóng râm/mưa (c03, c07) & sinh vạch giả trên đồng hồ xe máy (c02).",
    ]
    for b in pre_bullets:
        y2 = draw_para(b, 476, y2, 446, size=9.3, leading=13.2) - 6
    c.showPage()

    # ---------------- SLIDE 2: QUY TRÌNH & PHÂN VAI ----------------
    draw_header(2, "Slide 2 · Quy trình Xưởng nhãn & Phân vai Nhóm VPTT", "Cơ cấu 4 thành viên · Đổi vai giữa Round 1 (Task 0–5) và Round 2 (Task 6) để kiểm chéo khách quan")
    draw_card(26, 250, 908, 204, "1. Bảng phân công & đổi vai 4 thành viên Nhóm VPTT")
    role_rows = [
        [Paragraph("Thành viên", ParagraphStyle("th", fontName="DV-Bold", fontSize=9.2, textColor=colors.white)),
         Paragraph("MSHV & GitHub", ParagraphStyle("th", fontName="DV-Bold", fontSize=9.2, textColor=colors.white)),
         Paragraph("Vai Round 1 (Tasks 0–5)", ParagraphStyle("th", fontName="DV-Bold", fontSize=9.2, textColor=colors.white)),
         Paragraph("Vai Round 2 (Task 6 · Đổi vai)", ParagraphStyle("th", fontName="DV-Bold", fontSize=9.2, textColor=colors.white))],
        [Paragraph("<b>Nguyễn Khánh Tùng</b>", ParagraphStyle("td", fontName="DV", fontSize=9.0, textColor=SLATE)),
         Paragraph("2A202603144 · @sfpcshch", ParagraphStyle("td", fontName="DV", fontSize=8.7, textColor=MUTED)),
         Paragraph("<b>Data Lead + Annotator 1:</b> sources.csv, ffmpeg, pre-label; gán c01, c02 + clip riêng c03, c04, c05", ParagraphStyle("td", fontName="DV", fontSize=8.8, textColor=SLATE)),
         Paragraph("<b>Reviewer:</b> Chốt team-gold (c01, c02), kiểm mẫu 123 nhãn QC 2 + QCD-25..27, viết memo Release", ParagraphStyle("td", fontName="DV", fontSize=8.8, textColor=SLATE))],
        [Paragraph("<b>Phạm Đức Thọ</b>", ParagraphStyle("td", fontName="DV", fontSize=9.0, textColor=SLATE)),
         Paragraph("2A202603182 · @thophamxt-bit", ParagraphStyle("td", fontName="DV", fontSize=8.7, textColor=MUTED)),
         Paragraph("<b>Annotator 2:</b> gán độc lập c01, c02 + clip riêng c06, c07, c08; đồng xây dựng script đo IAA", ParagraphStyle("td", fontName="DV", fontSize=8.8, textColor=SLATE)),
         Paragraph("<b>Guideline Owner:</b> Rà soát đối chiếu guideline_v1.pdf & changelog.md với CR-VPTT-01..04", ParagraphStyle("td", fontName="DV", fontSize=8.8, textColor=SLATE))],
        [Paragraph("<b>Đinh Thành Vinh</b>", ParagraphStyle("td", fontName="DV", fontSize=9.0, textColor=SLATE)),
         Paragraph("2A202603044 · @vdprogramm", ParagraphStyle("td", fontName="DV", fontSize=8.7, textColor=MUTED)),
         Paragraph("<b>Reviewer:</b> gán clip riêng c09; kiểm chéo Round 1 & phân loại bất đồng A–D", ParagraphStyle("td", fontName="DV", fontSize=8.8, textColor=SLATE)),
         Paragraph("<b>Annotator 1 (Rework v1):</b> Sửa lại overlap c01, c02 theo guideline v1 (tách biệt với người làm v0)", ParagraphStyle("td", fontName="DV", fontSize=8.8, textColor=SLATE))],
        [Paragraph("<b>Võ Tiến Phát</b>", ParagraphStyle("td", fontName="DV", fontSize=9.0, textColor=SLATE)),
         Paragraph("2A202603130 · @phattiendo", ParagraphStyle("td", fontName="DV", fontSize=8.7, textColor=MUTED)),
         Paragraph("<b>Guideline Owner:</b> gán clip riêng c10; giữ guideline v0/v1, edge_cases.csv, gửi CR form", ParagraphStyle("td", fontName="DV", fontSize=8.8, textColor=SLATE)),
         Paragraph("<b>Annotator 2 (Rework v1):</b> Sửa độc lập c01, c02 theo v1, chạy làm mờ QCD-26 & hoàn thiện slide", ParagraphStyle("td", fontName="DV", fontSize=8.8, textColor=SLATE))],
    ]
    rtbl = Table(role_rows, colWidths=[150, 165, 290, 285])
    rtbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL_DARK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    rtbl.wrapOn(c, 890, 200)
    rtbl.drawOn(c, 35, 260)

    draw_card(26, 42, 908, 192, "2. Quy trình khép kín 7 bước có kiểm soát (Zero-unlogged-edit)", TEAL)
    steps_txt = [
        ("T0 Thu thập dữ liệu", "10 CC-BY → 200 frame\nvalidate_data.py PASS"),
        ("T1–T2 v0 & Pre-label", "5 lớp Road v2.0 + 5 luật\nSegFormer + YOLO26s"),
        ("T3–T4 Gán & IAA v0", "Không trao đổi ở c01/c02\nF1=0,801 · Kappa=0,674"),
        ("T5 Edge Case & CR", "8 ca (A–D) · 4 CR form\nCoach duyệt → v1"),
        ("T6–T7 Đổi vai & QC2", "IAA v1 F1=0,936 · 123 nhãn\n0 nặng · 1,63% chính → Release"),
    ]
    bx = 38
    for idx, (st_t, st_d) in enumerate(steps_txt):
        c.setFillColor(TEAL_LIGHT if idx % 2 == 0 else BG_LIGHT)
        c.setStrokeColor(TEAL)
        c.roundRect(bx, 62, 162, 128, 6, stroke=1, fill=1)
        c.setFillColor(TEAL_DARK)
        c.setFont("DV-Bold", 9.3)
        c.drawString(bx + 8, 170, st_t)
        draw_para(st_d.replace("\n", "<br/>"), bx + 8, 156, 146, size=8.6, leading=13)
        if idx < len(steps_txt) - 1:
            c.setFillColor(TEAL_DARK)
            c.setFont("DV-Bold", 14)
            c.drawString(bx + 165, 118, "→")
        bx += 180
    c.showPage()

    # ---------------- SLIDE 3: ĐỒNG THUẬN IAA v0 -> v1 ----------------
    v0o = iaa["v0_iaa"]["overall"]
    v1o = iaa["v1_iaa"]["overall"]
    draw_header(3, "Slide 3 · Kết quả Đo đồng thuận IAA (v0 → v1) & So với Team-Gold", "Đo trực tiếp trên 2 overlap clip khó (c01 giao lộ ngày + c02 hẻm xe máy, 40 frame) bằng compute_iaa.py")
    draw_card(26, 42, 540, 412, "1. Biểu đồ so sánh F1 theo lớp & Cohen's kappa (v0 → v1)")
    c.drawImage(str(CHARTS_DIR / "iaa_v0_vs_v1.png"), 34, 152, width=524, height=265, preserveAspectRatio=True, mask="auto")
    draw_para(
        f"<b>• Độ tin cậy vs Team-Gold (tiêu chí 13 điểm):</b> Round 2 Đinh Thành Vinh đạt <b>F1 = {iaa['ann1_v1_vs_gold']['overall']['f1']:.4f}</b>, Võ Tiến Phát đạt <b>F1 = {iaa['ann2_v1_vs_gold']['overall']['f1']:.4f}</b> (vượt xa ngưỡng 0,85), trong khi IAA giữa hai người là <b>{v1o['f1']:.4f} (&lt; 0,95)</b> cho thấy biến thiên tự nhiên.",
        38, 142, 516, size=9.2, leading=13.5,
    )

    draw_card(582, 42, 352, 412, "2. Bảng số liệu chi tiết (v0 → v1)", TEAL_DARK)
    m_rows = [
        [Paragraph("Chỉ số", ParagraphStyle("th", fontName="DV-Bold", fontSize=8.5, textColor=colors.white)),
         Paragraph("v0", ParagraphStyle("th", fontName="DV-Bold", fontSize=8.5, textColor=colors.white)),
         Paragraph("v1", ParagraphStyle("th", fontName="DV-Bold", fontSize=8.5, textColor=colors.white)),
         Paragraph("Đạt?", ParagraphStyle("th", fontName="DV-Bold", fontSize=8.5, textColor=colors.white))],
        ["F1 tổng thể", f"{v0o['f1']:.4f}", f"{v1o['f1']:.4f}", "+0,14"],
        ["road_curb F1", f"{iaa['v0_iaa']['per_class']['road_curb']['f1']:.4f}", f"{iaa['v1_iaa']['per_class']['road_curb']['f1']:.4f}", "+0,35"],
        ["lane F1", f"{iaa['v0_iaa']['per_class']['lane']['f1']:.4f}", f"{iaa['v1_iaa']['per_class']['lane']['f1']:.4f}", "+0,11"],
        ["Lệch vạch lane", f"{v0o['mean_lane_dev_px']:.2f} px", f"{v1o['mean_lane_dev_px']:.2f} px", "≤ 5 px"],
        ["Kappa TB", f"{v0o['mean_attr_kappa']:.4f}", f"{v1o['mean_attr_kappa']:.4f}", "≥ 0,80"],
        ["Biển group κ", f"{iaa['v0_iaa']['per_attribute_kappa']['traffic_sign.group']['kappa']:.4f}", f"{iaa['v1_iaa']['per_attribute_kappa']['traffic_sign.group']['kappa']:.4f}", "+0,69*"],
        ["ID switch", f"{v0o['id_switches_total']}", f"{v1o['id_switches_total']}", "0"],
        ["Flicker", f"{v0o['flicker_total']}", f"{v1o['flicker_total']}", "0"],
    ]
    mtbl = Table(m_rows, colWidths=[116, 68, 68, 76])
    mtbl.setStyle(TableStyle([
        ("FONTNAME", (0, 1), (-1, -1), "DV"),
        ("FONTSIZE", (0, 1), (-1, -1), 8.6),
        ("FONTNAME", (2, 1), (2, -1), "DV-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), TEAL_DARK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    mtbl.wrapOn(c, 330, 300)
    mtbl.drawOn(c, 594, 152)
    draw_para(
        "<b>3 chỗ thấp nhất v0:</b> (1) <i>traffic_sign.group</i> κ = −0,2581 (*v1 còn 1 track #11 lệch → chốt ở gold); (2) <i>road_curb</i> hẻm c02 F1 = 0,5714; (3) Lệch vạch 7,74 px & 2 ID switch.",
        594, 140, 328, size=8.7, leading=12.6,
    )
    c.showPage()

    # ---------------- SLIDE 4: 2 EDGE CASE TIÊU BIỂU (BLURRED QCD-26) ----------------
    draw_header(4, "Slide 4 · Hai Edge Case Tiêu biểu, Form Đề xuất & Kết quả Duyệt", "Ảnh bằng chứng đã làm mờ toàn bộ biển số, mặt người (kể cả trong gương) và HUD GPS theo QCD-26")
    draw_card(26, 140, 446, 314, "EC 1 · c01 (Hà Đông): Giá long môn & che vạch [CR-VPTT-01..03]")
    c.drawImage(str(EVIDENCE_DIR / "ec_c01_f10_blurred.jpg"), 36, 232, width=426, height=188, preserveAspectRatio=True, mask="auto")
    draw_para(
        "<b>• Bất đồng v0:</b> Đếm ngược '47' tách/gộp (F1 đèn 0,86); vạch L1 bị xe buýt/tải che gây ID switch; biển ghép giá long môn gán 'other' (κ = −0,258).<br/><b>• Đề xuất duyệt:</b> <b>CR-VPTT-01 (Approve)</b> gộp đồng hồ vào cụm đèn; <b>CR-VPTT-02 (Approve)</b> nối ID ≤ 8 frame; <b>CR-VPTT-03 (Need info → Approve)</b> tách chuẩn QCVN 41.",
        36, 226, 426, size=8.8, leading=12.4,
    )

    draw_card(488, 140, 446, 314, "EC 2 · c02 (Quận 5): Hẻm có xe máy đỗ lề [CR-VPTT-04]", TEAL_DARK)
    c.drawImage(str(EVIDENCE_DIR / "ec_c02_f10_blurred.jpg"), 498, 232, width=426, height=188, preserveAspectRatio=True, mask="auto")
    draw_para(
        "<b>• Bất đồng v0:</b> Trong hẻm đông xe máy đỗ sát lề, người gán bám bó vỉa cố định, người còn lại vẽ vòng theo thân xe đỗ hoặc bỏ sót lề phải (<i>road_curb</i> F1 = 0,5714).<br/><b>• Đề xuất duyệt:</b> <b>CR-VPTT-04 (Approve)</b> luôn vẽ <i>road_curb</i> theo bó vỉa/chân tường cố định + <i>occluded=1</i> → F1 tăng lên <b>0,9262</b>.",
        498, 226, 426, size=8.8, leading=12.4,
    )

    draw_card(26, 42, 908, 86, "Tổng hợp Form & Edge-Case Log (8 ca loại A/B/C/D · 4/4 Form đã Approve)", TEAL)
    draw_para(
        "<b>• CR-VPTT-01</b> (Phát, đèn đếm ngược): <b>Approve</b> · <b>CR-VPTT-02</b> (Thọ, ngưỡng che 8 frame): <b>Approve</b> · <b>CR-VPTT-03</b> (Tùng, biển long môn, tác động 3 track/52 cặp): <b>Need info → Approve</b> · <b>CR-VPTT-04</b> (Vinh, bó vỉa hẻm): <b>Approve</b>. Các lỗi Loại D (HUD c01, watermark c04, cần gạt c07) ghi vào <i>sources.csv</i>.",
        38, 94, 884, size=9.4, leading=13.5,
    )
    c.showPage()

    # ---------------- SLIDE 5: QUYẾT ĐỊNH & BÀI HỌC ----------------
    draw_header(5, "Slide 5 · Kiểm tra QC 2, Quyết định Release & Bài học Trọng tâm", "Kiểm tra mẫu 123 nhãn (≥ 60) trên 8 clip riêng + QCD-25..27 · Đối chiếu Team-Gold")
    draw_card(26, 200, 908, 254, "1. Memo Quyết định Bàn giao (Mẫu 5 dòng chính thức — Quyết định: RELEASE)", TEAL_DARK)
    memo_lines = [
        "<b>Dòng 1:</b> Nhóm: <b>VPTT</b> · Guideline: <b>v1</b> · Ngày: <b>2026-12-04</b> · Dữ liệu: <b>10 clip / 200 frame</b> (0 tự quay, 10 Creative Commons Attribution).",
        f"<b>Dòng 2:</b> Mẫu kiểm: <b>{qc2['sampled_labels']} nhãn</b> (≥ 60) · lỗi nặng: <b>{qc2['critical_errors']}</b> · lỗi chính: <b>{qc2['major_error_pct']:.2f}%</b> (2/123 ≤ 5%) · lỗi nhẹ: <b>{qc2['minor_errors']}</b> · lỗi dữ liệu (QCD-25..27): <b>{qc2['qcd_errors']}</b>.",
        f"<b>Dòng 3:</b> Đồng thuận (c01, c02): F1 <b>{v0o['f1']:.4f} → {v1o['f1']:.4f}</b> · kappa TB <b>{v0o['mean_attr_kappa']:.4f} → {v1o['mean_attr_kappa']:.4f}</b> · ID switch <b>{v0o['id_switches_total']} → {v1o['id_switches_total']}</b> · vs team-gold <b>{qc2['ann1_v1_vs_gold_f1']:.4f} / {qc2['ann2_v1_vs_gold_f1']:.4f}</b>.",
        "<b>Dòng 4:</b> Quyết định: <b>RELEASE</b> — lý do: 0 lỗi nặng, lỗi chính 1,63% ≤ 5%, 0 lỗi QCD, 4/4 CR form đã Approve, chất lượng vượt ngưỡng 0,85.",
        "<b>Dòng 5:</b> Rủi ro còn lại: rà nhẹ 2 lỗi chính trong qc2_sheet.csv (lệch ~6 px dưới cần gạt mưa c07 f14 và lề hộp biển nhỏ c09 f10).",
    ]
    ym = 412
    for ml in memo_lines:
        ym = draw_para(ml, 38, ym, 884, size=10.2, leading=15) - 9

    draw_card(26, 42, 908, 144, "2. Bài học cốt lõi của Team VPTT", TEAL)
    draw_para(
        "<b>• Số liệu định lượng dẫn đường cho sửa quy tắc:</b> Nếu chỉ xem tổng F1 ở Round 1 (0,8014), nhóm dễ chủ quan; chỉ khi tách Cohen's kappa theo từng thuộc tính (<i>traffic_sign.group</i> = <b>−0,2581</b>) và F1 theo lớp (<i>road_curb</i> = <b>0,5714</b>), nhóm mới khoanh trúng hai điểm mơ hồ lớn nhất của Việt Nam (biển ghép trên giá long môn & bó vỉa hẻm bị xe máy che) để sửa có kiểm soát qua Form, giúp F1 tăng <b>+0,135</b> và đạt chuẩn <b>Release</b>.",
        38, 146, 884, size=10.3, leading=15.5,
    )
    c.showPage()
    c.save()
    print(f"Saved {out_pdf}")


def main() -> int:
    register_fonts()
    styles = make_styles()
    build_guideline_v0(styles)
    build_guideline_v1(styles)
    build_present_slides()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
