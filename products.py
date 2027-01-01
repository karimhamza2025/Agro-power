"""الأصناف وأرصدة المخزون."""

import pandas as pd
import streamlit as st

import auth
import constants
import db
import ui

STOCK_SQL = """
SELECT pr.id, pr.name, pr.unit, pr.opening_qty, pr.notes, pr.is_active,
       pr.opening_qty
       + COALESCE(SUM(CASE WHEN t.transaction_type = %(in)s THEN ti.quantity ELSE 0 END), 0)
       - COALESCE(SUM(CASE WHEN t.transaction_type = %(out)s THEN ti.quantity ELSE 0 END), 0) AS stock,
       COALESCE(SUM(CASE WHEN t.transaction_type = %(in)s THEN ti.quantity ELSE 0 END), 0) AS in_qty,
       COALESCE(SUM(CASE WHEN t.transaction_type = %(out)s THEN ti.quantity ELSE 0 END), 0) AS out_qty
FROM products pr
LEFT JOIN transaction_items ti ON ti.product_id = pr.id
LEFT JOIN transactions t ON t.id = ti.transaction_id
{where}
GROUP BY pr.id, pr.name, pr.unit, pr.opening_qty, pr.notes, pr.is_active
"""

_PARAMS = {"in": constants.T_IN, "out": constants.T_OUT}


def list_products(active_only=False, search=""):
    params = dict(_PARAMS)
    sql = STOCK_SQL
    where = []
    if active_only:
        where.append("pr.is_active = TRUE")
    if search.strip():
        where.append("pr.name ILIKE %(search)s")
        params["search"] = "%" + search.strip() + "%"
    sql = sql.format(where=(" WHERE " + " AND ".join(where)) if where else "")
    sql += " ORDER BY pr.name"
    return db.query_dict(sql, params)


def get_product(product_id):
    rows = db.query_dict("SELECT * FROM products WHERE id = %s", (product_id,))
    return rows[0] if rows else None


def product_options(include_inactive=False):
    sql = "SELECT id, name, unit FROM products"
    if not include_inactive:
        sql += " WHERE is_active = TRUE"
    sql += " ORDER BY name"
    return db.query(sql)


def stock_of(product_id):
    for row in list_products():
        if row["id"] == product_id:
            return float(row["stock"] or 0)
    return 0.0


def create_product(name, unit, opening_qty, notes):
    return db.insert(
        "INSERT INTO products (name, unit, opening_qty, notes) VALUES (%s, %s, %s, %s) RETURNING id",
        (name.strip(), unit.strip(), float(opening_qty or 0), notes.strip()),
    )


def update_product(product_id, name, unit, opening_qty, notes):
    db.execute(
        "UPDATE products SET name = %s, unit = %s, opening_qty = %s, notes = %s, "
        "updated_at = now() WHERE id = %s",
        (name.strip(), unit.strip(), float(opening_qty or 0), notes.strip(), product_id),
    )


def set_active(product_id, active):
    db.execute("UPDATE products SET is_active = %s WHERE id = %s", (bool(active), product_id))


def delete_product(product_id):
    used = db.scalar("SELECT count(*) FROM transaction_items WHERE product_id = %s", (product_id,), default=0)
    if used:
        return False
    db.execute("DELETE FROM products WHERE id = %s", (product_id,))
    return True


