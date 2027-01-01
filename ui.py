"""عناصر الواجهة المشتركة: الإعدادات العامة، الاتجاه من اليمين لليسار، والقائمة."""

from datetime import date, datetime

import streamlit as st

import auth

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@300;400;500;600;700&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200');

:root {
    --ap-bg: #f4f6f9;
    --ap-surface: #ffffff;
    --ap-ink: #0f172a;
    --ap-muted: #6b7688;
    --ap-line: #e5e8ef;
    --ap-primary: #0d7a70;
    --ap-primary-soft: #e6f4f2;
    --ap-radius: 16px;
    --ap-shadow: 0 1px 2px rgba(15, 23, 42, .04), 0 10px 30px rgba(15, 23, 42, .05);
}

html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"],
button, input, textarea, select, .stMarkdown, [data-testid="stMetricValue"],
[data-testid="stMetricLabel"], [data-testid="stDataFrame"] {
    font-family: 'IBM Plex Sans Arabic', system-ui, -apple-system, 'Segoe UI', Tahoma, sans-serif !important;
}

html, body, [data-testid="stAppViewContainer"] { direction: rtl; background: var(--ap-bg); }
.block-container { padding-top: 2rem; padding-bottom: 3.5rem; max-width: 1180px; }

h1, h2, h3, h4, h5, h6 { color: var(--ap-ink); font-weight: 600; letter-spacing: -.01em; }
p, label, li { color: var(--ap-ink); }
hr { border-color: var(--ap-line); }

