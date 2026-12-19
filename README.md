[English](README.md) | [简体中文](README.zh-CN.md) | [العربية](README.ar.md)

# OpenCV Document & Diagram Illumination Whitener Lab

[![CI](https://github.com/mrhusiling/document-diagram-whitener-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/mrhusiling/document-diagram-whitener-lab/actions/workflows/ci.yml)
[![Live Portfolio](https://img.shields.io/badge/Interactive_Portfolio-mrhusiling.github.io-059669?style=flat-square)](https://mrhusiling.github.io)
[![NDA Privacy](https://img.shields.io/badge/Privacy-NDA_Masked_(**)-0B132B?style=flat-square)](https://github.com/mrhusiling)

> **Remove uneven phone shadows, yellowing paper grain, and low-contrast strokes from photographed technical schematics—exporting pure `#FFFFFF` print-ready PNGs, normalized `box_2d` crops, and an `openpyxl` audit ledger.**

---

## Live Execution & Deliverable Preview

![Live Execution Demo](assets/demo.gif)

### Before → After Verified Deliverable

![Before and After Preview](assets/preview.png)

> **NDA Privacy Notice:** All sample client names, reference numbers, domains, and emails use `**` masking to protect client confidentiality. No source credentials or private endpoints are included.

---

## Who Needs This & Client Pain Points

| Typical Client | Manual Bottleneck | Automated Outcome |
| :--- | :--- | :--- |
| **EdTech & Publishing Ops** | Scanned diagrams contain grey desk shadows that waste printer toner and blur labels | Neutralizes uneven lighting into pure `#FFFFFF` while deepening ink strokes |
| **AI Vision Pipeline Teams** | Raw LLM grounding JSON (`box_2d`) often arrives wrapped in markdown fences or inverted bounds | `parse_bounding_box_safe` validates, clamps `[0..1000]`, and extracts safe margins |
| **Engineering & CAD Archivists** | Need reproducible batch quality metrics across hundreds of legacy blueprint sheets | Exports before/after background luma & `#FFFFFF` percentage into `.xlsx` |

---

## Features & Pipeline Architecture

```mermaid
flowchart LR
    A["Shadowed Phone Photo / Scan"] --> B["EXIF Transpose + medianBlur (3x3)"]
    B --> C["MORPH_CLOSE (31x31) + Gaussian Illumination Map"]
    C --> D["Illumination Division + MORPH_BLACKHAT Stroke Ink"]
    D --> E["80th-Pct White-Point Stretch -> Pure #FFFFFF PNG"]
    E --> F["Styled .xlsx Audit + Static HTML Demo"]
```

- **Illumination Division:** Estimates background lighting with `MORPH_CLOSE` + Gaussian blur and divides out diagonal shadows.
- **Stroke Ink Deepening:** Extracts fine annotations via `MORPH_BLACKHAT` so thin geometry labels stay crisp.
- **Static Interactive Playground:** Open `demo/index.html` offline in any browser to test sliders on synthetic shaded diagrams.
- **Excel Audit Deliverable:** Outputs frozen-header `.xlsx` and `utf-8-sig` CSV measuring background luma & pure-white coverage.

---

## Core Code Highlights

```python
bg = cv2.morphologyEx(clean_gray, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
bg = cv2.GaussianBlur(bg, (45, 45), 0)
divided = np.clip((gray.astype(np.float32) / np.maximum(bg.astype(np.float32), 1.0)) * 255.0, 0, 255)
blackhat = cv2.morphologyEx(clean_gray, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))).astype(np.float32)
detail = cv2.bilateralFilter(np.clip(divided - blackhat * (stroke_deepen * 0.45), 0, 255).astype(np.uint8), 5, 25, 25)
```

---

## Quick Start & Automated Tests

```bash
pip install -r requirements.txt
python diagram_whitener.py --output-dir out
# Run unit test suite:
python -m unittest discover -s tests -v
```

---

## Want a Custom Automation Pipeline?

Send 1–2 representative sample files or requirements via [mrhusiling.github.io](https://mrhusiling.github.io#estimator) (or email `mr.husiling@gmail.com`) to get a **free 20-row sample preview** before ordering.