def _form(product=None):
    editing = product is not None
    with st.form("product_form"):
        ui.section("edit" if editing else "add_box", "تعديل صنف" if editing else "إضافة صنف")
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            name = st.text_input("اسم الصنف", value=(product["name"] if editing else ""))
        with col2:
            unit_value = (product["unit"] if editing else "كجم")
            units = list(constants.UNITS)
            if unit_value not in units:
                units.append(unit_value)
            unit = st.selectbox("الوحدة", units, index=units.index(unit_value))
        with col3:
            opening = st.number_input(
                "رصيد افتتاحي",
                min_value=0.0,
                step=1.0,
                value=float(product["opening_qty"] or 0) if editing else 0.0,
                format="%.3f",
            )
        notes = st.text_area("ملاحظات", value=(product["notes"] or "" if editing else ""))

        col_save, col_cancel = st.columns(2)
        with col_save:
            submitted = st.form_submit_button("حفظ التعديل" if editing else "حفظ", type="primary")
        with col_cancel:
            cancelled = st.form_submit_button("إلغاء") if editing else False

    if cancelled:
        st.session_state.pop("edit_product_id", None)
        st.rerun()

    if submitted:
        if not name.strip():
            st.error("من فضلك أدخل اسم الصنف.")
            return
        if not unit.strip():
            st.error("من فضلك أدخل الوحدة.")
            return
        if editing:
            auth.require("edit")
            update_product(product["id"], name, unit, opening, notes)
            db.log_action(auth.current_user()["username"], "تعديل صنف", name)
            st.session_state.pop("edit_product_id", None)
            st.success("تم تحديث الصنف")
        else:
            auth.require("add")
            create_product(name, unit, opening, notes)
            db.log_action(auth.current_user()["username"], "إضافة صنف", name)
            st.success("تم حفظ الصنف بنجاح")
        st.rerun()


def show():
    ui.page_header("inventory_2", "الأصناف", "البيانات وأرصدة المخزون")

    edit_id = st.session_state.get("edit_product_id")
    product = get_product(edit_id) if edit_id else None
    if edit_id and not product:
        st.session_state.pop("edit_product_id", None)

    if auth.can("add") or auth.can("edit"):
        _form(product)
    else:
        st.caption("لديك صلاحية مشاهدة فقط.")

    st.divider()
    ui.section("table_rows", "الأصناف المسجلة")

    col1, col2 = st.columns([2, 1])
    with col1:
        search = st.text_input("بحث بالاسم", key="product_search")
    with col2:
        show_inactive = st.checkbox("إظهار غير النشط", key="product_inactive")

    rows = list_products(active_only=not show_inactive, search=search)

    if not rows:
        st.info("لا توجد أصناف مسجلة.")
        return

    table = pd.DataFrame(
        [
            {
                "الصنف": row["name"],
                "الوحدة": row["unit"],
                "رصيد افتتاحي": float(row["opening_qty"] or 0),
                "وارد": float(row["in_qty"] or 0),
                "صادر": float(row["out_qty"] or 0),
                "الرصيد الحالي": float(row["stock"] or 0),
                "الحالة": "نشط" if row["is_active"] else "موقوف",
            }
            for row in rows
        ]
    )
    st.dataframe(
        table,
        hide_index=True,
        column_config={
            "رصيد افتتاحي": st.column_config.NumberColumn(format="%.3f"),
            "وارد": st.column_config.NumberColumn(format="%.3f"),
            "صادر": st.column_config.NumberColumn(format="%.3f"),
            "الرصيد الحالي": st.column_config.NumberColumn(format="%.3f"),
        },
    )
    st.caption(f"عدد الأصناف: {len(rows)}")

    with st.expander("تعديل أو حذف صنف"):
        names = {f"{row['name']} ({row['unit']})": row["id"] for row in rows}
        choice = st.selectbox("اختر الصنف", list(names.keys()), key="product_manage_choice")
        product_id = names[choice]
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("تعديل", key="product_edit_btn"):
                st.session_state["edit_product_id"] = product_id
                st.rerun()
        with col2:
            if st.button("إيقاف / تنشيط", key="product_toggle_btn"):
                auth.require("edit", "الإيقاف يحتاج صلاحية تعديل.")
                current = get_product(product_id)
                set_active(product_id, not current["is_active"])
                db.log_action(auth.current_user()["username"], "تغيير حالة صنف", choice)
                st.rerun()
        with col3:
            if st.button("حذف", key="product_delete_btn"):
                auth.require("delete", "الحذف يحتاج صلاحية مدير النظام.")
                if delete_product(product_id):
                    db.log_action(auth.current_user()["username"], "حذف صنف", choice)
                    st.success("تم حذف الصنف")
                    st.rerun()
                else:
                    st.error("لا يمكن حذف صنف مستخدم في أذونات. استخدم الإيقاف بدلاً من الحذف.")
