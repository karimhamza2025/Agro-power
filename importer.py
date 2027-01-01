"""استيراد البيانات من ملفات Excel أو CSV.

المسار: اختيار النوع ← تحميل الملف ← ربط الأعمدة ← معاينة ← استيراد ← تقرير بالنتيجة.
لا يتم حذف أو تعديل أي بيانات موجودة؛ الاستيراد يضيف سجلات جديدة فقط.
"""

import io
import re
from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st

import auth
import constants
import db
import excel_utils
import parties as parties_mod
import payments as payments_mod
import products as products_mod
import transactions as transactions_mod
import ui

AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

# ------------------------------------------------------------------ الأدوات
def norm(value):
    """توحيد النص للمقارنة."""
    if value is None:
        return ""
    text = str(value).replace("\u0640", "").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def key_of(value):
    return norm(value).casefold()


def to_number(value):
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            if pd.isna(value):
                return None
        except Exception:
            pass
        return float(value)
    text = str(value).translate(AR_DIGITS)
    text = text.replace(",", "").replace("٬", "").replace("٫", ".")
    text = re.sub(r"[^\d.\-]", "", text)
    if not text or text in ("-", ".", "-."):
        return None
    try:
        return float(text)
    except Exception:
        return None


def to_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            if 20000 < float(value) < 60000:
                return (datetime(1899, 12, 30) + timedelta(days=int(value))).date()
        except Exception:
            return None
    text = str(value).translate(AR_DIGITS).strip()
    if not text:
        return None
    if re.fullmatch(r"\d{5}", text):
        return (datetime(1899, 12, 30) + timedelta(days=int(text))).date()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d.%m.%Y",
                "%Y-%m-%d %H:%M:%S", "%d/%m/%y", "%d-%m-%y", "%m/%d/%Y"):
        try:
            return datetime.strptime(text[:len(fmt) + 6].strip(), fmt).date()
        except Exception:
            continue
    try:
        return pd.to_datetime(text, dayfirst=True, errors="raise").date()
    except Exception:
        return None


def _blank(value):
    if value is None:
        return True
    if isinstance(value, float) and pd.isna(value):
        return True
    return str(value).strip() == ""


# ------------------------------------------------------------------ المواصفات
PARTY_FIELDS = [
    {"key": "name", "label": "الاسم", "required": True,
     "hints": ["الاسم", "اسم", "اسم العميل", "اسم المورد", "الحساب", "name", "client", "supplier"]},
    {"key": "phone", "label": "الهاتف", "required": False,
     "hints": ["الهاتف", "التليفون", "الموبايل", "تليفون", "رقم الهاتف", "phone", "mobile", "tel"]},
    {"key": "address", "label": "العنوان", "required": False,
     "hints": ["العنوان", "address", "المدينة"]},
    {"key": "notes", "label": "ملاحظات", "required": False,
     "hints": ["ملاحظات", "ملحوظات", "notes", "remark"]},
]

PRODUCT_FIELDS = [
    {"key": "name", "label": "اسم الصنف", "required": True,
     "hints": ["اسم الصنف", "الصنف", "المنتج", "item", "product", "name"]},
    {"key": "unit", "label": "الوحدة", "required": False,
     "hints": ["الوحدة", "وحدة القياس", "unit", "uom"]},
    {"key": "opening_qty", "label": "رصيد افتتاحي", "required": False,
     "hints": ["رصيد افتتاحي", "الرصيد الافتتاحي", "رصيد", "opening", "qty"]},
    {"key": "notes", "label": "ملاحظات", "required": False,
     "hints": ["ملاحظات", "ملحوظات", "notes"]},
]

