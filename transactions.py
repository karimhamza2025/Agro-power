"""الأذونات: الوارد والصادر."""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

import auth
import constants
import db
import parties as parties_mod
import pdf_utils
import products as products_mod
import ui

PERMIT_SQL = """
SELECT t.id, t.transaction_date, t.permission_number, t.transaction_type, t.party_id,
       p.name AS party_name, t.driver_name, t.car_number, t.responsible_person, t.notes,
       COUNT(ti.id) AS items_count, COALESCE(SUM(ti.value), 0) AS total
FROM transactions t
JOIN parties p ON p.id = t.party_id
LEFT JOIN transaction_items ti ON ti.transaction_id = t.id
WHERE t.transaction_type = %s
"""


def list_permits(transaction_type, search="", date_from=None, date_to=None, limit=300):
    sql = PERMIT_SQL
    params = [transaction_type]
    if search.strip():
        sql += " AND (t.permission_number ILIKE %s OR p.name ILIKE %s)"
        params += ["%" + search.strip() + "%", "%" + search.strip() + "%"]
    if date_from:
        sql += " AND t.transaction_date >= %s"
        params.append(date_from)
    if date_to:
        sql += " AND t.transaction_date <= %s"
        params.append(date_to)
    sql += " GROUP BY t.id, p.name ORDER BY t.transaction_date DESC, t.id DESC LIMIT %s"
    params.append(limit)
    return db.query_dict(sql, tuple(params))


def get_permit(permit_id):
    if not permit_id:
        return None
    rows = db.query_dict(
        "SELECT t.*, p.name AS party_name FROM transactions t "
        "JOIN parties p ON p.id = t.party_id WHERE t.id = %s",
        (permit_id,),
    )
    if not rows:
        return None
    permit = dict(rows[0])
    items = db.query_dict(
        "SELECT ti.id, ti.product_id, pr.name AS product_name, pr.unit, ti.quantity, ti.price, ti.value "
        "FROM transaction_items ti JOIN products pr ON pr.id = ti.product_id "
        "WHERE ti.transaction_id = %s ORDER BY ti.id",
        (permit_id,),
    )
    permit["items"] = [dict(item) for item in items]
    permit["total"] = sum(float(item["value"] or 0) for item in items)
    return permit


def create_permit(transaction_date, permission_number, transaction_type, party_id,
                  driver_name, car_number, responsible_person, notes, items, username=""):
    with db.cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO transactions (transaction_date, permission_number, transaction_type, party_id, "
            "driver_name, car_number, responsible_person, notes, created_by) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (transaction_date, permission_number, transaction_type, party_id,
             driver_name, car_number, responsible_person, notes, username),
        )
        permit_id = cur.fetchone()[0]
        for item in items:
            cur.execute(
                "INSERT INTO transaction_items (transaction_id, product_id, quantity, price, value) "
                "VALUES (%s, %s, %s, %s, %s)",
                (permit_id, item["product_id"], item["quantity"], item["price"], item["value"]),
            )
    return permit_id


def update_permit(permit_id, transaction_date, permission_number, transaction_type, party_id,
                  driver_name, car_number, responsible_person, notes, items):
    with db.cursor(commit=True) as cur:
        cur.execute(
            "UPDATE transactions SET transaction_date = %s, permission_number = %s, transaction_type = %s, "
            "party_id = %s, driver_name = %s, car_number = %s, responsible_person = %s, notes = %s, "
            "updated_at = now() WHERE id = %s",
            (transaction_date, permission_number, transaction_type, party_id,
             driver_name, car_number, responsible_person, notes, permit_id),
        )
        cur.execute("DELETE FROM transaction_items WHERE transaction_id = %s", (permit_id,))
        for item in items:
            cur.execute(
                "INSERT INTO transaction_items (transaction_id, product_id, quantity, price, value) "
                "VALUES (%s, %s, %s, %s, %s)",
                (permit_id, item["product_id"], item["quantity"], item["price"], item["value"]),
            )


def delete_permit(permit_id):
    db.execute("DELETE FROM transactions WHERE id = %s", (permit_id,))


