[English](README.md) | [简体中文](README.zh-CN.md) | [العربية](README.ar.md)

<div dir="rtl">

# مختبر تبييض إضاءة المخططات والوثائق عبر OpenCV

</div>

[![CI](https://github.com/mrhusiling/document-diagram-whitener-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/mrhusiling/document-diagram-whitener-lab/actions/workflows/ci.yml)
[![Live Portfolio](https://img.shields.io/badge/Interactive_Portfolio-mrhusiling.github.io-059669?style=flat-square)](https://mrhusiling.github.io)
[![NDA Privacy](https://img.shields.io/badge/Privacy-NDA_Masked_(**)-0B132B?style=flat-square)](https://github.com/mrhusiling)

<div dir="rtl">

> **إزالة ظلال تصوير الهاتف وبهتان الورق من المخططات الهندسية والأوراق التقنية، لإنتاج صور PNG بخلفية بيضاء نقية `#FFFFFF` مع قص إحداثيات `box_2d` وتقرير تدقيق Excel.**

---

## عرض التنفيذ الحي ومعاينة النتائج

</div>

![Live Execution Demo](assets/demo.gif)

<div dir="rtl">

### قبل المعالجة ← بعد المعالجة (مخرجات معتمدة)

</div>

![Before and After Preview](assets/preview.png)

<div dir="rtl">

> **ملاحظة الخصوصية (NDA):** تم إخفاء جميع أسماء الشركات والنطاقات والمعرفات التجريبية بالرمز `**`، ولا يحتوي المستودع على أي مفاتيح API أو روابط خاصة.

---

## لمن هذا الحل وما المشكلات التي يعالجها؟

| الفئة المستهدفة | المشكلة اليدوية | النتيجة المؤتمتة |
| :--- | :--- | :--- |
| **فرق النشر والرقمنة التعليمية** | الصور الملتقطة بالهاتف تحتوي على ظلال رمادية تستهلك الحبر وتطمس الخطوط | توحيد الإضاءة للحصول على خلفية `#FFFFFF` نقية مع تعميق الخطوط الدقيقة |
| **فرق خطوط رؤية الذكاء الاصطناعي** | مخرجات `box_2d` تأتي أحياناً داخل Markdown أو بحدود متجاوزة | محلل `parse_bounding_box_safe` يتحقق من الإحداثيات ويقصها بأمان |
| **فرق أرشفة المخططات الهندسية** | صعوبة قياس جودة التبييض تلقائياً عبر مئات الصور | تصدير تقرير تدقيق `.xlsx` يوضح السطوع قبل وبعد المعالجة |

---

## المزايا ومخطط سير العمل

</div>

```mermaid
flowchart LR
    A["Shadowed Phone Photo / Scan"] --> B["EXIF Transpose + medianBlur (3x3)"]
    B --> C["MORPH_CLOSE (31x31) + Gaussian Illumination Map"]
    C --> D["Illumination Division + MORPH_BLACKHAT Stroke Ink"]
    D --> E["80th-Pct White-Point Stretch -> Pure #FFFFFF PNG"]
    E --> F["Styled .xlsx Audit + Static HTML Demo"]
```

<div dir="rtl">

- **قسمة الإضاءة المورفولوجية:** تقدير خريطة الإضاءة عبر `MORPH_CLOSE` وإزالة الظلال المائلة بالكامل.
- **تعزيز حبر الخطوط:** استخدام `MORPH_BLACKHAT` للحفاظ على وضوح النصوص والأشكال الدقيقة.
- **مختبر ويب تفاعلي:** ملف `demo/index.html` يعمل مباشرة في المتصفح لضبط نقطة البياض والتباين.
- **تقرير تدقيق Excel:** تصدير ملفات `.xlsx` و `utf-8-sig` `.csv` بمقاييس السطوع والنقاء.

---

## مقتطف من الكود الأساسي

</div>

```python
bg = cv2.morphologyEx(clean_gray, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
bg = cv2.GaussianBlur(bg, (45, 45), 0)
divided = np.clip((gray.astype(np.float32) / np.maximum(bg.astype(np.float32), 1.0)) * 255.0, 0, 255)
blackhat = cv2.morphologyEx(clean_gray, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))).astype(np.float32)
detail = cv2.bilateralFilter(np.clip(divided - blackhat * (stroke_deepen * 0.45), 0, 255).astype(np.uint8), 5, 25, 25)
```

<div dir="rtl">

---

## التشغيل السريع والاختبارات الآلية

</div>

```bash
pip install -r requirements.txt
python diagram_whitener.py --output-dir out
python -m unittest discover -s tests -v
```

<div dir="rtl">

---

## هل ترغب في معاينة مجانية على بياناتك؟

أرسل 1–2 عينة عبر [mrhusiling.github.io](https://mrhusiling.github.io#estimator) أو البريد `mr.husiling@gmail.com` للحصول على **معاينة مجانية من 20 صفاً** قبل الطلب.

</div>