PERMIT_FIELDS = [
    {"key": "permission_number", "label": "رقم الإذن", "required": True,
     "hints": ["رقم الإذن", "الاذن", "إذن", "رقم", "permit", "no", "number"]},
    {"key": "date", "label": "التاريخ", "required": True,
     "hints": ["التاريخ", "تاريخ", "date", "day"]},
    {"key": "party", "label": "الطرف (عميل أو مورد)", "required": True,
     "hints": ["الطرف", "العميل", "المورد", "اسم العميل", "اسم المورد", "party", "customer", "supplier"]},
    {"key": "product", "label": "الصنف", "required": True,
     "hints": ["الصنف", "اسم الصنف", "المنتج", "item", "product"]},
    {"key": "quantity", "label": "الكمية", "required": True,
     "hints": ["الكمية", "كمية", "qty", "quantity", "العدد"]},
    {"key": "price", "label": "السعر", "required": False,
     "hints": ["السعر", "سعر", "price", "سعر الوحدة"]},
    {"key": "driver", "label": "السائق", "required": False,
     "hints": ["السائق", "اسم السائق", "driver"]},
    {"key": "car", "label": "رقم السيارة", "required": False,
     "hints": ["رقم السيارة", "السيارة", "العربية", "car", "plate"]},
    {"key": "responsible", "label": "المسؤول", "required": False,
     "hints": ["المسؤول", "مسئول", "responsible"]},
    {"key": "notes", "label": "ملاحظات", "required": False,
     "hints": ["ملاحظات", "ملحوظات", "notes"]},
]

PAYMENT_FIELDS = [
    {"key": "date", "label": "التاريخ", "required": True,
     "hints": ["التاريخ", "تاريخ", "date"]},
    {"key": "party", "label": "الطرف (عميل أو مورد)", "required": True,
     "hints": ["الطرف", "العميل", "المورد", "اسم", "party", "customer", "supplier"]},
    {"key": "payment_type", "label": "النوع (وارد / مدفوع)", "required": False,
     "hints": ["النوع", "نوع الحركة", "نوع", "type"]},
    {"key": "amount", "label": "المبلغ", "required": True,
     "hints": ["المبلغ", "مبلغ", "القيمة", "amount", "value"]},
    {"key": "permit", "label": "رقم الإذن (اختياري)", "required": False,
     "hints": ["رقم الإذن", "إذن", "permit"]},
    {"key": "notes", "label": "ملاحظات", "required": False,
     "hints": ["ملاحظات", "ملحوظات", "notes"]},
]

SPECS = {
    "customers": {
        "label": "العملاء",
        "icon": "groups",
        "fields": PARTY_FIELDS,
        "party_type": "عميل",
        "example": [["شركة النور للتصدير", "01000000000", "الإسكندرية", ""]],
        "hint": "سطر لكل عميل. الاسم مطلوب، والباقي اختياري.",
    },
    "suppliers": {
        "label": "الموردون",
        "icon": "local_shipping",
        "fields": PARTY_FIELDS,
        "party_type": "مورد",
        "example": [["مزارع الدلتا", "01111111111", "البحيرة", "مورد رئيسي"]],
        "hint": "سطر لكل مورد. الاسم مطلوب، والباقي اختياري.",
    },
    "products": {
        "label": "الأصناف",
        "icon": "inventory_2",
        "fields": PRODUCT_FIELDS,
        "example": [["برتقال", "كجم", 0, ""]],
        "hint": "سطر لكل صنف. اسم الصنف مطلوب.",
    },
    "in": {
        "label": "أذونات الوارد",
        "icon": "arrow_downward",
        "fields": PERMIT_FIELDS,
        "tx_type": constants.T_IN,
        "example": [["1001", "2026-01-15", "مزارع الدلتا", "برتقال", 300, 8, "أحمد", "1234", "كريم", ""]],
        "hint": "سطر لكل صنف داخل الإذن. نفس رقم الإذن والتاريخ والطرف بيتجمعوا في إذن واحد.",
    },
    "out": {
        "label": "أذونات الصادر",
        "icon": "arrow_upward",
        "fields": PERMIT_FIELDS,
        "tx_type": constants.T_OUT,
        "example": [["2001", "2026-01-16", "شركة النور للتصدير", "برتقال", 50, 10, "محمود", "5678", "كريم", ""]],
        "hint": "سطر لكل صنف داخل الإذن. نفس رقم الإذن والتاريخ والطرف بيتجمعوا في إذن واحد.",
    },
    "payments": {
        "label": "الحركات المالية",
        "icon": "payments",
        "fields": PAYMENT_FIELDS,
        "example": [["2026-01-20", "شركة النور للتصدير", "وارد", 1000, "", "دفعة مقدمة"]],
        "hint": "سطر لكل حركة. اكتب في النوع: وارد (استلمنا) أو مدفوع (دفعنا).",
    },
}