/* ---------- الشريط الجانبي ---------- */
[data-testid="stSidebar"] {
    direction: rtl;
    background: #0b1526;
    border-left: 1px solid rgba(255, 255, 255, .06);
}
[data-testid="stSidebar"] > div { padding-top: .4rem; }
[data-testid="stSidebar"] * { color: #dbe3ee; }
[data-testid="stSidebar"] hr { border-color: rgba(255, 255, 255, .08); }
[data-testid="stSidebar"] [role="radiogroup"] { gap: 2px; }
[data-testid="stSidebar"] [role="radiogroup"] > label {
    border-radius: 12px;
    padding: 9px 12px;
    margin: 1px 0;
    transition: background .15s ease, box-shadow .15s ease;
}
[data-testid="stSidebar"] [role="radiogroup"] > label:hover { background: rgba(255, 255, 255, .06); }
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
    background: rgba(13, 122, 112, .22);
    box-shadow: inset 0 0 0 1px rgba(94, 234, 212, .35);
}
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) p { color: #ffffff; font-weight: 600; }
[data-testid="stSidebar"] [role="radiogroup"] p { font-size: .95rem; }
[data-testid="stSidebar"] .stButton > button {
    background: rgba(255, 255, 255, .06);
    border: 1px solid rgba(255, 255, 255, .12);
    color: #e2e8f0;
}
[data-testid="stSidebar"] .stButton > button:hover { background: rgba(255, 255, 255, .12); }

.ap-brand { display: flex; align-items: center; gap: 10px; padding: 4px 4px 14px; }
.ap-logo {
    width: 38px; height: 38px; border-radius: 12px; display: grid; place-items: center;
    background: linear-gradient(135deg, #0d7a70, #16a394); color: #fff; font-weight: 700; font-size: 15px;
    box-shadow: 0 6px 16px rgba(13, 122, 112, .35);
}
.ap-brand-name { font-size: 1.02rem; font-weight: 700; color: #fff; letter-spacing: .02em; }
.ap-brand-sub { font-size: .74rem; color: #8fa1b8; }

.ap-user {
    display: flex; align-items: center; gap: 10px; padding: 10px 12px; margin-top: 6px;
    border-radius: 12px; background: rgba(255, 255, 255, .05);
    border: 1px solid rgba(255, 255, 255, .07);
}
.ap-avatar {
    width: 32px; height: 32px; border-radius: 10px; display: grid; place-items: center;
    background: rgba(94, 234, 212, .18); color: #5eead4; font-weight: 600; font-size: .85rem;
}
.ap-user-name { font-size: .88rem; color: #f1f5f9; font-weight: 600; line-height: 1.2; }
.ap-user-role { font-size: .72rem; color: #93a4bb; }

/* ---------- ترويسة الصفحة ---------- */
.ap-head { display: flex; align-items: center; gap: 14px; margin: 0 0 18px; }
.ap-head-ic {
    width: 44px; height: 44px; border-radius: 14px; display: grid; place-items: center;
    background: var(--ap-primary-soft); color: var(--ap-primary);
    font-family: 'Material Symbols Rounded'; font-size: 24px; font-variation-settings: 'FILL' 1, 'wght' 400;
}
.ap-head-title { font-size: 1.5rem; font-weight: 700; color: var(--ap-ink); line-height: 1.25; }
.ap-head-sub { font-size: .85rem; color: var(--ap-muted); margin-top: 2px; }

.ap-section { display: flex; align-items: center; gap: 8px; margin: 6px 0 10px; }
.ap-section .material-symbols-rounded {
    font-size: 20px; color: var(--ap-primary); font-variation-settings: 'FILL' 1, 'wght' 400;
}
.ap-section-text { font-size: 1.05rem; font-weight: 600; color: var(--ap-ink); }

/* ---------- الحقول والأزرار ---------- */
.stTextInput input, .stNumberInput input, .stTextArea textarea, .stDateInput input {
    direction: rtl; text-align: right; color: var(--ap-ink) !important;
}
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div, [data-baseweb="base-input"] {
    border-radius: 12px !important;
    border-color: var(--ap-line) !important;
    background: #fff !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within, [data-baseweb="select"] > div:focus-within {
    border-color: var(--ap-primary) !important;
    box-shadow: 0 0 0 3px rgba(13, 122, 112, .12) !important;
}
div[data-baseweb="select"] { direction: rtl; }
[data-testid="stWidgetLabel"] p { font-size: .85rem; color: var(--ap-muted); font-weight: 500; }

.stButton > button, [data-testid="stFormSubmitButton"] > button, [data-testid="stDownloadButton"] > button {
    border-radius: 12px;
    border: 1px solid var(--ap-line);
    background: #fff;
    color: var(--ap-ink);
    font-weight: 500;
    font-size: .9rem;
    padding: .5rem 1rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, .04);
    transition: background .15s ease, border-color .15s ease, transform .05s ease;
}
.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover {
    border-color: #cbd5e1; background: #f8fafc;
}
.stButton > button:active { transform: translateY(1px); }
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"] {
    background: var(--ap-primary) !important;
    border-color: transparent !important;
    color: #fff !important;
    box-shadow: 0 6px 16px rgba(13, 122, 112, .25);
}
.stButton > button[kind="primary"]:hover { background: #0b6a62 !important; }

/* ---------- البطاقات والجداول ---------- */
[data-testid="stMetric"] {
    background: var(--ap-surface);
    border: 1px solid var(--ap-line);
    border-radius: var(--ap-radius);
    padding: 16px 18px;
    box-shadow: var(--ap-shadow);
}
[data-testid="stMetricLabel"] p { font-size: .82rem; color: var(--ap-muted) !important; }
[data-testid="stMetricValue"] { font-size: 1.5rem; font-weight: 700; color: var(--ap-ink); }

[data-testid="stForm"] {
    border: 1px solid var(--ap-line);
    border-radius: 18px;
    background: var(--ap-surface);
    padding: 18px 20px;
    box-shadow: var(--ap-shadow);
}
[data-testid="stExpander"] details {
    border: 1px solid var(--ap-line);
    border-radius: 14px;
    background: var(--ap-surface);
    box-shadow: 0 1px 2px rgba(15, 23, 42, .03);
}
[data-testid="stDataFrame"] { border: 1px solid var(--ap-line); border-radius: 14px; overflow: hidden; background: #fff; }
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stTabs"] button { font-weight: 500; }
</style>
"""

MENU = [
    ("dashboard", "الرئيسية"),
    ("in", "الوارد"),
    ("out", "الصادر"),
    ("parties", "العملاء والموردون"),
    ("products", "الأصناف"),
    ("payments", "الواردات والمدفوعات"),
    ("balances", "الأرصدة"),
    ("reports", "التقارير"),
    ("settings", "الإعدادات"),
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


def page_header(icon, title, subtitle=""):
    """ترويسة صفحة حديثة: أيقونة داخل مربع + عنوان + سطر توضيحي."""
    sub = f'<div class="ap-head-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f'<div class="ap-head">'
        f'<div class="ap-head-ic">{icon}</div>'
        f'<div><div class="ap-head-title">{title}</div>{sub}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def section(icon, title):
    """عنوان قسم بأيقونة."""
    st.markdown(
        f'<div class="ap-section">'
        f'<span class="material-symbols-rounded">{icon}</span>'
        f'<span class="ap-section-text">{title}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )


def brand():
    st.sidebar.markdown(
        '<div class="ap-brand">'
        '<div class="ap-logo">AP</div>'
        '<div><div class="ap-brand-name">AGRO POWER</div>'
        '<div class="ap-brand-sub">إدارة الأذونات والحسابات</div></div>'
        "</div>",
        unsafe_allow_html=True,
    )


def user_chip(user):
    if not user:
        return
    name = (user.get("full_name") or user.get("username") or "?")[:1]
    st.sidebar.markdown(
        f'<div class="ap-user">'
        f'<div class="ap-avatar">{name}</div>'
        f'<div><div class="ap-user-name">{user.get("full_name") or user.get("username")}</div>'
        f'<div class="ap-user-role">{auth.ROLE_LABELS.get(user.get("role"), user.get("role"))}</div></div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def sidebar():
    user = auth.current_user()
    brand()
    labels = [label for _, label in MENU]
    choice = st.sidebar.radio(
        "القائمة الرئيسية", labels, key="main_menu", label_visibility="collapsed"
    )
    st.sidebar.divider()
    user_chip(user)
    if st.sidebar.button("تسجيل الخروج", key="logout_button"):
        auth.logout()
        st.rerun()
    st.sidebar.caption("النسخة 1 · قاعدة بيانات مشتركة")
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
    if st.button("إعادة المحاولة"):
        st.cache_resource.clear()
        st.rerun()


def secrets_missing():
    st.title("AGRO POWER")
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
                "تحميل PDF",
                data=pdf_bytes,
                file_name=f"{base_name}.pdf",
                mime="application/pdf",
                key=f"dl_pdf_{base_name}",
            )
    with col2:
        if xlsx_bytes:
            st.download_button(
                "تحميل Excel",
                data=xlsx_bytes,
                file_name=f"{base_name}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"dl_xlsx_{base_name}",
            )


def empty_state(message):
    st.info(message)
