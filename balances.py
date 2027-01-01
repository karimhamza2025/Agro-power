"""صفحة الأرصدة: رصيد المخزون وأرصدة العملاء والموردين."""

import pandas as pd
import streamlit as st

import excel_utils
import parties as parties_mod
import pdf_utils
import products as products_mod
import ui


def stock_tab():
    ui.section("inventory_2", "أرصدة المخزون")
    rows = products_mod.list_products(active_only=True)

    if not rows:
        st.info("لا توجد أصناف مسجلة.")
        return

    table_rows = [
        {
            "الصنف": row["name"],
            "الوحدة": row["unit"],
            "رصيد افتتاحي": float(row["opening_qty"] or 0),
            "وارد": float(row["in_qty"] or 0),
            "صادر": float(row["out_qty"] or 0),
            "الرصيد الحالي": float(row["stock"] or 0),
        }
        for row in rows
    ]
    st.dataframe(
        pd.DataFrame(table_rows),
        hide_index=True,
        column_config={
            "رصيد افتتاحي": st.column_config.NumberColumn(format="%.3f"),
            "وارد": st.column_config.NumberColumn(format="%.3f"),
            "صادر": st.column_config.NumberColumn(format="%.3f"),
            "الرصيد الحالي": st.column_config.NumberColumn(format="%.3f"),
        },
    )

    headers = ["الصنف", "الوحدة", "رصيد افتتاحي", "وارد", "صادر", "الرصيد الحالي"]
    pdf_rows = [
        [r["الصنف"], r["الوحدة"], ui.qty(r["رصيد افتتاحي"]), ui.qty(r["وارد"]), ui.qty(r["صادر"]), ui.qty(r["الرصيد الحالي"])]
        for r in table_rows
    ]
    pdf_bytes = pdf_utils.table_pdf("أرصدة المخزون", headers, pdf_rows, landscape=False, size=9)
    xlsx_bytes = excel_utils.table_xlsx(
        "أرصدة المخزون",
        headers,
        [[r["الصنف"], r["الوحدة"], r["رصيد افتتاحي"], r["وارد"], r["صادر"], r["الرصيد الحالي"]] for r in table_rows],
        title="أرصدة المخزون",
    )
    ui.download_buttons(pdf_bytes, xlsx_bytes, "أرصدة_المخزون")


def parties_tab():
    ui.section("groups", "أرصدة العملاء والموردين")
    rows = parties_mod.list_parties(active_only=True)

    if not rows:
        st.info("لا توجد حسابات مسجلة.")
        return

    table_rows = []
    for row in rows:
        balance = float(row["balance"] or 0)
        table_rows.append({
            "الاسم": row["name"],
            "النوع": row["party_type"],
            "الرصيد": balance,
            "الحالة": "لنا" if balance > 0.005 else ("علينا" if balance < -0.005 else "مُسدَّد"),
        })

    st.dataframe(
        pd.DataFrame(table_rows),
        hide_index=True,
        column_config={"الرصيد": st.column_config.NumberColumn(format="%.2f")},
    )

    ours = sum(r["الرصيد"] for r in table_rows if r["الرصيد"] > 0)
    theirs = sum(-r["الرصيد"] for r in table_rows if r["الرصيد"] < 0)
    col1, col2, col3 = st.columns(3)
    col1.metric("إجمالي المستحق لنا", ui.money(ours))
    col2.metric("إجمالي المستحق علينا", ui.money(theirs))
    col3.metric("الصافي", ui.money(ours - theirs))

    headers = ["الاسم", "النوع", "الرصيد", "الحالة"]
    pdf_rows = [[r["الاسم"], r["النوع"], ui.money(r["الرصيد"]), r["الحالة"]] for r in table_rows]
    footers = [["الإجمالي", "", ui.money(ours - theirs), f"لنا {ui.money(ours)} / علينا {ui.money(theirs)}"]]
    pdf_bytes = pdf_utils.table_pdf("أرصدة العملاء والموردين", headers, pdf_rows, footers=footers, landscape=False, size=9)
    xlsx_bytes = excel_utils.table_xlsx(
        "أرصدة الحسابات",
        headers,
        [[r["الاسم"], r["النوع"], r["الرصيد"], r["الحالة"]] for r in table_rows],
        title="أرصدة العملاء والموردين",
    )
    ui.download_buttons(pdf_bytes, xlsx_bytes, "أرصدة_الحسابات")


def show():
    ui.page_header("monitoring", "الأرصدة", "المخزون وأرصدة الحسابات")
    tab1, tab2 = st.tabs(["المخزون", "العملاء والموردون"])
    with tab1:
        stock_tab()
    with tab2:
        parties_tab()