# ------------------------------------------------------------------ قراءة الملف
def read_table(file) -> pd.DataFrame:
    name = (getattr(file, "name", "") or "").lower()
    data = file.getvalue() if hasattr(file, "getvalue") else file.read()
    if name.endswith(".csv"):
        for encoding in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
            try:
                return pd.read_csv(io.BytesIO(data), encoding=encoding)
            except Exception:
                continue
        raise ValueError("تعذر قراءة ملف CSV. جرّب تحويله إلى Excel.")
    return pd.read_excel(io.BytesIO(data))


def guess_mapping(columns, fields):
    mapping = {}
    normalized = {col: key_of(col) for col in columns}
    for field in fields:
        found = None
        for hint in field["hints"]:
            hint_key = key_of(hint)
            for col, col_key in normalized.items():
                if col_key == hint_key:
                    found = col
                    break
            if found:
                break
        if not found:
            for hint in field["hints"]:
                hint_key = key_of(hint)
                for col, col_key in normalized.items():
                    if hint_key and (hint_key in col_key or col_key in hint_key):
                        found = col
                        break
                if found:
                    break
        mapping[field["key"]] = found
    return mapping


# ------------------------------------------------------------------ الاستيراد
def _party_index():
    rows = db.query("SELECT id, name, party_type FROM parties")
    return {key_of(row[1]): {"id": row[0], "name": row[1], "type": row[2]} for row in rows}


def _product_index():
    rows = db.query("SELECT id, name, unit FROM products")
    return {key_of(row[1]): {"id": row[0], "name": row[1], "unit": row[2]} for row in rows}


def _permit_index(tx_type):
    rows = db.query(
        "SELECT permission_number, transaction_date, party_id FROM transactions WHERE transaction_type = %s",
        (tx_type,),
    )
    return {(norm(row[0]), row[1], row[2]) for row in rows}


def _payment_index():
    rows = db.query(
        "SELECT payment_date, party_id, payment_type, amount FROM payments"
    )
    return {(row[0], row[1], row[2], round(float(row[3] or 0), 2)) for row in rows}


def import_parties(df, mapping, party_type, username):
    results = []
    existing = _party_index()
    for position, (_, row) in enumerate(df.iterrows(), start=2):
        name = norm(row.get(mapping["name"])) if mapping.get("name") else ""
        if not name:
            results.append({"row": position, "status": "تم التخطي", "reason": "الاسم فاضي"})
            continue
        if key_of(name) in existing:
            results.append({"row": position, "status": "تم التخطي", "reason": f"الحساب موجود بالفعل: {existing[key_of(name)]['name']}"})
            continue
        phone = norm(row.get(mapping["phone"])) if mapping.get("phone") else ""
        address = norm(row.get(mapping["address"])) if mapping.get("address") else ""
        notes = norm(row.get(mapping["notes"])) if mapping.get("notes") else ""
        try:
            new_id = parties_mod.create_party(name, party_type, phone, address, notes)
            existing[key_of(name)] = {"id": new_id, "name": name, "type": party_type}
            results.append({"row": position, "status": "تم", "reason": f"أضيف: {name}"})
        except Exception as exc:
            results.append({"row": position, "status": "خطأ", "reason": str(exc)[:120]})
    return results


def import_products(df, mapping, username):
    results = []
    existing = _product_index()
    for position, (_, row) in enumerate(df.iterrows(), start=2):
        name = norm(row.get(mapping["name"])) if mapping.get("name") else ""
        if not name:
            results.append({"row": position, "status": "تم التخطي", "reason": "اسم الصنف فاضي"})
            continue
        if key_of(name) in existing:
            results.append({"row": position, "status": "تم التخطي", "reason": f"الصنف موجود بالفعل: {existing[key_of(name)]['name']}"})
            continue
        unit = norm(row.get(mapping["unit"])) if mapping.get("unit") else "كجم"
        opening = to_number(row.get(mapping["opening_qty"])) if mapping.get("opening_qty") else 0
        notes = norm(row.get(mapping["notes"])) if mapping.get("notes") else ""
        try:
            new_id = products_mod.create_product(name, unit or "كجم", opening or 0, notes)
            existing[key_of(name)] = {"id": new_id, "name": name, "unit": unit}
            results.append({"row": position, "status": "تم", "reason": f"أضيف: {name}"})
        except Exception as exc:
            results.append({"row": position, "status": "خطأ", "reason": str(exc)[:120]})
    return results


