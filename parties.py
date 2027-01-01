"""العملاء والموردين."""

import pandas as pd
import streamlit as st

import auth
import constants
import db
import ui

BALANCE_SQL = """
SELECT p.id, p.name, p.party_type, p.phone, p.address, p.notes, p.is_active,
       COALESCE(tx.out_val, 0) - COALESCE(tx.in_val, 0)
       + COALESCE(pay.paid, 0) - COALESCE(pay.recv, 0) AS balance
FROM parties p
LEFT JOIN (
    SELECT t.party_id,
           SUM(CASE WHEN t.transaction_type = %(out)s THEN ti.value ELSE 0 END) AS out_val,
           SUM(CASE WHEN t.transaction_type = %(in)s THEN ti.value ELSE 0 END) AS in_val
    FROM transactions t
    JOIN transaction_items ti ON ti.transaction_id = t.id
    GROUP BY t.party_id
) tx ON tx.party_id = p.id
LEFT JOIN (
    SELECT party_id,
           SUM(CASE WHEN payment_type = %(paid)s THEN amount ELSE 0 END) AS paid,
           SUM(CASE WHEN payment_type = %(recv)s THEN amount ELSE 0 END) AS recv
    FROM payments
    GROUP BY party_id
) pay ON pay.party_id = p.id
"""

_PARAMS = {
    "out": constants.T_OUT,
    "in": constants.T_IN,
    "paid": constants.PAY_PAID,
    "recv": constants.PAY_RECEIVED,
}


def list_parties(active_only=False, search=""):
    params = dict(_PARAMS)
    sql = BALANCE_SQL
    where = []
    if active_only:
        where.append("p.is_active = TRUE")
    if search.strip():
        where.append("(p.name ILIKE %(search)s OR COALESCE(p.phone, '') ILIKE %(search)s)")
        params["search"] = "%" + search.strip() + "%"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY p.name"
    return db.query_dict(sql, params)


def get_party(party_id):
    rows = db.query_dict("SELECT * FROM parties WHERE id = %s", (party_id,))
    return rows[0] if rows else None


def party_options(include_inactive=False):
    sql = "SELECT id, name FROM parties"
    if not include_inactive:
        sql += " WHERE is_active = TRUE"
    sql += " ORDER BY name"
    return db.query(sql)


def balance_of(party_id):
    for row in list_parties():
        if row["id"] == party_id:
            return float(row["balance"] or 0)
    return 0.0


def create_party(name, party_type, phone, address, notes):
    return db.insert(
        "INSERT INTO parties (name, party_type, phone, address, notes) "
        "VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (name.strip(), party_type, phone.strip(), address.strip(), notes.strip()),
    )


def update_party(party_id, name, party_type, phone, address, notes):
    db.execute(
        "UPDATE parties SET name = %s, party_type = %s, phone = %s, address = %s, "
        "notes = %s, updated_at = now() WHERE id = %s",
        (name.strip(), party_type, phone.strip(), address.strip(), notes.strip(), party_id),
    )


def set_active(party_id, active):
    db.execute("UPDATE parties SET is_active = %s WHERE id = %s", (bool(active), party_id))


def related_count(party_id):
    return db.scalar(
        "SELECT (SELECT count(*) FROM transactions WHERE party_id = %s) "
        "+ (SELECT count(*) FROM payments WHERE party_id = %s)",
        (party_id, party_id),
        default=0,
    )


def delete_party(party_id):
    if related_count(party_id):
        return False
    db.execute("DELETE FROM parties WHERE id = %s", (party_id,))
    return True


