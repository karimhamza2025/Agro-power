"""الواردات والمدفوعات (الحركات المالية) مع ربط الحركة بالإذن."""

from datetime import date

import pandas as pd
import streamlit as st

import auth
import constants
import db
import parties as parties_mod
import ui

LIST_SQL = """
SELECT pm.id, pm.payment_date, pm.party_id, p.name AS party_name, pm.payment_type, pm.amount,
       pm.transaction_id, t.permission_number, t.transaction_type, pm.notes
FROM payments pm
JOIN parties p ON p.id = pm.party_id
LEFT JOIN transactions t ON t.id = pm.transaction_id
"""


def list_payments(party_id=None, date_from=None, date_to=None, search=""):
    sql = LIST_SQL + " WHERE 1 = 1"
    params = []
    if party_id:
        sql += " AND pm.party_id = %s"
        params.append(party_id)
    if date_from:
        sql += " AND pm.payment_date >= %s"
        params.append(date_from)
    if date_to:
        sql += " AND pm.payment_date <= %s"
        params.append(date_to)
    if search.strip():
        sql += " AND (COALESCE(t.permission_number, '') ILIKE %s OR COALESCE(pm.notes, '') ILIKE %s)"
        params += ["%" + search.strip() + "%", "%" + search.strip() + "%"]
    sql += " ORDER BY pm.payment_date DESC, pm.id DESC LIMIT 500"
    return db.query_dict(sql, tuple(params))


def get_payment(payment_id):
    rows = db.query_dict(LIST_SQL + " WHERE pm.id = %s", (payment_id,))
    return dict(rows[0]) if rows else None


def party_permits(party_id):
    return db.query(
        "SELECT t.id, t.transaction_type, t.permission_number, t.transaction_date, "
        "COALESCE(SUM(ti.value), 0) AS total "
        "FROM transactions t LEFT JOIN transaction_items ti ON ti.transaction_id = t.id "
        "WHERE t.party_id = %s GROUP BY t.id, t.transaction_type, t.permission_number, t.transaction_date "
        "ORDER BY t.transaction_date DESC, t.id DESC LIMIT 200",
        (party_id,),
    )


def create_payment(payment_date, party_id, payment_type, amount, transaction_id, notes, username=""):
    return db.insert(
        "INSERT INTO payments (payment_date, party_id, payment_type, amount, transaction_id, notes, created_by) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
        (payment_date, party_id, payment_type, amount, transaction_id, notes, username),
    )


def update_payment(payment_id, payment_date, party_id, payment_type, amount, transaction_id, notes):
    db.execute(
        "UPDATE payments SET payment_date = %s, party_id = %s, payment_type = %s, amount = %s, "
        "transaction_id = %s, notes = %s, updated_at = now() WHERE id = %s",
        (payment_date, party_id, payment_type, amount, transaction_id, notes, payment_id),
    )


def delete_payment(payment_id):
    db.execute("DELETE FROM payments WHERE id = %s", (payment_id,))