def import_permits(df, mapping, tx_type, username, create_parties=True, create_products=True):
    results = []
    party_idx = _party_index()
    product_idx = _product_index()
    permit_keys = _permit_index(tx_type)

    groups = {}
    order = []
    for position, (_, row) in enumerate(df.iterrows(), start=2):
        def cell(key):
            column = mapping.get(key)
            return row.get(column) if column else None

        number = norm(cell("permission_number"))
        permit_date = to_date(cell("date"))
        party_name = norm(cell("party"))
        product_name = norm(cell("product"))
        quantity = to_number(cell("quantity"))
        price = to_number(cell("price")) or 0

        problems = []
        if not number:
            problems.append("رقم الإذن فاضي")
        if not permit_date:
            problems.append("التاريخ غير صالح")
        if not party_name:
            problems.append("الطرف فاضي")
        if not product_name:
            problems.append("الصنف فاضي")
        if quantity is None or quantity <= 0:
            problems.append("الكمية غير صالحة")
        if problems:
            results.append({"row": position, "status": "تم التخطي", "reason": "، ".join(problems)})
            continue

        group_key = (number, permit_date, key_of(party_name))
        if group_key not in groups:
            groups[group_key] = {
                "number": number,
                "date": permit_date,
                "party": party_name,
                "driver": norm(cell("driver")),
                "car": norm(cell("car")),
                "responsible": norm(cell("responsible")),
                "notes": norm(cell("notes")),
                "items": [],
                "rows": [],
            }
            order.append(group_key)
        groups[group_key]["items"].append(
            {"product": product_name, "quantity": quantity, "price": price, "value": quantity * price}
        )
        groups[group_key]["rows"].append(position)

    for group_key in order:
        group = groups[group_key]
        party = party_idx.get(key_of(group["party"]))
        if not party:
            if not create_parties:
                for row_number in group["rows"]:
                    results.append({"row": row_number, "status": "تم التخطي", "reason": f"الطرف غير موجود: {group['party']}"})
                continue
            try:
                new_id = parties_mod.create_party(group["party"], "عميل ومورد", "", "", "أضيف أثناء الاستيراد")
                party = {"id": new_id, "name": group["party"], "type": "عميل ومورد"}
                party_idx[key_of(group["party"])] = party
            except Exception as exc:
                for row_number in group["rows"]:
                    results.append({"row": row_number, "status": "خطأ", "reason": str(exc)[:120]})
                continue

        if (norm(group["number"]), group["date"], party["id"]) in permit_keys:
            for row_number in group["rows"]:
                results.append({"row": row_number, "status": "تم التخطي", "reason": f"الإذن رقم {group['number']} مسجل بالفعل"})
            continue

        items = []
        failed = None
        for item in group["items"]:
            product = product_idx.get(key_of(item["product"]))
            if not product:
                if not create_products:
                    failed = f"الصنف غير موجود: {item['product']}"
                    break
                try:
                    new_id = products_mod.create_product(item["product"], "كجم", 0, "أضيف أثناء الاستيراد")
                    product = {"id": new_id, "name": item["product"], "unit": "كجم"}
                    product_idx[key_of(item["product"])] = product
                except Exception as exc:
                    failed = str(exc)[:120]
                    break
            items.append({
                "product_id": product["id"],
                "quantity": item["quantity"],
                "price": item["price"],
                "value": item["value"],
            })

        if failed:
            for row_number in group["rows"]:
                results.append({"row": row_number, "status": "خطأ", "reason": failed})
            continue

        try:
            transactions_mod.create_permit(
                group["date"], group["number"], tx_type, party["id"],
                group["driver"], group["car"], group["responsible"], group["notes"],
                items, username=username,
            )
            permit_keys.add((norm(group["number"]), group["date"], party["id"]))
            total = sum(item["value"] for item in items)
            for row_number in group["rows"]:
                results.append({
                    "row": row_number,
                    "status": "تم",
                    "reason": f"إذن {group['number']} — {party['name']} — {ui.money(total)}",
                })
        except Exception as exc:
            for row_number in group["rows"]:
                results.append({"row": row_number, "status": "خطأ", "reason": str(exc)[:120]})

    return results


