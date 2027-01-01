"""الصفحة الرئيسية: ملخص سريع."""

import pandas as pd
import streamlit as st

import auth
import constants
import db
import parties as parties_mod
import products as products_mod
import ui


def show():
    user = auth.current_user()
    ui.page_header("dashboard", "الرئيسية", "ملخص سريع لحركة الشركة")
    st.caption(f"أهلاً {user['full_name']} — {auth.ROLE_LABELS.get(user['role'], user['role'])}")

    party_rows = parties_mod.list_parties(active_only=True)
    product_rows = products_mod.list_products(active_only=True)

    ours = sum(float(row["balance"] or 0) for row in party_rows if float(row["balance"] or 0) > 0)
    theirs = sum(-float(row["balance"] or 0) for row in party_rows if float(row["balance"] or 0) < 0)

    permits_month = db.scalar(
        "SELECT count(*) FROM transactions WHERE date_trunc('month', transaction_date) = date_trunc('month', current_date)",
        default=0,
    )
    payments_month = db.scalar(
        "SELECT COALESCE(SUM(amount), 0) FROM payments WHERE date_trunc('month', payment_date) = date_trunc('month', current_date)",
        default=0,
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("الحسابات", len(party_rows))
    col2.metric("الأصناف", len(product_rows))
    col3.metric("أذونات هذا الشهر", permits_month)
    col4.metric("حركات مالية هذا الشهر", ui.money(payments_month))

    col1, col2 = st.columns(2)
    col1.metric("مستحق لنا", ui.money(ours))
    col2.metric("مستحق علينا", ui.money(theirs))

    st.divider()

    col_left, col_right = st.columns([3, 2])

    with col_left:
        ui.section("receipt_long", "آخر الأذونات")
        rows = db.query(
            "SELECT t.transaction_date, t.permission_number, t.transaction_type, p.name, "
            "COALESCE(SUM(ti.value), 0) AS total "
            "FROM transactions t JOIN parties p ON p.id = t.party_id "
            "LEFT JOIN transaction_items ti ON ti.transaction_id = t.id "
            "GROUP BY t.id, t.transaction_date, t.permission_number, t.transaction_type, p.name "
            "ORDER BY t.id DESC LIMIT 8"
        )
        if rows:
            st.dataframe(
                pd.DataFrame([
                    {
                        "التاريخ": ui.fmt_date(row[0]),
                        "رقم الإذن": row[1],
                        "النوع": constants.T_LABELS.get(row[2], row[2]),
                        "الطرف": row[3],
                        "الإجمالي": float(row[4] or 0),
                    }
                    for row in rows
                ]),
                hide_index=True,
                column_config={"الإجمالي": st.column_config.NumberColumn(format="%.2f")},
            )
        else:
            st.info("لا توجد أذونات مسجلة بعد. ابدأ من صفحة الوارد أو الصادر.")

    with col_right:
        ui.section("inventory_2", "أصناف تحتاج متابعة")
        low = [row for row in product_rows if float(row["stock"] or 0) <= 0]
        if low:
            st.dataframe(
                pd.DataFrame([
                    {"الصنف": row["name"], "الوحدة": row["unit"], "الرصيد": float(row["stock"] or 0)}
                    for row in low
                ]),
                hide_index=True,
            )
            st.caption("أصناف رصيدها صفر أو أقل.")
        else:
            st.success("كل الأصناف لها رصيد متاح")

        ui.section("groups", "أعلى الأرصدة")
        top = sorted(party_rows, key=lambda row: -abs(float(row["balance"] or 0)))[:6]
        if top:
            st.dataframe(
                pd.DataFrame([
                    {
                        "الاسم": row["name"],
                        "الرصيد": float(row["balance"] or 0),
                        "الحالة": "لنا" if float(row["balance"] or 0) > 0 else ("علينا" if float(row["balance"] or 0) < 0 else "مُسدَّد"),
                    }
                    for row in top
                ]),
                hide_index=True,
                column_config={"الرصيد": st.column_config.NumberColumn(format="%.2f")},
            )
        else:
            st.info("لا توجد أرصدة بعد.")
