"""عناصر الواجهة المشتركة: الإعدادات العامة، الاتجاه من اليمين لليسار، والقائمة."""

from datetime import date, datetime

import streamlit as st

import auth

CSS = """
<style>
    html, body, [data-testid="stAppViewContainer"] { direction: rtl; }
    [data-testid="stSidebar"] { direction: rtl; }
    [data-testid="stSidebar"] * { text-align: right; }
    h1, h2, h3, h4, h5, h6, p, label, li, div[data-testid="stMarkdownContainer"] { text-align: right; }
    [data-testid="stMetricValue"], [data-testid="stMetricLabel"] { text-align: right; direction: rtl; }
    .stTextInput input, .stNumberInput input, .stTextArea textarea,
    .stDateInput input { direction: rtl; text-align: right; }
    div[data-baseweb="select"] { direction: rtl; }
    [data-testid="stDataFrame"] { direction: rtl; }
    [data-testid="stForm"] { border: 1px solid rgba(128,128,128,0.25); padding: 12px; border-radius: 10px; }
    [data-testid="stDownloadButton"] button { width: 100%; }
    .block-container { padding-top: 1.6rem; }
    .app-card { border: 1px solid rgba(128,128,128,0.25); border-radius: 12px; padding: 12px 16px; margin-bottom: 10px; }
    .neg { color: #c0392b; font-weight: 700; }
    .pos { color: #1e8449; font-weight: 700; }
</style>
"""

MENU = [
    ("dashboard", "📊 الرئيسية"),
    ("in", "📥 الوارد"),
    ("out", "📤 الصادر"),
    ("parties", "👥 العملاء والموردين"),
    ("products", "📦 الأصناف"),
    ("payments", "💰 الواردات والمدفوعات"),
    ("balances", "📈 الأرصدة"),
    ("reports", "📋 التقارير"),
    ("settings", "⚙️ الإعدادات"),
]


def page_config():
    st.set_page_config(
        page_title="Agro Power",
        page_icon="🚢",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def money(value):
    try:
        return f"{float(value):,.2f}"
    except Exception:
        return "0.00"


def qty(value):
    try:
        number = float(value)
    except Exception:
        return "0"
    if abs(number - round(number)) < 0.0005:
        return f"{number:,.0f}"
    return f"{number:,.3f}".rstrip("0").rstrip(".")


def fmt_date(value):
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")
    return str(value)[:10]


def to_date(value, default=None):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if value:
        try:
            return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
        except Exception:
            pass
    return default or date.today()


def sidebar():
    user = auth.current_user()
    st.sidebar.title("🚢 AGRO POWER")
    if user:
        st.sidebar.caption(f"👤 {user['full_name']} — {auth.ROLE_LABELS.get(user['role'], user['role'])}")
    st.sidebar.divider()
    labels = [label for _, label in MENU]
    choice = st.sidebar.radio("القائمة الرئيسية", labels, key="main_menu")
    st.sidebar.divider()
    if st.sidebar.button("🚪 خروج", key="logout_button"):
        auth.logout()
        st.rerun()
    st.sidebar.caption("النسخة 1 — تعمل على قاعدة بيانات مشتركة")
    for key, label in MENU:
        if label == choice:
            return key
    return "dashboard"


def connection_error(exc):
    st.error("تعذر الاتصال بقاعدة البيانات.")
    st.markdown(
        "راجع الإعدادات: **Settings ← Secrets** في Streamlit، وتأكد أن `DATABASE_URL` "
        "مكتوب بالكامل مع كلمة مرور قاعدة البيانات."
    )
    with st.expander("تفاصيل الخطأ الفني"):
        st.code(str(exc))
    if st.button("🔄 إعادة المحاولة"):
        st.cache_resource.clear()
        st.rerun()


def secrets_missing():
    st.title("🚢 AGRO POWER")
    st.warning("البرنامج لم يُضبط بعد على قاعدة البيانات.")
    st.markdown(
        "أضف الإعدادين التاليين في **Settings ← Secrets** داخل Streamlit Cloud:\n\n"
        "```\nDATABASE_URL = \"...\"\nSETUP_CODE = \"...\"\n```\n\n"
        "ثم اضغط **Save** وأعد تحميل الصفحة."
    )


def download_buttons(pdf_bytes, xlsx_bytes, base_name):
    """زرّي تحميل PDF وExcel جنباً إلى جنب."""
    col1, col2 = st.columns(2)
    with col1:
        if pdf_bytes:
            st.download_button(
                "📄 تحميل PDF",
                data=pdf_bytes,
                file_name=f"{base_name}.pdf",
                mime="application/pdf",
                key=f"dl_pdf_{base_name}",
            )
    with col2:
        if xlsx_bytes:
            st.download_button(
                "📊 تحميل Excel",
                data=xlsx_bytes,
                file_name=f"{base_name}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"dl_xlsx_{base_name}",
            )


def empty_state(message):
    st.info(message)