def import_payments(df, mapping, username, create_parties=True):
    results = []
    party_idx = _party_index()
    payment_keys = _payment_index()

    for position, (_, row) in enumerate(df.iterrows(), start=2):
        def cell(key):
            column = mapping.get(key)
            return row.get(column) if column else None

        payment_date = to_date(cell("date"))
        party_name = norm(cell("party"))
        amount = to_number(cell("amount"))
        raw_type = norm(cell("payment_type"))
        notes = norm(cell("notes"))
        permit_number = norm(cell("permit"))

        problems = []
        if not payment_date:
            problems.append("التاريخ غير صالح")
        if not party_name:
            problems.append("الطرف فاضي")
        if amount is None or amount <= 0:
            problems.append("المبلغ غير صالح")
        if problems:
            results.append({"row": position, "status": "تم التخطي", "reason": "، ".join(problems)})
            continue

        type_key = key_of(raw_type)
        if type_key in ("مدفوع", "دفع", "صرف", "مدفوعات", "paid", "payment"):
            payment_type = constants.PAY_PAID
        else:
            payment_type = constants.PAY_RECEIVED

        party = party_idx.get(key_of(party_name))
        if not party:
            if not create_parties:
                results.append({"row": position, "status": "تم التخطي", "reason": f"الطرف غير موجود: {party_name}"})
                continue
            try:
                new_id = parties_mod.create_party(party_name, "عميل ومورد", "", "", "أضيف أثناء الاستيراد")
                party = {"id": new_id, "name": party_name}
                party_idx[key_of(party_name)] = party
            except Exception as exc:
                results.append({"row": position, "status": "خطأ", "reason": str(exc)[:120]})
                continue

        dedupe_key = (payment_date, party["id"], payment_type, round(amount, 2))
        if dedupe_key in payment_keys:
            results.append({"row": position, "status": "تم التخطي", "reason": "نفس الحركة مسجلة بالفعل"})
            continue

        permit_id = None
        if permit_number:
            found = db.query(
                "SELECT id FROM transactions WHERE permission_number = %s ORDER BY id DESC LIMIT 1",
                (permit_number,),
            )
            if found:
                permit_id = found[0][0]

        try:
            payments_mod.create_payment(payment_date, party["id"], payment_type, amount, permit_id, notes, username=username)
            payment_keys.add(dedupe_key)
            results.append({
                "row": position,
                "status": "تم",
                "reason": f"{party['name']} — {constants.PAY_LABELS.get(payment_type, payment_type)} — {ui.money(amount)}",
            })
        except Exception as exc:
            results.append({"row": position, "status": "خطأ", "reason": str(exc)[:120]})

    return results


# ------------------------------------------------------------------ الواجهة
FIELD_HELP = {
    "name": "الاسم كما تكتبه في شيتاتك",
    "phone": "رقم التليفون (اختياري)",
    "address": "العنوان (اختياري)",
    "notes": "أي ملاحظات (اختياري)",
    "unit": "الوحدة: كجم، طن، كرتونة، شيكارة...",
    "opening_qty": "الرصيد الموجود حالياً في المخزن (اختياري)",
    "permission_number": "رقم الإذن — الأصناف اللي ليها نفس الرقم والتاريخ والطرف بتتجمع في إذن واحد",
    "date": "التاريخ: 2026-01-15 أو 15/01/2026",
    "party": "اسم العميل أو المورد (لو مش موجود هيتضاف تلقائياً)",
    "product": "اسم الصنف (لو مش موجود هيتضاف تلقائياً)",
    "quantity": "الكمية بالأرقام",
    "price": "سعر الوحدة (اختياري، لو فاضي يتحسب صفر)",
    "driver": "اسم السائق (اختياري)",
    "car": "رقم السيارة (اختياري)",
    "responsible": "اسم المسؤول (اختياري)",
    "payment_type": "وارد = فلوس استلمناها، مدفوع = فلوس دفعناها (لو فاضي يتحسب وارد)",
    "amount": "المبلغ بالأرقام",
    "permit": "رقم الإذن المرتبط بالحركة (اختياري)",
}

