"""Core OpenCV illumination-division diagram whitener and Vision box_2d parser.

Turns shadowed mobile photos of technical diagrams, blueprints, and worksheets
into crisp pure-white (#FFFFFF) print-ready assets, plus exports a batch audit
workbook (.xlsx / .csv).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from PIL import Image, ImageDraw, ImageOps


def clean_diagram_image(
    image_bytes: bytes,
    white_point: int = 220,
    contrast: float = 1.3,
    stroke_deepen: float = 1.2,
    denoise: bool = True,
    preserve_gray: bool = True,
) -> bytes:
    """Remove uneven lighting/shadows and whiten paper background to pure #FFFFFF.

    Pipeline:
    1. EXIF-safe decode + RGB->Gray conversion.
    2. Pre-denoise (medianBlur 3x3) to suppress paper fiber grain.
    3. Estimate smooth illumination map via MORPH_CLOSE (31x31 ellipse) + GaussianBlur(45).
    4. Divide grayscale by illumination map (shadows -> uniform white) while clamping bright spikes.
    5. Extract stroke mask with MORPH_BLACKHAT(15x15) to deepen thin diagram lines/labels.
    6. Blend bilateral-filtered midtones or binary threshold and stretch 80th-percentile paper floor to 255.
    """
    pil_img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
    img_np = np.array(pil_img)
    gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)

    clean_gray = cv2.medianBlur(gray, 3) if denoise else gray

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))
    bg = cv2.morphologyEx(clean_gray, cv2.MORPH_CLOSE, kernel)
    bg = cv2.GaussianBlur(bg, (45, 45), 0)
    bg_f = np.maximum(bg.astype(np.float32), 1.0)

    # Illumination division neutralizes diagonal shadows across scanned/photographed sheets.
    divided = np.clip((gray.astype(np.float32) / bg_f) * 255.0, 0, 255)

    bh_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
    blackhat = cv2.morphologyEx(clean_gray, cv2.MORPH_BLACKHAT, bh_kernel).astype(np.float32)

    if stroke_deepen > 0:
        divided = np.clip(divided - blackhat * (stroke_deepen * 0.45), 0, 255)

    divided_u8 = divided.astype(np.uint8)

    if preserve_gray:
        detail = cv2.bilateralFilter(divided_u8, 5, 25, 25).astype(np.float32)
        bg_sample = float(np.percentile(detail, 80))
        effective_wp = min(float(white_point), bg_sample - 5.0) if bg_sample > 160 else float(white_point)
        effective_wp = max(effective_wp, 150.0)

        output = np.full_like(detail, 255.0)
        mask = detail < effective_wp
        darkness = (effective_wp - detail[mask]) / effective_wp
        adjusted = 255.0 * (1.0 - np.power(darkness, 1.0 / max(contrast, 0.1)))
        output[mask] = np.clip(adjusted, 0, 255)

        res_u8 = output.astype(np.uint8)
        res_u8[blackhat > 28] = np.minimum(res_u8[blackhat > 28], 150)
    else:
        thresh = cv2.adaptiveThreshold(
            divided_u8, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 25, 15
        )
        res_u8 = thresh

    res_rgb = cv2.cvtColor(res_u8, cv2.COLOR_GRAY2RGB)
    out_pil = Image.fromarray(res_rgb)
    buf = io.BytesIO()
    out_pil.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def parse_bounding_box_safe(raw_text: str) -> dict[str, Any]:
    """Safely parse LLM Vision grounding output into normalized [ymin, xmin, ymax, xmax] 0..1000 coords."""
    text = (raw_text or "").strip()
    if not text:
        return {"found": False, "box_2d": None, "reason": "Empty model output"}

    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE | re.MULTILINE).strip()
    payload: Any = None
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            try:
                payload = json.loads(match.group(0))
            except json.JSONDecodeError:
                payload = None

    if isinstance(payload, list) and len(payload) >= 4:
        payload = {"found": True, "box_2d": payload[:4]}

    if not isinstance(payload, dict):
        num_m = re.search(r"\[\s*(\d{1,4})\s*,\s*(\d{1,4})\s*,\s*(\d{1,4})\s*,\s*(\d{1,4})\s*\]", cleaned)
        if not num_m:
            return {"found": False, "box_2d": None, "reason": "Unparseable grounding payload"}
        payload = {"found": True, "box_2d": [int(num_m.group(i)) for i in range(1, 5)]}

    box = payload.get("box_2d")
    if not payload.get("found", bool(box)) or not isinstance(box, (list, tuple)) or len(box) != 4:
        return {"found": False, "box_2d": None, "reason": str(payload.get("reason") or "No diagram detected")}

    try:
        ymin, xmin, ymax, xmax = [max(0, min(1000, int(round(float(v))))) for v in box]
    except (TypeError, ValueError):
        return {"found": False, "box_2d": None, "reason": "Non-numeric coordinates"}

    if ymax <= ymin or xmax <= xmin:
        return {"found": False, "box_2d": None, "reason": "Degenerate bounding box"}

    return {
        "found": True,
        "box_2d": [ymin, xmin, ymax, xmax],
        "label": str(payload.get("label") or "diagram"),
    }


def crop_normalized_box(image_bytes: bytes, box_2d: list[int], margin_pct: float = 0.03) -> bytes:
    """Crop normalized [ymin, xmin, ymax, xmax] (0..1000 scale) from image bytes with elastic margin."""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
    w, h = img.size
    ymin, xmin, ymax, xmax = box_2d
    box_w = (xmax - xmin) / 1000.0 * w
    box_h = (ymax - ymin) / 1000.0 * h
    pad_x = int(round(box_w * margin_pct))
    pad_y = int(round(box_h * margin_pct))

    left = max(0, int(round(xmin / 1000.0 * w)) - pad_x)
    top = max(0, int(round(ymin / 1000.0 * h)) - pad_y)
    right = min(w, int(round(xmax / 1000.0 * w)) + pad_x)
    bottom = min(h, int(round(ymax / 1000.0 * h)) + pad_y)

    cropped = img.crop((left, top, right, bottom))
    buf = io.BytesIO()
    cropped.save(buf, format="PNG")
    return buf.getvalue()


def generate_synthetic_shaded_diagram(out_path: Path | None = None) -> bytes:
    """Create a synthetic shaded engineering diagram for reproducible offline testing (no client data)."""
    w, h = 720, 480
    x = np.linspace(0.0, 1.0, w, dtype=np.float32)
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)
    xv, yv = np.meshgrid(x, y)

    # Diagonal paper shadow gradient (simulates overhead desk lamp + phone tilt shadow)
    shadow = np.clip(235.0 - 95.0 * (0.65 * xv + 0.35 * yv), 125, 240).astype(np.uint8)
    canvas = np.stack([shadow, shadow, np.clip(shadow - 6, 0, 255).astype(np.uint8)], axis=-1)
    pil_img = Image.fromarray(canvas)
    draw = ImageDraw.Draw(pil_img)

    # Clean geometric schematic (triangle + circle + axes)
    draw.rectangle((70, 50, 650, 430), outline=(28, 34, 42), width=3)
    draw.line((120, 360, 590, 360), fill=(20, 24, 30), width=4)
    draw.line((160, 100, 160, 390), fill=(20, 24, 30), width=4)
    draw.polygon([(160, 360), (500, 360), (310, 130)], outline=(15, 23, 42), width=4)
    draw.ellipse((245, 215, 375, 345), outline=(30, 58, 138), width=3)
    draw.text((175, 118), "SPEC #DI-2026-01** | SCALE 1:50", fill=(20, 24, 30))
    draw.text((415, 215), "Client: Ac** En**** Labs", fill=(25, 30, 38))
    draw.text((285, 375), "A = 42.50 cm^2 | theta = 60 deg", fill=(20, 24, 30))

    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    raw_bytes = buf.getvalue()
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(raw_bytes)
    return raw_bytes


def _write_audit_deliverables(rows: list[dict[str, Any]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "whitening_audit.csv"
    headers = ["sample_id", "client_masked", "before_bg_luma", "after_bg_luma", "pure_white_pct", "status", "output_file"]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)

    wb = Workbook()
    ws = wb.active
    ws.title = "Whitening Audit"
    ws.freeze_panes = "A2"
    header_fill = PatternFill("solid", fgColor="0F172A")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    ok_fill = PatternFill("solid", fgColor="DCFCE7")
    ok_font = Font(color="166534", bold=True)

    ws.append(headers)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for r in rows:
        ws.append([r[h] for h in headers])
        row_idx = ws.max_row
        ws.cell(row_idx, 3).number_format = "0.0"
        ws.cell(row_idx, 4).number_format = "0.0"
        ws.cell(row_idx, 5).number_format = "0.0%"
        status_cell = ws.cell(row_idx, 6)
        if r["status"] == "Print-Ready":
            status_cell.fill = ok_fill
            status_cell.font = ok_font

    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 5, 36)

    wb.save(out_dir / "whitening_audit.xlsx")


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean shaded diagram scans into pure-white #FFFFFF PNGs.")
    parser.add_argument("--input", type=Path, default=None, help="Optional input image path (defaults to synthetic sample).")
    parser.add_argument("--output-dir", type=Path, default=Path("out"), help="Output directory for cleaned PNG + audit reports.")
    parser.add_argument("--white-point", type=int, default=220)
    parser.add_argument("--contrast", type=float, default=1.3)
    args = parser.parse_args()

    sample_dir = Path("sample_data")
    if args.input and args.input.exists():
        raw_bytes = args.input.read_bytes()
        sample_name = args.input.stem
    else:
        sample_path = sample_dir / "shaded_diagram_sample.png"
        raw_bytes = generate_synthetic_shaded_diagram(sample_path)
        sample_name = "shaded_diagram_sample"

    cleaned_bytes = clean_diagram_image(raw_bytes, white_point=args.white_point, contrast=args.contrast)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    cleaned_path = args.output_dir / f"{sample_name}_whitened.png"
    cleaned_path.write_bytes(cleaned_bytes)

    before_gray = np.array(Image.open(io.BytesIO(raw_bytes)).convert("L"))
    after_gray = np.array(Image.open(io.BytesIO(cleaned_bytes)).convert("L"))
    rows = [
        {
            "sample_id": "DIA-2026-01**",
            "client_masked": "Ac** En**** Labs",
            "before_bg_luma": round(float(np.percentile(before_gray, 80)), 1),
            "after_bg_luma": round(float(np.percentile(after_gray, 80)), 1),
            "pure_white_pct": round(float(np.mean(after_gray >= 250)), 4),
            "status": "Print-Ready" if float(np.percentile(after_gray, 80)) >= 250 else "Needs Tuning",
            "output_file": cleaned_path.name,
        }
    ]
    _write_audit_deliverables(rows, args.output_dir)
    print(f"[OK] Saved {cleaned_path} | before_bg={rows[0]['before_bg_luma']} -> after_bg={rows[0]['after_bg_luma']}")


if __name__ == "__main__":
    main()