def show():
    ui.page_header("payments", "الواردات والمدفوعات", "الحركات المالية وربطها بالأذونات")

    parties = parties_mod.party_options()
    if not parties:
        st.warning("يجب تسجيل عميل أو مورد أولاً.")
        return

    edit_id = st.session_state.get("edit_payment_id")
    payment = get_payment(edit_id) if edit_id else None
    if edit_id and not payment:
        st.session_state.pop("edit_payment_id", None)
        payment = None

    generation = st.session_state.get("pay_form_gen", 0)
    suffix = f"{edit_id if edit_id else 'new'}_{generation}"

    party_names = [row[1] for row in parties]
    party_ids = [row[0] for row in parties]

    if auth.can("add") or auth.can("edit"):
        ui.section("edit" if payment else "add_card", "تعديل حركة مالية" if payment else "تسجيل حركة مالية")

        col1, col2, col3 = st.columns(3)
        with col1:
            party_index = party_ids.index(payment["party_id"]) if payment and payment["party_id"] in party_ids else 0
            selected_party = st.selectbox("العميل / المورد", party_names, index=party_index, key=f"pay_party_{suffix}")
        with col2:
            type_keys = list(constants.PAY_LABELS.keys())
            type_index = type_keys.index(payment["payment_type"]) if payment and payment["payment_type"] in type_keys else 0
            payment_type = st.selectbox(
                "نوع الحركة", type_keys, index=type_index,
                format_func=lambda key: constants.PAY_LABELS.get(key, key), key=f"pay_type_{suffix}",
            )
        with col3:
            payment_date = st.date_input(
                "التاريخ",
                value=(payment["payment_date"] if payment else date.today()),
                format="DD/MM/YYYY",
                key=f"pay_date_{suffix}",
            )

        col1, col2 = st.columns(2)
        with col1:
            amount = st.number_input(
                "المبلغ", min_value=0.0, step=0.01, format="%.2f",
                value=float(payment["amount"]) if payment else 0.0, key=f"pay_amount_{suffix}",
            )
        with col2:
            party_id = party_ids[party_names.index(selected_party)]
            permits = party_permits(party_id)
            permit_labels = {"بدون ربط بإذن": None}
            for row in permits:
                label = (
                    f"{constants.T_LABELS.get(row[1], row[1])} {row[2]} — "
                    f"{ui.fmt_date(row[3])} — {ui.money(row[4])}"
                )
                permit_labels[label] = row[0]
            labels = list(permit_labels.keys())
            default_index = 0
            if payment and payment["transaction_id"]:
                for index, label in enumerate(labels):
                    if permit_labels[label] == payment["transaction_id"]:
                        default_index = index
                        break
            permit_choice = st.selectbox(
                "ربط بإذن (اختياري)", labels, index=default_index, key=f"pay_permit_{suffix}"
            )

        notes = st.text_area("ملاحظات", value=(payment["notes"] or "" if payment else ""), key=f"pay_notes_{suffix}")

        col1, col2 = st.columns([1, 1])
        with col1:
            save = st.button("حفظ التعديل" if payment else "حفظ الحركة", type="primary", key=f"pay_save_{suffix}")
        with col2:
            cancel = st.button("إلغاء التعديل", key=f"pay_cancel_{suffix}") if payment else False

        if cancel:
            st.session_state.pop("edit_payment_id", None)
            st.rerun()

        if save:
            if amount <= 0:
                st.error("من فضلك أدخل مبلغ أكبر من صفر.")
            elif payment:
                auth.require("edit")
                update_payment(payment["id"], payment_date, party_id, payment_type, amount,
                               permit_labels[permit_choice], notes)
                db.log_action(auth.current_user()["username"], "تعديل حركة مالية", f"{selected_party} {amount}")
                st.session_state.pop("edit_payment_id", None)
                st.session_state["pay_form_gen"] = generation + 1
                st.success("تم تحديث الحركة المالية")
                st.rerun()
            else:
                auth.require("add")
                create_payment(payment_date, party_id, payment_type, amount,
                               permit_labels[permit_choice], notes,
                               username=auth.current_user()["username"])
                db.log_action(auth.current_user()["username"], "تسجيل حركة مالية", f"{selected_party} {amount}")
                st.session_state["pay_form_gen"] = generation + 1
                st.success("تم حفظ الحركة المالية بنجاح")
                st.rerun()
    else:
        st.caption("لديك صلاحية مشاهدة فقط.")

    st.divider()
    ui.section("table_rows", "الحركات المالية المسجلة")

    with st.expander("بحث وتصفية", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            filter_party = st.selectbox("الطرف", ["الكل"] + party_names, key="pay_filter_party")
        with col2:
            date_from = st.date_input("من تاريخ", value=None, format="DD/MM/YYYY", key="pay_filter_from")
        with col3:
            date_to = st.date_input("إلى تاريخ", value=None, format="DD/MM/YYYY", key="pay_filter_to")
        search = st.text_input("بحث برقم الإذن أو الملاحظات", key="pay_filter_search")

    filter_id = party_ids[party_names.index(filter_party)] if filter_party != "الكل" else None
    rows = list_payments(party_id=filter_id, date_from=date_from, date_to=date_to, search=search or "")

    if not rows:
        st.info("لا توجد حركات مالية مسجلة.")
        return

    table = pd.DataFrame(
        [
            {
                "التاريخ": ui.fmt_date(row["payment_date"]),
                "الطرف": row["party_name"],
                "النوع": constants.PAY_LABELS.get(row["payment_type"], row["payment_type"]),
                "المبلغ": float(row["amount"] or 0),
                "الإذن المرتبط": (
                    f"{constants.T_LABELS.get(row['transaction_type'], '')} {row['permission_number']}"
                    if row["permission_number"] else ""
                ),
                "ملاحظات": row["notes"] or "",
            }
            for row in rows
        ]
    )
    st.dataframe(table, hide_index=True, column_config={"المبلغ": st.column_config.NumberColumn(format="%.2f")})

    received = sum(float(r["amount"] or 0) for r in rows if r["payment_type"] == constants.PAY_RECEIVED)
    paid = sum(float(r["amount"] or 0) for r in rows if r["payment_type"] == constants.PAY_PAID)
    st.caption(f"عدد الحركات: {len(rows)} — إجمالي المستلم: {ui.money(received)} — إجمالي المدفوع: {ui.money(paid)}")

    with st.expander("تعديل أو حذف حركة"):
        labels = {
            f"{ui.fmt_date(row['payment_date'])} — {row['party_name']} — "
            f"{constants.PAY_LABELS.get(row['payment_type'], row['payment_type'])} — {ui.money(row['amount'])}": row["id"]
            for row in rows
        }
        choice = st.selectbox("اختر الحركة", list(labels.keys()), key="pay_manage_choice")
        payment_id = labels[choice]
        col1, col2 = st.columns(2)
        with col1:
            if st.button("تعديل", key="pay_edit_btn"):
                st.session_state["edit_payment_id"] = payment_id
                st.rerun()
        with col2:
            if st.button("حذف", key="pay_delete_btn"):
                auth.require("delete", "الحذف يحتاج صلاحية مدير النظام.")
                delete_payment(payment_id)
                db.log_action(auth.current_user()["username"], "حذف حركة مالية", choice)
                st.success("تم حذف الحركة المالية")
                st.rerun()