BULK_SHEETS = [
    ("العملاء", "customers"),
    ("الموردون", "suppliers"),
    ("الأصناف", "products"),
    ("أذونات الواردة", "in"),
    ("أذونات الصادرة", "out"),
    ("الفلوس", "payments"),
]

BULK_ORDER = {"customers": 1, "suppliers": 2, "products": 3, "in": 4, "out": 5, "payments": 6}


def detect_sheet_spec(sheet_name):
    key = key_of(sheet_name)
    if not key:
        return None
    if "عملا" in key or "customer" in key or "client" in key:
        return "customers"
    if "مورد" in key or "supplier" in key or "vendor" in key:
        return "suppliers"
    if ("فلوس" in key or "مالي" in key or "مدفوع" in key or "دفع" in key
            or "pay" in key or "cash" in key or "money" in key):
        return "payments"
    if "صنف" in key or "أصناف" in key or "اصناف" in key or "item" in key or "product" in key:
        return "products"
    if "صادر" in key or "out" in key:
        return "out"
    if "وارد" in key or "in" in key:
        return "in"
    return None


def _notes_rows():
    rows = []
    for sheet_name, kind in BULK_SHEETS:
        spec = SPECS[kind]
        for field in spec["fields"]:
            help_text = FIELD_HELP.get(field["key"], "")
            if kind == "products" and field["key"] == "name":
                help_text = "اسم الصنف"
            rows.append([sheet_name, field["label"], "مطلوب" if field["required"] else "اختياري", help_text])
    return rows


def template_workbook_bytes():
    sheets = []
    for sheet_name, kind in BULK_SHEETS:
        spec = SPECS[kind]
        # بدون سطر مثال: أي سطر في الملف بيتستورد كسجل حقيقي، فمنسيب الشيت فاضي
        sheets.append((sheet_name, [f["label"] for f in spec["fields"]], None))
    return excel_utils.workbook_template(
        sheets,
        notes_title="طريقة الاستخدام",
        notes_headers=["الشيت", "العمود", "مطلوب؟", "الوصف"],
        notes_rows=_notes_rows(),
    )


def _template_bytes(spec):
    headers = [field["label"] for field in spec["fields"]]
    return excel_utils.template_xlsx(spec["label"], headers, spec.get("example", []))


def run_import(kind, df, mapping, username, create_parties=True, create_products=True):
    if kind in ("customers", "suppliers"):
        return import_parties(df, mapping, SPECS[kind]["party_type"], username)
    if kind == "products":
        return import_products(df, mapping, username)
    if kind in ("in", "out"):
        return import_permits(df, mapping, SPECS[kind]["tx_type"], username, create_parties, create_products)
    return import_payments(df, mapping, username, create_parties)


def _missing_required(spec, mapping):
    return [f["label"] for f in spec["fields"] if f["required"] and not mapping.get(f["key"])]


def _mapping_widgets(kind, df, prefix):
    spec = SPECS[kind]
    guessed = guess_mapping(list(df.columns), spec["fields"])
    options = ["— غير موجود —"] + list(df.columns)
    mapping = {}
    columns = st.columns(2)
    for index, field in enumerate(spec["fields"]):
        with columns[index % 2]:
            default = guessed.get(field["key"])
            default_index = options.index(default) if default in options else 0
            label = field["label"] + (" *" if field["required"] else "")
            choice = st.selectbox(label, options, index=default_index, key=f"{prefix}_{field['key']}")
            mapping[field["key"]] = None if choice == "— غير موجود —" else choice
    return mapping