def permit_pdf(permit):
    headers = ["م", "الصنف", "الوحدة", "الكمية", "السعر", "القيمة"]
    rows = []
    for index, item in enumerate(permit["items"], start=1):
        rows.append([
            index,
            item["product_name"],
            item["unit"],
            ui.qty(item["quantity"]),
            ui.money(item["price"]),
            ui.money(item["value"]),
        ])
    subtitle = (
        f"رقم الإذن: {permit['permission_number']}   |   التاريخ: {ui.fmt_date(permit['transaction_date'])}   |   "
        f"الطرف: {permit['party_name']}   |   السائق: {permit['driver_name'] or '-'}   |   "
        f"السيارة: {permit['car_number'] or '-'}"
    )
    footers = [["", "الإجمالي", "", "", "", ui.money(permit["total"])]]
    title = f"{constants.T_LABELS.get(permit['transaction_type'], permit['transaction_type'])} — إذن رقم {permit['permission_number']}"
    return pdf_utils.table_pdf(title, headers, rows, subtitle=subtitle, footers=footers, landscape=False, size=9)


def _basket(transaction_type, products):
    """قسم أصناف الإذن: إضافة، عرض، حذف."""
    basket_key = f"basket_{transaction_type}"
    if basket_key not in st.session_state:
        st.session_state[basket_key] = []
    basket = st.session_state[basket_key]

    ui.section("inventory_2", "أصناف الإذن")
    product_map = {f"{row[1]} ({row[2]})": (row[0], row[1], row[2]) for row in products}
    labels = list(product_map.keys())

    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        chosen = st.selectbox("الصنف", labels, key=f"item_product_{transaction_type}")
    with col2:
        quantity = st.number_input("الكمية", min_value=0.0, step=1.0, format="%.3f", key=f"item_qty_{transaction_type}")
    with col3:
        price = st.number_input("السعر", min_value=0.0, step=0.01, format="%.2f", key=f"item_price_{transaction_type}")

    st.caption(f"قيمة الصنف: {ui.money((quantity or 0) * (price or 0))}")

    if st.button("إضافة الصنف", key=f"add_item_{transaction_type}"):
        if quantity <= 0:
            st.error("من فضلك أدخل كمية أكبر من صفر.")
        else:
            product_id, product_name, unit = product_map[chosen]
            existing = next((item for item in basket if item["product_id"] == product_id), None)
            if existing:
                existing["quantity"] = float(existing["quantity"]) + float(quantity)
                existing["price"] = float(price)
                existing["value"] = existing["quantity"] * existing["price"]
                st.info("الصنف موجود بالفعل، تم تجميع الكمية مع السطر الموجود.")
            else:
                basket.append({
                    "product_id": product_id,
                    "product_name": product_name,
                    "unit": unit,
                    "quantity": float(quantity),
                    "price": float(price),
                    "value": float(quantity) * float(price),
                })
            st.session_state[basket_key] = basket
            st.rerun()

    if not basket:
        st.info("لم تتم إضافة أي أصناف للإذن بعد.")
        return 0.0

    total = 0.0
    for index, item in enumerate(list(basket)):
        col1, col2 = st.columns([7, 1])
        with col1:
            st.write(
                f"**{index + 1}. {item['product_name']}** | الوحدة: {item['unit']} | "
                f"الكمية: {ui.qty(item['quantity'])} | السعر: {ui.money(item['price'])} | "
                f"القيمة: {ui.money(item['value'])}"
            )
        with col2:
            if st.button("حذف", key=f"del_item_{transaction_type}_{index}"):
                basket.pop(index)
                st.session_state[basket_key] = basket
                st.rerun()
        total += float(item["value"])

    st.markdown(f"### إجمالي الإذن: {ui.money(total)}")
    return total


