"""التقارير: كشف حساب وحركة الأصناف (PDF وExcel)."""

from datetime import date

import pandas as pd
import streamlit as st

import constants
import db
import excel_utils
import parties as parties_mod
import pdf_utils
import products as products_mod
import ui


def _movements(party_id, start_date, end_date):
    """حركات الحساب مرتبة بالتاريخ مع رصيد افتتاحي."""
    tx_rows = db.query(
        "SELECT t.transaction_date, t.permission_number, t.transaction_type, "
        "COALESCE(SUM(ti.value), 0) AS total, t.id "
        "FROM transactions t LEFT JOIN transaction_items ti ON ti.transaction_id = t.id "
        "WHERE t.party_id = %s "
        "GROUP BY t.id, t.transaction_date, t.permission_number, t.transaction_type "
        "ORDER BY t.transaction_date, t.id",
        (party_id,),
    )
    pay_rows = db.query(
        "SELECT pm.payment_date, pm.payment_type, pm.amount, pm.id, t.permission_number "
        "FROM payments pm LEFT JOIN transactions t ON t.id = pm.transaction_id "
        "WHERE pm.party_id = %s ORDER BY pm.payment_date, pm.id",
        (party_id,),
    )

    all_moves = []
    for row in tx_rows:
        movement_date, permission_number, tx_type, value = row[0], row[1], row[2], float(row[3] or 0)
        debit = value if tx_type == constants.T_OUT else 0.0
        credit = value if tx_type == constants.T_IN else 0.0
        all_moves.append({
            "date": movement_date,
            "description": f"إذن {tx_type} رقم {permission_number}",
            "debit": debit,
            "credit": credit,
            "sort": (movement_date, 0, row[4]),
        })

    for row in pay_rows:
        movement_date, pay_type, amount = row[0], row[1], float(row[2] or 0)
        debit = amount if pay_type == constants.PAY_PAID else 0.0
        credit = amount if pay_type == constants.PAY_RECEIVED else 0.0
        description = f"حركة مالية - {pay_type}"
        if row[4]:
            description += f" (إذن {row[4]})"
        all_moves.append({
            "date": movement_date,
            "description": description,
            "debit": debit,
            "credit": credit,
            "sort": (movement_date, 1, row[3]),
        })

    all_moves.sort(key=lambda item: item["sort"])

    opening = 0.0
    movements = []
    balance = 0.0
    for movement in all_moves:
        if movement["date"] < start_date:
            opening += movement["debit"] - movement["credit"]
            continue
        if movement["date"] > end_date:
            continue
        balance += movement["debit"] - movement["credit"]
        movement = dict(movement)
        movement["balance"] = balance
        movements.append(movement)

    return opening, movements


def account_statement():
    ui.section("receipt_long", "كشف حساب")

    rows = parties_mod.list_parties(active_only=False)
    if not rows:
        st.warning("لا توجد حسابات مسجلة.")
        return

    names = {f"{row['name']} — {row['party_type']}": row["id"] for row in rows}
    choice = st.selectbox("اختر العميل / المورد", list(names.keys()), key="statement_party")
    party_id = names[choice]

    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input(
            "من تاريخ", value=date.today().replace(day=1), format="DD/MM/YYYY", key="statement_from"
        )
    with col2:
        end_date = st.date_input("إلى تاريخ", value=date.today(), format="DD/MM/YYYY", key="statement_to")

    if start_date > end_date:
        st.error("تاريخ البداية يجب أن يكون قبل تاريخ النهاية.")
        return

    opening, movements = _movements(party_id, start_date, end_date)

    st.markdown(
        f"**الرصيد الافتتاحي في {ui.fmt_date(start_date)}: {ui.money(opening)}**"
        " — موجب يعني مبلغ لنا، وسالب يعني مبلغ علينا."
    )

    if not movements:
        st.info("لا توجد حركات لهذا الحساب في الفترة المحددة.")
        closing = opening
    else:
        table = pd.DataFrame([
            {
                "التاريخ": ui.fmt_date(m["date"]),
                "البيان": m["description"],
                "مدين": m["debit"],
                "دائن": m["credit"],
                "الرصيد": m["balance"],
            }
            for m in movements
        ])
        st.dataframe(
            table,
            hide_index=True,
            column_config={
                "مدين": st.column_config.NumberColumn(format="%.2f"),
                "دائن": st.column_config.NumberColumn(format="%.2f"),
                "الرصيد": st.column_config.NumberColumn(format="%.2f"),
            },
        )
        closing = movements[-1]["balance"]

    total_debit = sum(m["debit"] for m in movements)
    total_credit = sum(m["credit"] for m in movements)

    col1, col2, col3 = st.columns(3)
    col1.metric("إجمالي المدين", ui.money(total_debit))
    col2.metric("إجمالي الدائن", ui.money(total_credit))
    col3.metric("الرصيد الختامي", ui.money(closing))

    pdf_rows = [
        [ui.fmt_date(m["date"]), m["description"], ui.money(m["debit"]), ui.money(m["credit"]), ui.money(m["balance"])]
        for m in movements
    ]
    footers = [
        ["", "الإجمالي", ui.money(total_debit), ui.money(total_credit), ui.money(closing)],
    ]
    pdf_bytes = pdf_utils.table_pdf(
        f"كشف حساب — {choice.split(' — ')[0]}",
        ["التاريخ", "البيان", "مدين", "دائن", "الرصيد"],
        pdf_rows,
        subtitle=(
            f"من {ui.fmt_date(start_date)} إلى {ui.fmt_date(end_date)}   |   "
            f"الرصيد الافتتاحي: {ui.money(opening)}"
        ),
        footers=footers,
        landscape=False,
        size=8.5,
    )
    xlsx_bytes = excel_utils.table_xlsx(
        "كشف حساب",
        ["التاريخ", "البيان", "مدين", "دائن", "الرصيد"],
        pdf_rows + [["", "الإجمالي", total_debit, total_credit, closing]],
        title=f"كشف حساب — {choice} ({ui.fmt_date(start_date)} إلى {ui.fmt_date(end_date)})",
    )
    ui.download_buttons(pdf_bytes, xlsx_bytes, f"كشف_حساب_{ui.fmt_date(end_date)}")