def _preview_frame(spec, df, mapping):
    return pd.DataFrame({
        field["label"]: df[mapping[field["key"]]] if mapping.get(field["key"]) else ""
        for field in spec["fields"]
    })


def _results_block(results, label=""):
    imported = sum(1 for r in results if r["status"] == "تم")
    skipped = sum(1 for r in results if r["status"] == "تم التخطي")
    failed = sum(1 for r in results if r["status"] == "خطأ")
    col1, col2, col3 = st.columns(3)
    col1.metric("تم استيرادها", imported)
    col2.metric("تم تخطيها", skipped)
    col3.metric("أخطاء", failed)
    if results:
        st.dataframe(pd.DataFrame(results), hide_index=True)
    if imported:
        st.success(f"خلاص، {imported} سجل اتسجلوا{(' من ' + label) if label else ''}.")


def _bulk_ui():
    st.download_button(
        "تحميل النموذج الفارغ (كل الأنواع)",
        data=template_workbook_bytes(),
        file_name="نموذج_استيراد_اجرو_باور.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="tpl_bulk",
    )
    st.caption("النموذج فيه شيت لكل نوع، وسطر مثال رمادي في كل شيت، وشيت أخير اسمه «طريقة الاستخدام» بيشرح كل عمود.")

    file = st.file_uploader("ارفع الملف الشامل (Excel بعدة شيتات)", type=["xlsx", "xls"], key="bulk_upload")
    if not file:
        return

    try:
        sheets = pd.read_excel(io.BytesIO(file.getvalue()), sheet_name=None)
    except Exception as exc:
        st.error(f"تعذر قراءة الملف: {exc}")
        return

    detected = []
    ignored = []
    for sheet_name, frame in sheets.items():
        frame = frame.dropna(how="all")
        kind = detect_sheet_spec(sheet_name)
        if not kind or frame.empty:
            ignored.append(sheet_name)
            continue
        detected.append((sheet_name, kind, frame))

    if not detected:
        st.error("مفيش شيت معروف في الملف. سمّي الشيتات: العملاء، الموردون، الأصناف، أذونات الواردة، أذونات الصادرة، الفلوس.")
        return

    detected.sort(key=lambda item: BULK_ORDER.get(item[1], 99))
    summary = pd.DataFrame([
        {"الشيت": name, "النوع": SPECS[kind]["label"], "عدد الصفوف": len(frame)}
        for name, kind, frame in detected
    ])
    st.success(f"تم قراءة {len(detected)} شيت من الملف.")
    st.dataframe(summary, hide_index=True)
    if ignored:
        st.caption("شيتات هتتجاهل: " + "، ".join(ignored))

    ui.section("view_column", "مراجعة الشيتات وربط الأعمدة")
    mappings = {}
    all_ok = True
    for sheet_name, kind, frame in detected:
        spec = SPECS[kind]
        with st.expander(f"{sheet_name} — {len(frame)} صف", expanded=False):
            mapping = _mapping_widgets(kind, frame, f"bm_{sheet_name}")
            mappings[sheet_name] = mapping
            missing = _missing_required(spec, mapping)
            if missing:
                all_ok = False
                st.error("لازم تربط: " + "، ".join(missing))
            st.dataframe(_preview_frame(spec, frame, mapping).head(6), hide_index=True)

    st.warning("الاستيراد بيضيف سجلات جديدة فقط، ومش بيعدل أو يمسح أي حاجة موجودة. الصفوف المكررة بتتخطى.")
    if st.button("استيراد الملف كله", type="primary", key="bulk_run", disabled=not all_ok):
        username = (auth.current_user() or {}).get("username", "")
        all_results = []
        with st.spinner("جاري الاستيراد..."):
            for sheet_name, kind, frame in detected:
                results = run_import(kind, frame, mappings[sheet_name], username)
                for item in results:
                    item["الشيت"] = sheet_name
                all_results.extend(results)
                db.log_action(username, "استيراد بيانات", f"{sheet_name}: {len(results)} صف")
        st.divider()
        ui.section("task_alt", "نتيجة الاستيراد")
        _results_block(all_results)
        st.dataframe(
            pd.DataFrame(all_results)[["الشيت", "row", "status", "reason"]].rename(
                columns={"row": "الصف", "status": "الحالة", "reason": "التفاصيل"}
            ),
            hide_index=True,
        )