def show(transaction_type):
    is_in = transaction_type == constants.T_IN
    ui.page_header(
        "arrow_downward" if is_in else "arrow_upward",
        constants.T_LABELS.get(transaction_type, transaction_type),
        "أذونات إدخال الأصناف" if is_in else "أذونات خروج الأصناف",
    )

    parties = parties_mod.party_options()
    products = products_mod.product_options()

    if not parties:
        st.warning("يجب تسجيل عميل أو مورد أولاً.")
        return
    if not products:
        st.warning("يجب تسجيل صنف أولاً.")
        return

    basket_key = f"basket_{transaction_type}"
    edit_id = st.session_state.get("edit_tx_id")
    permit = get_permit(edit_id) if edit_id else None

    if permit and permit["transaction_type"] != transaction_type:
        st.info("الإذن المفتوح للتعديل موجود في الصفحة الأخرى.")
        st.session_state.pop("edit_tx_id", None)
        permit = None
        edit_id = None

    if permit and st.session_state.get("basket_loaded_for") != edit_id:
        st.session_state[basket_key] = [
            {
                "product_id": item["product_id"],
                "product_name": item["product_name"],
                "unit": item["unit"],
                "quantity": float(item["quantity"]),
                "price": float(item["price"]),
                "value": float(item["value"]),
            }
            for item in permit["items"]
        ]
        st.session_state["basket_loaded_for"] = edit_id

    generation = st.session_state.get("tx_form_gen", 0)
    suffix = f"{edit_id if edit_id else 'new'}_{generation}"
    party_names = [row[1] for row in parties]
    party_ids = [row[0] for row in parties]

    if permit:
        st.info(f"أنت تعدّل إذن رقم **{permit['permission_number']}** — بعد الحفظ سيتم تحديث البيانات.")

    ui.section("receipt_long", "بيانات الإذن")
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        party_index = party_ids.index(permit["party_id"]) if permit and permit["party_id"] in party_ids else 0
        selected_party = st.selectbox("العميل / المورد", party_names, index=party_index, key=f"tx_party_{suffix}")
    with col2:
        permission_number = st.text_input(
            "رقم الإذن", value=(permit["permission_number"] if permit else ""), key=f"tx_number_{suffix}"
        )
    with col3:
        permit_date = st.date_input(
            "التاريخ",
            value=(permit["transaction_date"] if permit else date.today()),
            format="DD/MM/YYYY",
            key=f"tx_date_{suffix}",
        )

    col1, col2, col3 = st.columns(3)
    with col1:
        driver_name = st.text_input("اسم السائق", value=(permit["driver_name"] or "" if permit else ""), key=f"tx_driver_{suffix}")
    with col2:
        car_number = st.text_input("رقم السيارة", value=(permit["car_number"] or "" if permit else ""), key=f"tx_car_{suffix}")
    with col3:
        responsible_person = st.text_input(
            "اسم المسؤول", value=(permit["responsible_person"] or "" if permit else ""), key=f"tx_resp_{suffix}"
        )
    notes = st.text_area("ملاحظات", value=(permit["notes"] or "" if permit else ""), key=f"tx_notes_{suffix}")

    st.divider()
    total = _basket(transaction_type, products)
    st.divider()

    col_save, col_cancel = st.columns([2, 1])
    with col_save:
        if st.button("حفظ الإذن" if not permit else "حفظ التعديل", type="primary", key=f"save_tx_{suffix}"):
            basket = st.session_state.get(basket_key, [])
            if not permission_number.strip():
                st.error("من فضلك أدخل رقم الإذن.")
            elif not basket:
                st.error("من فضلك أضف صنفاً واحداً على الأقل.")
            else:
                party_id = party_ids[party_names.index(selected_party)]
                if permit:
                    auth.require("edit")
                    update_permit(permit["id"], permit_date, permission_number.strip(), transaction_type,
                                  party_id, driver_name, car_number, responsible_person, notes, basket)
                    db.log_action(auth.current_user()["username"], "تعديل إذن", permission_number)
                    st.session_state.pop("edit_tx_id", None)
                    st.session_state.pop("basket_loaded_for", None)
                    st.session_state[basket_key] = []
                    st.session_state["tx_form_gen"] = generation + 1
                    st.success("تم تحديث الإذن")
                else:
                    auth.require("add")
                    create_permit(permit_date, permission_number.strip(), transaction_type, party_id,
                                  driver_name, car_number, responsible_person, notes, basket,
                                  username=auth.current_user()["username"])
                    db.log_action(auth.current_user()["username"], "حفظ إذن", permission_number)
                    st.session_state[basket_key] = []
                    st.session_state["tx_form_gen"] = generation + 1
                    st.success("تم حفظ الإذن بالكامل")
                st.rerun()
    with col_cancel:
        if permit and st.button("إلغاء التعديل", key=f"cancel_tx_{suffix}"):
            st.session_state.pop("edit_tx_id", None)
            st.session_state.pop("basket_loaded_for", None)
            st.session_state[basket_key] = []
            st.rerun()

    st.divider()
    ui.section("table_rows", "الأذونات المسجلة")

    with st.expander("بحث وتصفية", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            search = st.text_input("بحث برقم الإذن أو الطرف", key=f"tx_search_{transaction_type}")
        with col2:
            date_from = st.date_input("من تاريخ", value=None, format="DD/MM/YYYY", key=f"tx_from_{transaction_type}")
        with col3:
            date_to = st.date_input("إلى تاريخ", value=None, format="DD/MM/YYYY", key=f"tx_to_{transaction_type}")
    if not search:
        search = ""

    permits = list_permits(transaction_type, search=search, date_from=date_from, date_to=date_to)

    if not permits:
        st.info("لا توجد أذونات مسجلة.")
        return

    table = pd.DataFrame(
        [
            {
                "التاريخ": ui.fmt_date(row["transaction_date"]),
                "رقم الإذن": row["permission_number"],
                "الطرف": row["party_name"],
                "السائق": row["driver_name"] or "",
                "السيارة": row["car_number"] or "",
                "أصناف": int(row["items_count"] or 0),
                "الإجمالي": float(row["total"] or 0),
            }
            for row in permits
        ]
    )
    st.dataframe(
        table,
        hide_index=True,
        column_config={"الإجمالي": st.column_config.NumberColumn(format="%.2f")},
    )
    st.caption(f"عدد الأذونات: {len(permits)} — الإجمالي: {ui.money(sum(float(r['total'] or 0) for r in permits))}")

    with st.expander("عرض أو تعديل أو حذف إذن"):
        labels = {
            f"{row['permission_number']} — {ui.fmt_date(row['transaction_date'])} — {row['party_name']} — {ui.money(row['total'])}": row["id"]
            for row in permits
        }
        choice = st.selectbox("اختر الإذن", list(labels.keys()), key=f"tx_manage_{transaction_type}")
        permit_id = labels[choice]
        permit_full = get_permit(permit_id)

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("تعديل", key=f"tx_edit_btn_{transaction_type}"):
                st.session_state["edit_tx_id"] = permit_id
                st.session_state["basket_loaded_for"] = None
                st.rerun()
        with col2:
            pdf_bytes = permit_pdf(permit_full) if permit_full else None
            if pdf_bytes:
                st.download_button(
                    "تحميل الإذن PDF",
                    data=pdf_bytes,
                    file_name=f"permit_{permit_full['permission_number']}.pdf",
                    mime="application/pdf",
                    key=f"tx_pdf_{transaction_type}",
                )
        with col3:
            if st.button("حذف", key=f"tx_delete_btn_{transaction_type}"):
                auth.require("delete", "الحذف يحتاج صلاحية مدير النظام.")
                delete_permit(permit_id)
                db.log_action(auth.current_user()["username"], "حذف إذن", choice)
                st.session_state.pop("edit_tx_id", None)
                st.success("تم حذف الإذن")
                st.rerun()

        if permit_full:
            st.markdown("**أصناف الإذن:**")
            for index, item in enumerate(permit_full["items"], start=1):
                st.write(
                    f"{index}. {item['product_name']} | {item['unit']} | "
                    f"الكمية: {ui.qty(item['quantity'])} | السعر: {ui.money(item['price'])} | "
                    f"القيمة: {ui.money(item['value'])}"
                )
            st.markdown(f"**الإجمالي: {ui.money(permit_full['total'])}**")