def product_movement():
    ui.section("inventory_2", "حركة الأصناف")

    rows = products_mod.list_products(active_only=False)
    if not rows:
        st.warning("لا توجد أصناف مسجلة.")
        return

    names = {f"{row['name']} ({row['unit']})": row["id"] for row in rows}
    choice = st.selectbox("اختر الصنف", list(names.keys()), key="movement_product")
    product_id = names[choice]

    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("من تاريخ", value=date.today().replace(day=1), format="DD/MM/YYYY", key="movement_from")
    with col2:
        end_date = st.date_input("إلى تاريخ", value=date.today(), format="DD/MM/YYYY", key="movement_to")

    if start_date > end_date:
        st.error("تاريخ البداية يجب أن يكون قبل تاريخ النهاية.")
        return

    data = db.query(
        "SELECT t.transaction_date, t.permission_number, t.transaction_type, p.name, ti.quantity, ti.price, ti.value "
        "FROM transactions t JOIN parties p ON p.id = t.party_id "
        "JOIN transaction_items ti ON ti.transaction_id = t.id "
        "WHERE ti.product_id = %s AND t.transaction_date BETWEEN %s AND %s "
        "ORDER BY t.transaction_date, t.id",
        (product_id, start_date, end_date),
    )

    if not data:
        st.info("لا توجد حركة لهذا الصنف في الفترة المحددة.")
        return

    total_in = 0.0
    total_out = 0.0
    table_rows = []
    for row in data:
        movement_name = "وارد" if row[2] == constants.T_IN else "صادر"
        if row[2] == constants.T_IN:
            total_in += float(row[4] or 0)
        else:
            total_out += float(row[4] or 0)
        table_rows.append({
            "التاريخ": ui.fmt_date(row[0]),
            "رقم الإذن": row[1],
            "الحركة": movement_name,
            "العميل/المورد": row[3],
            "الكمية": float(row[4] or 0),
            "السعر": float(row[5] or 0),
            "القيمة": float(row[6] or 0),
        })

    st.dataframe(table_rows, hide_index=True)
    balance = total_in - total_out
    col1, col2, col3 = st.columns(3)
    col1.metric("إجمالي الوارد", ui.qty(total_in))
    col2.metric("إجمالي الصادر", ui.qty(total_out))
    col3.metric("صافي الحركة", ui.qty(balance))

    pdf_rows = [
        [r["التاريخ"], r["رقم الإذن"], r["الحركة"], r["العميل/المورد"], ui.qty(r["الكمية"]), ui.money(r["السعر"]), ui.money(r["القيمة"])]
        for r in table_rows
    ]
    footers = [["", "", "الإجمالي", "", ui.qty(total_in), ui.qty(total_out), ui.money(balance)]]
    pdf_bytes = pdf_utils.table_pdf(
        f"حركة الصنف — {choice}",
        ["التاريخ", "رقم الإذن", "الحركة", "العميل/المورد", "الكمية", "السعر", "القيمة"],
        pdf_rows,
        subtitle=f"من {ui.fmt_date(start_date)} إلى {ui.fmt_date(end_date)}",
        footers=footers,
        landscape=True,
    )
    xlsx_bytes = excel_utils.table_xlsx(
        "حركة الأصناف",
        ["التاريخ", "رقم الإذن", "الحركة", "العميل/المورد", "الكمية", "السعر", "القيمة"],
        [[r["التاريخ"], r["رقم الإذن"], r["الحركة"], r["العميل/المورد"], r["الكمية"], r["السعر"], r["القيمة"]] for r in table_rows]
        + [["", "", "الإجمالي", "", total_in, total_out, balance]],
        title=f"حركة الصنف — {choice}",
    )
    ui.download_buttons(pdf_bytes, xlsx_bytes, f"حركة_صنف_{ui.fmt_date(end_date)}")


def show():
    ui.page_header("description", "التقارير", "كشوف الحسابات وحركة الأصناف")
    tab1, tab2 = st.tabs(["كشف حساب", "حركة الأصناف"])
    with tab1:
        account_statement()
    with tab2:
        product_movement()