def _single_ui():
    kind = st.selectbox(
        "نوع البيانات",
        list(SPECS.keys()),
        format_func=lambda key: SPECS[key]["label"],
        key="import_kind",
    )
    spec = SPECS[kind]
    st.caption(spec["hint"])

    col1, col2 = st.columns([1, 2])
    with col1:
        st.download_button(
            "تحميل نموذج Excel",
            data=_template_bytes(spec),
            file_name=f"نموذج_{spec['label']}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"tpl_{kind}",
        )
    with col2:
        st.info("النموذج فيه أسماء الأعمدة المطلوبة وسطر مثال. املأه بنفس الترتيب، أو حمّل ملفك القديم كما هو واربط الأعمدة في الخطوة اللي بعدها.")

    file = st.file_uploader("ارفع الملف (Excel أو CSV)", type=["xlsx", "xls", "csv"], key=f"upload_{kind}")
    if not file:
        return

    try:
        df = read_table(file)
    except Exception as exc:
        st.error(f"تعذر قراءة الملف: {exc}")
        return

    df = df.dropna(how="all")
    if df.empty:
        st.warning("الملف فاضي.")
        return

    st.success(f"تم قراءة الملف: {len(df)} صف و{len(df.columns)} عمود.")
    st.dataframe(df.head(5), hide_index=True)

    st.divider()
    ui.section("view_column", "ربط الأعمدة")
    st.caption("اختار من ملفك العمود اللي يقابل كل خانة. اللي مش موجود سيبه فاضي.")
    mapping = _mapping_widgets(kind, df, f"map_{kind}")

    missing = _missing_required(spec, mapping)
    if missing:
        st.error("لازم تربط الخانات الإجبارية: " + "، ".join(missing))
        return

    st.divider()
    ui.section("table_view", "معاينة")
    preview = _preview_frame(spec, df, mapping)
    st.dataframe(preview.head(10), hide_index=True)
    st.caption(f"معاينة أول {min(10, len(preview))} صف من {len(preview)}.")

    if kind in ("in", "out", "payments"):
        col1, col2 = st.columns(2)
        with col1:
            create_parties = st.checkbox("إضافة الأطراف الجديدة تلقائياً", value=True, key=f"cp_{kind}")
        with col2:
            create_products = (
                st.checkbox("إضافة الأصناف الجديدة تلقائياً", value=True, key=f"cpr_{kind}")
                if kind in ("in", "out") else True
            )
    else:
        create_parties = True
        create_products = True

    st.warning("الاستيراد بيضيف سجلات جديدة فقط. مفيش أي بيانات موجودة هتتغير أو تتشال.")

    if st.button("بدء الاستيراد", type="primary", key=f"run_{kind}"):
        username = (auth.current_user() or {}).get("username", "")
        with st.spinner("جاري الاستيراد..."):
            results = run_import(kind, df, mapping, username, create_parties, create_products)
        imported = sum(1 for r in results if r["status"] == "تم")
        skipped = sum(1 for r in results if r["status"] == "تم التخطي")
        failed = sum(1 for r in results if r["status"] == "خطأ")
        db.log_action(username, "استيراد بيانات", f"{spec['label']}: تم {imported} / تخطي {skipped} / خطأ {failed}")
        st.divider()
        ui.section("task_alt", "نتيجة الاستيراد")
        _results_block(results)


def show():
    ui.page_header("upload_file", "استيراد البيانات", "حمّل أذوناتك وحركاتك القديمة من Excel بدل الإدخال اليدوي")

    if not auth.can("add"):
        st.error("الاستيراد يحتاج صلاحية إضافة أو تعديل. راجع مدير النظام.")
        return

    mode = st.radio(
        "طريقة الاستيراد",
        ["ملف شامل (كل الأنواع)", "ملف نوع واحد"],
        horizontal=True,
        key="import_mode",
    )

    if mode.startswith("ملف شامل"):
        _bulk_ui()
    else:
        _single_ui()
