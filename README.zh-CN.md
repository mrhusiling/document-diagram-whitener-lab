[English](README.md) | [简体中文](README.zh-CN.md) | [العربية](README.ar.md)

# OpenCV 文档与工程配图光照漂白及裁剪实验室

[![CI](https://github.com/mrhusiling/document-diagram-whitener-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/mrhusiling/document-diagram-whitener-lab/actions/workflows/ci.yml)
[![Live Portfolio](https://img.shields.io/badge/在线作品集-mrhusiling.github.io-059669?style=flat-square)](https://mrhusiling.github.io)
[![NDA Privacy](https://img.shields.io/badge/Privacy-NDA_Masked_(**)-0B132B?style=flat-square)](https://github.com/mrhusiling)

> **消除手机拍摄试卷、图纸与手册上的阴影、底灰和折痕，一键还原纯白 `#FFFFFF` 打印级线稿 PNG，集成 Vision `box_2d` 安全坐标裁剪与 `openpyxl` 质检审计表。**

---

## 执行过程演示与成品预览

![Live Execution Demo](assets/demo.gif)

### 处理前后对比（Before 原始输入 → After 成品交付）

![Before and After Preview](assets/preview.png)

> **隐私脱敏说明**：演示图、日志与测试样本中的实体名、邮箱、域名及单号均已按规范使用 `**` 脱敏处理，仓库仅保留通用核心技术实现，不含任何硬编码密钥或真实业务端点。

---

## 适用客户与解决的业务痛点

| 目标客户群体 | 人工痛点 | 自动化收益 |
| :--- | :--- | :--- |
| **出版与教研数字化团队** | 手机翻拍配图自带大面积阴影和纸张底灰，直接打印糊成一片还费墨 | 光照除法归一化阴影 + 黑帽增强线条，导出 95%+ 纯白 `#FFFFFF` 打印图 |
| **多模态视觉接入团队** | 大模型返回的 `box_2d` 常带 markdown 代码块或越界坐标导致裁剪报错 | `parse_bounding_box_safe` 安全清洗并加边距裁剪，零崩溃 |
| **工程图纸归档团队** | 批量翻拍缺少前后亮度对比量化指标，难以验收清晰度 | 自动生成包含处理前后亮度与纯白占比的 `openpyxl` `.xlsx` 审计表 |

---

## 核心功能与处理流程

```mermaid
flowchart LR
    A["Shadowed Phone Photo / Scan"] --> B["EXIF Transpose + medianBlur (3x3)"]
    B --> C["MORPH_CLOSE (31x31) + Gaussian Illumination Map"]
    C --> D["Illumination Division + MORPH_BLACKHAT Stroke Ink"]
    D --> E["80th-Pct White-Point Stretch -> Pure #FFFFFF PNG"]
    E --> F["Styled .xlsx Audit + Static HTML Demo"]
```

- **形态学光照除法去阴影**：`MORPH_CLOSE (31x31)` + 高斯估计背景光场并相除，彻底消除斜射阴影。
- **黑帽笔画防丢失**：`MORPH_BLACKHAT` 锁定细小字迹与辅助线，漂白底色不伤前景。
- **纯静态交互调试台**：内置 `demo/index.html`，双击即可在浏览器实时调节白场与对比度滑块。
- **质检 Excel 自动生成**：产出带首行冻结与格式化的 `.xlsx` 与 `utf-8-sig` `.csv` 质检表。

---

## 核心代码片段

```python
bg = cv2.morphologyEx(clean_gray, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
bg = cv2.GaussianBlur(bg, (45, 45), 0)
divided = np.clip((gray.astype(np.float32) / np.maximum(bg.astype(np.float32), 1.0)) * 255.0, 0, 255)
blackhat = cv2.morphologyEx(clean_gray, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))).astype(np.float32)
detail = cv2.bilateralFilter(np.clip(divided - blackhat * (stroke_deepen * 0.45), 0, 255).astype(np.uint8), 5, 25, 25)
```

---

## 快速运行与自动化测试

```bash
pip install -r requirements.txt
python diagram_whitener.py --output-dir out
# 运行单元测试：
python -m unittest discover -s tests -v
```

---

## 需要定制自动化脚本？

欢迎通过 [mrhusiling.github.io](https://mrhusiling.github.io#estimator) 或发送邮件至 `mr.husiling@gmail.com` 提交 1–2 份样例（可脱敏），下单前先为您提供 **20 行免费预览结果**。