def _form(party=None):
    editing = party is not None
    with st.form("party_form"):
        ui.section("edit" if editing else "person_add", "تعديل حساب" if editing else "إضافة عميل أو مورد")
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("الاسم", value=(party["name"] if editing else ""))
            phone = st.text_input("رقم الهاتف", value=(party["phone"] or "" if editing else ""))
        with col2:
            types = constants.PARTY_TYPES
            index = types.index(party["party_type"]) if editing and party["party_type"] in types else 0
            party_type = st.selectbox("نوع الحساب", types, index=index)
            address = st.text_input("العنوان", value=(party["address"] or "" if editing else ""))
        notes = st.text_area("ملاحظات", value=(party["notes"] or "" if editing else ""))

        col_save, col_cancel = st.columns([1, 1])
        with col_save:
            submitted = st.form_submit_button("حفظ التعديل" if editing else "حفظ", type="primary")
        with col_cancel:
            cancelled = st.form_submit_button("إلغاء") if editing else False

    if cancelled:
        st.session_state.pop("edit_party_id", None)
        st.rerun()

    if submitted:
        if not name.strip():
            st.error("من فضلك أدخل الاسم.")
            return
        if editing:
            auth.require("edit")
            update_party(party["id"], name, party_type, phone, address, notes)
            db.log_action(auth.current_user()["username"], "تعديل حساب", name)
            st.session_state.pop("edit_party_id", None)
            st.success("تم تحديث البيانات")
        else:
            auth.require("add")
            create_party(name, party_type, phone, address, notes)
            db.log_action(auth.current_user()["username"], "إضافة حساب", name)
            st.success("تم حفظ البيانات بنجاح")
        st.rerun()


def show():
    ui.page_header("groups", "العملاء والموردون", "بيانات الحسابات وأرصدتها")

    edit_id = st.session_state.get("edit_party_id")
    party = get_party(edit_id) if edit_id else None
    if edit_id and not party:
        st.session_state.pop("edit_party_id", None)

    if auth.can("add") or auth.can("edit"):
        _form(party)
    else:
        st.caption("لديك صلاحية مشاهدة فقط.")

    st.divider()
    ui.section("table_rows", "الحسابات المسجلة")

    col1, col2 = st.columns([2, 1])
    with col1:
        search = st.text_input("بحث بالاسم أو الهاتف", key="party_search")
    with col2:
        show_inactive = st.checkbox("إظهار غير النشط", key="party_inactive")

    rows = list_parties(active_only=not show_inactive, search=search)

    if not rows:
        st.info("لا توجد حسابات مسجلة بعد.")
        return

    table = pd.DataFrame(
        [
            {
                "الاسم": row["name"],
                "النوع": row["party_type"],
                "الهاتف": row["phone"] or "",
                "العنوان": row["address"] or "",
                "الرصيد": float(row["balance"] or 0),
                "الحالة": "نشط" if row["is_active"] else "موقوف",
            }
            for row in rows
        ]
    )
    st.dataframe(
        table,
        hide_index=True,
        column_config={
            "الرصيد": st.column_config.NumberColumn("الرصيد (موجب = لنا)", format="%.2f"),
        },
    )

    total = sum(float(row["balance"] or 0) for row in rows)
    st.caption(f"عدد الحسابات: {len(rows)} — صافي الأرصدة: {ui.money(total)}")

    with st.expander("تعديل أو حذف حساب"):
        names = {f"{row['name']} — {row['party_type']}": row["id"] for row in rows}
        choice = st.selectbox("اختر الحساب", list(names.keys()), key="party_manage_choice")
        party_id = names[choice]
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("تعديل", key="party_edit_btn"):
                st.session_state["edit_party_id"] = party_id
                st.rerun()
        with col2:
            if st.button("إيقاف / تنشيط", key="party_toggle_btn"):
                auth.require("edit", "الإيقاف يحتاج صلاحية تعديل.")
                current = get_party(party_id)
                set_active(party_id, not current["is_active"])
                db.log_action(auth.current_user()["username"], "تغيير حالة حساب", choice)
                st.rerun()
        with col3:
            if st.button("حذف", key="party_delete_btn"):
                auth.require("delete", "الحذف يحتاج صلاحية مدير النظام.")
                if delete_party(party_id):
                    db.log_action(auth.current_user()["username"], "حذف حساب", choice)
                    st.success("تم حذف الحساب")
                    st.rerun()
                else:
                    st.error("لا يمكن حذف حساب عليه أذونات أو حركات مالية. استخدم الإيقاف بدلاً من الحذف.")
