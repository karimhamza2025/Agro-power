"""توليد ملفات PDF بالعربية (يعمل على ويندوز وعلى السيرفر)."""

import io
import os
import xml.sax.saxutils

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape as landscape_page
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FONT = "NotoNaskh"
FONT_BOLD = "NotoNaskh-Bold"

_BASE = os.path.dirname(os.path.abspath(__file__))
_registered = False


def _font_candidates(bold=False):
    names = (
        ["DejaVuSans-Bold.ttf", "Amiri-Bold.ttf", "NotoNaskhArabic-Bold.ttf"]
        if bold
        else ["DejaVuSans.ttf", "Amiri-Regular.ttf", "NotoNaskhArabic-Regular.ttf"]
    )
    folders = [
        os.path.join(_BASE, "fonts"),
        _BASE,
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/noto",
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/amiri",
        r"C:\Windows\Fonts",
    ]
    for folder in folders:
        for name in names:
            path = os.path.join(folder, name)
            if os.path.exists(path):
                return path
    return None


def _register_fonts():
    global _registered
    if _registered:
        return True
    regular = _font_candidates(False)
    bold = _font_candidates(True) or regular
    if not regular:
        return False
    pdfmetrics.registerFont(TTFont(FONT, regular))
    pdfmetrics.registerFont(TTFont(FONT_BOLD, bold))
    _registered = True
    return True


_DROP_RANGES = (
    (0x1F000, 0x1FAFF),  # رموز تعبيرية
    (0x2600, 0x27BF),    # رموز وعلامات
    (0x2B00, 0x2BFF),
    (0x2190, 0x21FF),
    (0x25A0, 0x25FF),
    (0xFE00, 0xFE0F),    # محددات الشكل
    (0x200D, 0x200D),
    (0x200E, 0x200F),
    (0x202A, 0x202E),
)


def _clean(text):
    """إزالة الرموز التعبيرية التي لا تدعمها خطوط PDF."""
    result = []
    for char in str(text):
        code = ord(char)
        if any(low <= code <= high for low, high in _DROP_RANGES):
            continue
        result.append(char)
    return "".join(result).strip()


def shape(text):
    """تشكيل الحروف العربية وترتيبها للعرض."""
    if text is None:
        return ""
    text = _clean(text)
    try:
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def _escape(text):
    return xml.sax.saxutils.escape(str(text))


def _wrap(text, max_chars):
    words = str(text).split()
    if not words:
        return [""]
    lines, current = [], ""
    for word in words:
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= max_chars:
            current = current + " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _rich(text, max_chars):
    """يحوّل نصاً إلى سطور مشكّلة جاهزة للعرض داخل خلية."""
    return "<br/>".join(_escape(shape(line)) for line in _wrap(text, max_chars))


def _col_widths(headers, rows, available):
    weights = []
    for index, header in enumerate(headers):
        longest = len(str(header))
        for row in rows[:80]:
            if index < len(row):
                longest = max(longest, min(len(str(row[index])), 30))
        weights.append(max(longest, 6))
    total = float(sum(weights)) or 1.0
    return [available * weight / total for weight in weights]


def table_pdf(title, headers, rows, subtitle="", footers=None, landscape=True, size=8.5):
    """يرجع ملف PDF كبايتات: جدول عربي من اليمين لليسار."""
    buffer = io.BytesIO()
    if not _register_fonts():
        return None

    pagesize = landscape_page(A4) if landscape else A4
    doc = SimpleDocTemplate(
        buffer,
        pagesize=pagesize,
        rightMargin=9 * mm,
        leftMargin=9 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
        title=title,
    )
    available = pagesize[0] - 18 * mm

    title_style = ParagraphStyle("title", fontName=FONT_BOLD, fontSize=15, leading=20, alignment=1, spaceAfter=2)
    sub_style = ParagraphStyle("sub", fontName=FONT, fontSize=9, leading=13, alignment=1, textColor=colors.grey)

    story = [Paragraph(_rich(title, 90), title_style)]
    if subtitle:
        story.append(Paragraph(_rich(subtitle, 120), sub_style))
    story.append(Spacer(1, 6))

    # الجدول من اليمين لليسار: نعكس ترتيب الأعمدة
    rev_headers = list(reversed(headers))
    rev_rows = [list(reversed(list(row) + [""] * (len(headers) - len(row)))) for row in rows]
    widths = _col_widths(rev_headers, rev_rows, available)

    # عدد الحروف المناسب لكل عمود على أساس عرضه
    chars = [max(4, int(width / (size * 0.52))) for width in widths]

    def cell(text, index, bold=False, white=False):
        style = ParagraphStyle(
            "c",
            fontName=FONT_BOLD if bold else FONT,
            fontSize=size,
            leading=size + 3.2,
            alignment=2,
            textColor=colors.white if white else colors.black,
        )
        return Paragraph(_rich(text, chars[index]), style)

    data = [[cell(header, index, bold=True, white=True) for index, header in enumerate(rev_headers)]]
    for row in rev_rows:
        data.append([cell(value, index) for index, value in enumerate(row)])

    footer_count = 0
    if footers:
        for footer in footers:
            rev_footer = list(reversed(list(footer) + [""] * (len(headers) - len(footer))))
            data.append([cell(value, index, bold=True) for index, value in enumerate(rev_footer)])
            footer_count += 1

    table = Table(data, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4e79")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b0b0b0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS", (0, 1), (-1, max(1, len(data) - footer_count - 1)), [colors.white, colors.HexColor("#f2f6fa")]),
    ]
    if footer_count:
        style.append(("BACKGROUND", (0, len(data) - footer_count), (-1, -1), colors.HexColor("#e8eef5")))
    table.setStyle(TableStyle(style))
    story.append(table)
    doc.build(story)
    return buffer.getvalue()


def paragraphs_pdf(title, blocks, landscape=False, size=11, footer=""):
    """PDF نصي مرتب: blocks قائمة من (نص, نوع) والنوع h2 لعنوان فرعي."""
    buffer = io.BytesIO()
    if not _register_fonts():
        return None
    pagesize = landscape_page(A4) if landscape else A4
    doc = SimpleDocTemplate(
        buffer,
        pagesize=pagesize,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=12 * mm,
        bottomMargin=14 * mm,
        title=title,
    )
    h1 = ParagraphStyle("h1", fontName=FONT_BOLD, fontSize=17, leading=23, alignment=1, spaceAfter=10)
    h2 = ParagraphStyle(
        "h2", fontName=FONT_BOLD, fontSize=12, leading=17, alignment=2,
        spaceBefore=7, spaceAfter=2, textColor=colors.HexColor("#1f4e79"),
    )
    body = ParagraphStyle("body", fontName=FONT, fontSize=size, leading=size + 5, alignment=2, spaceAfter=3)
    small = ParagraphStyle("small", fontName=FONT, fontSize=8.5, leading=12, alignment=2, textColor=colors.grey)
    story = [Paragraph(_rich(title, 60), h1)]
    for text, kind in blocks:
        style = h2 if kind == "h2" else body
        story.append(Paragraph(_rich(text, 95 if kind == "h2" else 110), style))
    if footer:
        story.append(Spacer(1, 8))
        story.append(Paragraph(_rich(footer, 110), small))
    doc.build(story)
    return buffer.getvalue()
