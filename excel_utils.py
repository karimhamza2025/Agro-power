"""توليد ملفات Excel (تقارير + نسخة احتياطية)."""

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _fill_sheet(ws, headers, rows, title=None):
    ws.sheet_view.rightToLeft = True
    start_row = 1
    if title:
        ws.cell(row=1, column=1, value=title).font = Font(bold=True, size=13)
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(1, len(headers)))
        ws.cell(row=1, column=1).alignment = Alignment(horizontal="right")
        start_row = 3

    for index, header in enumerate(headers, start=1):
        cell = ws.cell(row=start_row, column=index, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER

    for offset, row in enumerate(rows, start=1):
        for index, value in enumerate(row, start=1):
            cell = ws.cell(row=start_row + offset, column=index, value=value)
            cell.alignment = Alignment(horizontal="right", vertical="center", wrap_text=False)
            cell.border = BORDER
            if isinstance(value, (int, float)):
                cell.number_format = "#,##0.00"

    for index, header in enumerate(headers, start=1):
        width = max(10, min(38, len(str(header)) + 6))
        for row in rows[:200]:
            if index - 1 < len(row):
                width = max(width, min(38, len(str(row[index - 1])) + 2))
        ws.column_dimensions[get_column_letter(index)].width = width

    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)


def table_xlsx(sheet_name, headers, rows, title=None):
    """ملف Excel بجدول واحد، وإرجاع البايتات."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = (sheet_name or "تقرير")[:31]
    _fill_sheet(sheet, headers, rows, title=title)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def multi_sheet_xlsx(sheets):
    """sheets: قائمة من (اسم الورقة, العناوين, الصفوف)."""
    workbook = Workbook()
    workbook.remove(workbook.active)
    for name, headers, rows in sheets:
        sheet = workbook.create_sheet(title=str(name)[:31])
        _fill_sheet(sheet, headers, rows)
    if not workbook.worksheets:
        workbook.create_sheet(title="فارغ")
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def template_xlsx(sheet_name, headers, examples=None):
    """نموذج فارغ للاستيراد: صف عناوين + سطر مثال."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = (sheet_name or "نموذج")[:31]
    sheet.sheet_view.rightToLeft = True

    for index, header in enumerate(headers, start=1):
        cell = sheet.cell(row=1, column=index, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER

    for offset, row in enumerate(examples or [], start=2):
        for index, value in enumerate(row, start=1):
            cell = sheet.cell(row=offset, column=index, value=value)
            cell.alignment = Alignment(horizontal="right", vertical="center")
            cell.border = BORDER

    for index, header in enumerate(headers, start=1):
        width = max(14, min(34, len(str(header)) + 8))
        sheet.column_dimensions[get_column_letter(index)].width = width

    sheet.freeze_panes = "A2"
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def workbook_template(sheets, notes_title="طريقة الاستخدام", notes_headers=None, notes_rows=None):
    """نموذج متعدد الأوراق: كل ورقة عناوين + سطر مثال، وورقة أخيرة فيها الشرح."""
    workbook = Workbook()
    workbook.remove(workbook.active)
    for name, headers, example in sheets:
        sheet = workbook.create_sheet(title=str(name)[:31])
        sheet.sheet_view.rightToLeft = True
        for index, header in enumerate(headers, start=1):
            cell = sheet.cell(row=1, column=index, value=header)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = BORDER
        for index, value in enumerate(example or [], start=1):
            cell = sheet.cell(row=2, column=index, value=value)
            cell.font = Font(color="9AA3AF", italic=True)
            cell.alignment = Alignment(horizontal="right", vertical="center")
            cell.border = BORDER
        for index, header in enumerate(headers, start=1):
            sheet.column_dimensions[get_column_letter(index)].width = max(14, min(34, len(str(header)) + 8))
        sheet.freeze_panes = "A2"

    if notes_headers and notes_rows:
        notes = workbook.create_sheet(title=notes_title[:31])
        notes.sheet_view.rightToLeft = True
        for index, header in enumerate(notes_headers, start=1):
            cell = notes.cell(row=1, column=index, value=header)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = BORDER
        for offset, row in enumerate(notes_rows, start=2):
            for index, value in enumerate(row, start=1):
                cell = notes.cell(row=offset, column=index, value=value)
                cell.alignment = Alignment(horizontal="right", vertical="top", wrap_text=True)
                cell.border = BORDER
        for index, width in enumerate([18, 22, 10, 60], start=1):
            notes.column_dimensions[get_column_letter(index)].width = width
        notes.freeze_panes = "A2"

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
