"""عناصر الواجهة المشتركة: الإعدادات العامة، الاتجاه من اليمين لليسار، والقائمة.

الأيقونات كلها SVG داخلي — مفيش أي خط أيقونات خارجي ممكن يفشل تحميله.
"""

from datetime import date, datetime

import streamlit as st

import auth

# ------------------------------------------------------------------ الأيقونات
_ICON_PATHS = {
    "grid": '<rect x="3" y="3" width="7.5" height="7.5" rx="2"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="2"/>'
            '<rect x="3" y="13.5" width="7.5" height="7.5" rx="2"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="2"/>',
    "in": '<path d="M12 3v11"/><path d="M7.5 9.5 12 14l4.5-4.5"/><path d="M4 19h16"/>',
    "out": '<path d="M12 21V10"/><path d="M7.5 14.5 12 10l4.5 4.5"/><path d="M4 5h16"/>',
    "people": '<circle cx="9" cy="8" r="3.2"/><path d="M3.5 20c0-3.2 2.5-5.8 5.5-5.8s5.5 2.6 5.5 5.8"/>'
              '<circle cx="17" cy="9.2" r="2.6"/><path d="M16.2 14.3c2.6.3 4.3 2.4 4.3 5"/>',
    "box": '<path d="M21 8.2 12 3.4 3 8.2l9 4.8 9-4.8z"/><path d="M3 8.2v7.6l9 4.8 9-4.8V8.2"/><path d="M12 13v7.6"/>',
    "card": '<rect x="2.6" y="5.6" width="18.8" height="12.8" rx="3"/><circle cx="12" cy="12" r="2.6"/>'
            '<path d="M6.2 12h.01M17.8 12h.01"/>',
    "chart": '<path d="M4 20V11"/><path d="M10 20V4.5"/><path d="M16 20v-6.5"/><path d="M21 20H3"/>',
    "file": '<path d="M6.5 3h7l4.5 4.5V21h-11.5z"/><path d="M13.5 3v4.5H18"/><path d="M9.2 12.5h5.6M9.2 16h5.6"/>',
    "gear": '<circle cx="12" cy="12" r="3.1"/><path d="M12 2.8v2.6M12 18.6v2.6M3.6 12h2.6M17.8 12h2.6'
            'M6.1 6.1l1.9 1.9M16 16l1.9 1.9M17.9 6.1 16 8M8 16l-1.9 1.9"/>',
    "lock": '<rect x="4.8" y="10.5" width="14.4" height="10.2" rx="2.6"/><path d="M8.4 10.5V7.8a3.6 3.6 0 0 1 7.2 0v2.7"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "pencil": '<path d="M4 20h4l10.5-10.5-4-4L4 16v4z"/><path d="M13.5 5.5l4 4"/>',
    "check": '<circle cx="12" cy="12" r="8.6"/><path d="M8.4 12.4l2.4 2.4 4.8-5"/>',
    "search": '<circle cx="11" cy="11" r="6.4"/><path d="M16 16l4.2 4.2"/>',
    "upload": '<path d="M12 16V4"/><path d="M7.5 8.5 12 4l4.5 4.5"/><path d="M4 20h16"/>',
    "download": '<path d="M12 4v12"/><path d="M7.5 11.5 12 16l4.5-4.5"/><path d="M4 20h16"/>',
    "clock": '<circle cx="12" cy="12" r="8.6"/><path d="M12 7.4V12l3.2 2"/>',
    "info": '<circle cx="12" cy="12" r="8.6"/><path d="M12 11v5.4"/><path d="M12 7.9h.01"/>',
    "sliders": '<path d="M4 8h16M4 16h16"/><circle cx="9" cy="8" r="2.2"/><circle cx="15" cy="16" r="2.2"/>',
    "truck": '<path d="M3 6.5h10v9H3z"/><path d="M13 9.5h4l3 3v3h-7z"/><circle cx="7" cy="18" r="1.8"/>'
             '<circle cx="17" cy="18" r="1.8"/>',
    "list": '<path d="M8 6h12M8 12h12M8 18h12"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
    "dot": '<circle cx="12" cy="12" r="3.4"/>',
}

_ALIASES = {
    "dashboard": "grid", "monitoring": "chart", "table_rows": "list", "table_view": "list",
    "view_column": "sliders", "receipt_long": "file", "description": "file", "inventory_2": "box",
    "groups": "people", "group": "people", "person_add": "plus", "add_box": "plus",
    "add_card": "plus", "edit": "pencil", "task_alt": "check", "upload_file": "upload",
    "backup": "download", "history": "clock", "payments": "card", "settings": "gear",
    "arrow_downward": "in", "arrow_upward": "out", "local_shipping": "truck",
}

MENU = [
    ("dashboard", "الرئيسية", "grid"),
    ("in", "الوارد", "in"),
    ("out", "الصادر", "out"),
    ("parties", "العملاء والموردون", "people"),
    ("products", "الأصناف", "box"),
    ("payments", "الواردات والمدفوعات", "card"),
    ("balances", "الأرصدة", "chart"),
    ("reports", "التقارير", "file"),
    ("settings", "الإعدادات", "gear"),
]


def icon_name(name):
    return _ALIASES.get(name, name if name in _ICON_PATHS else "dot")


def svg(name, size=20, stroke=1.8):
    """أيقونة SVG داخلية جاهزة للعرض في HTML."""
    body = _ICON_PATHS.get(icon_name(name), _ICON_PATHS["dot"])
    return (
        f'<svg class="ap-svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{body}</svg>'
    )


def _mask(name):
    """نفس الأيقونة كـ data-uri للاستخدام في CSS mask."""
    body = _ICON_PATHS.get(icon_name(name), _ICON_PATHS["dot"])
    svg_markup = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" '
        'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">' + body + "</svg>"
    )
    encoded = svg_markup.replace("<", "%3C").replace(">", "%3E").replace("#", "%23").replace('"', "%22")
    return "url(\"data:image/svg+xml;charset=utf-8," + encoded + "\")"


def _menu_icons_css(scope):
    """لكل عنصر في القائمة: أيقونة SVG كمتغير CSS يورّثه العنصر الداخلي."""
    rules = []
    for index, (_, _, icon) in enumerate(MENU):
        # كل خيار ملفوف في div لوحده، فبنربط الأيقونة بقيمة الـ input (0,1,2...)
        rules.append(
            f'{scope} [data-testid="stRadioOption"]:has(input[value="{index}"]) {{ --ap-ic: {_mask(icon)}; }}'
        )
    return "\n".join(rules)


# ------------------------------------------------------------------ الثيمات
THEMES = {
    # A — فاتح وهادئ: شريط جانبي أبيض على صفحة رمادية فاتحة، لمسة أخضر مزرق
    "a": {
        "name": "فاتح وهادئ",
        "css": """
:root {
  --ap-bg: #f5f6f8; --ap-surface: #ffffff; --ap-ink: #0f172a; --ap-muted: #6b7688;
  --ap-line: #e6e8ef; --ap-accent: #0d7a70; --ap-accent-soft: #e6f4f2; --ap-accent-ink: #ffffff;
  --ap-side-bg: #ffffff; --ap-side-ink: #3f4a5a; --ap-side-muted: #8a94a6; --ap-side-line: #eceef3;
  --ap-radius: 16px; --ap-shadow: 0 1px 2px rgba(15,23,42,.04), 0 10px 30px rgba(15,23,42,.05);
}
[data-testid="stAppViewContainer"] { background: var(--ap-bg); }
[data-testid="stSidebar"] { background: var(--ap-side-bg); border-left: 1px solid var(--ap-side-line); }
[data-testid="stSidebar"] * { color: var(--ap-side-ink); }
[data-testid="stSidebar"] hr { border-color: var(--ap-side-line); }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) {
  background: var(--ap-accent-soft); box-shadow: inset 3px 0 0 var(--ap-accent);
}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) p { color: var(--ap-accent); font-weight: 600; }
[data-testid="stSidebar"] .stButton > button { background: #fff; border: 1px solid var(--ap-line); color: var(--ap-ink); }
.ap-brand-name { color: var(--ap-ink) !important; }
.ap-logo { background: var(--ap-accent); color: #fff; }
.ap-user { background: var(--ap-bg); border: 1px solid var(--ap-line); }
.ap-user-name { color: var(--ap-ink) !important; }
.ap-user-role { color: var(--ap-muted) !important; }
.ap-avatar { background: var(--ap-accent-soft); color: var(--ap-accent); }
""",
    },
    # B — شريط أيقونات رفيع: القائمة أعمدة أيقونات فقط، والاسم يظهر عند المرور
    "b": {
        "name": "شريط أيقونات رفيع",
        "css": """
:root {
  --ap-bg: #ffffff; --ap-surface: #ffffff; --ap-ink: #101828; --ap-muted: #667085;
  --ap-line: #eaecf0; --ap-accent: #4f46e5; --ap-accent-soft: #eef0ff; --ap-accent-ink: #ffffff;
  --ap-side-bg: #101828; --ap-side-ink: #cbd5e1; --ap-side-muted: #94a3b8; --ap-side-line: #1f2937;
  --ap-radius: 14px; --ap-shadow: 0 1px 2px rgba(16,24,40,.06), 0 12px 24px rgba(16,24,40,.06);
}
[data-testid="stAppViewContainer"] { background: var(--ap-bg); }
[data-testid="stSidebar"] {
  background: var(--ap-side-bg); border-left: none;
  width: 92px !important; min-width: 92px !important; max-width: 92px !important;
}
[data-testid="stSidebar"] > div { width: 92px !important; padding-left: 6px; padding-right: 6px; }
[data-testid="stSidebar"] * { color: var(--ap-side-ink); }
[data-testid="stSidebar"] hr { border-color: var(--ap-side-line); }
[data-testid="stSidebar"] [role="radiogroup"] { gap: 6px; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] {
  padding: 11px 0; border-radius: 12px; position: relative; justify-content: center;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div { justify-content: center; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] p { font-size: 0 !important; line-height: 0; }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover p {
  font-size: .85rem !important; line-height: 1.4;
  position: absolute; right: 100%; margin-right: 10px; top: 50%; transform: translateY(-50%);
  background: #101828; color: #fff !important; padding: 6px 12px; border-radius: 8px;
  white-space: nowrap; box-shadow: 0 8px 20px rgba(16,24,40,.25); z-index: 9999;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) { background: var(--ap-accent); }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) > div > div:first-child { background-color: #fff; }
[data-testid="stSidebar"] .stButton > button { background: rgba(255,255,255,.08); border: none; color: #e2e8f0; padding: 6px; }
[data-testid="stSidebar"] .stButton > button p { font-size: 0 !important; }
.ap-brand { justify-content: center; padding-bottom: 10px; }
.ap-brand-name { display: none; }
.ap-user { justify-content: center; padding: 8px 0; background: rgba(255,255,255,.06); border: none; }
.ap-user-name, .ap-user-role { display: none; }
""",
    },
    # C — داكن غامق: صفحة داكنة وشريط داكن ولمسة ذهبية
    "c": {
        "name": "داكن ولمسة ذهبية",
        "css": """
:root {
  --ap-bg: #0f1419; --ap-surface: #161d24; --ap-ink: #f2f4f7; --ap-muted: #98a2b3;
  --ap-line: #232c36; --ap-accent: #e8b04b; --ap-accent-soft: #2a2417; --ap-accent-ink: #1a1206;
  --ap-side-bg: #0b1015; --ap-side-ink: #d7dee7; --ap-side-muted: #8b98a8; --ap-side-line: #1b232c;
  --ap-radius: 14px; --ap-shadow: 0 1px 0 rgba(255,255,255,.03), 0 14px 34px rgba(0,0,0,.35);
}
[data-testid="stAppViewContainer"] { background: var(--ap-bg); }
[data-testid="stSidebar"] { background: var(--ap-side-bg); border-left: 1px solid var(--ap-side-line); }
[data-testid="stSidebar"] * { color: var(--ap-side-ink); }
[data-testid="stSidebar"] hr { border-color: var(--ap-side-line); }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) {
  background: var(--ap-accent-soft); box-shadow: inset 3px 0 0 var(--ap-accent);
}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) p { color: var(--ap-accent); font-weight: 600; }
[data-testid="stSidebar"] .stButton > button { background: #161d24; border: 1px solid var(--ap-line); color: var(--ap-ink); }
h1, h2, h3, h4, h5, h6, p, label, li { color: var(--ap-ink); }
.ap-brand-name { color: #fff !important; }
.ap-logo { background: var(--ap-accent); color: var(--ap-accent-ink); }
.ap-user { background: #161d24; border: 1px solid var(--ap-line); }
.ap-user-name { color: var(--ap-ink) !important; }
.ap-user-role { color: var(--ap-muted) !important; }
.ap-avatar { background: var(--ap-accent-soft); color: var(--ap-accent); }
[data-testid="stMetric"] { background: var(--ap-surface); }
[data-testid="stForm"], [data-testid="stExpander"] details { background: var(--ap-surface); }
[data-testid="stDataFrame"] { background: var(--ap-surface); }
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div, [data-baseweb="base-input"] {
  background: #101720 !important; border-color: var(--ap-line) !important;
}
[data-testid="stHeader"] svg { fill: #98a2b3 !important; color: #98a2b3 !important; }
[data-testid="stAlertContainer"] { background: var(--ap-surface) !important; border: 1px solid var(--ap-line) !important; }
[data-testid="stAlertContainer"] p, [data-testid="stAlertContainer"] span, [data-testid="stAlertContainer"] div { color: var(--ap-ink) !important; }
[data-testid="stAlertContainer"] svg { fill: var(--ap-accent) !important; color: var(--ap-accent) !important; }
[data-testid="stAppViewContainer"] .stMarkdown p, [data-testid="stAppViewContainer"] .stMarkdown li { color: var(--ap-ink); }
[data-testid="stCaptionContainer"] p { color: var(--ap-muted) !important; }
[data-testid="stDataFrame"] { border: 1px solid var(--ap-line) !important; }
input, textarea { color: var(--ap-ink) !important; }
.stButton > button, [data-testid="stFormSubmitButton"] > button, [data-testid="stDownloadButton"] > button {
  background: #161d24; border-color: var(--ap-line); color: var(--ap-ink);
}
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"] {
  background: var(--ap-accent) !important; color: var(--ap-accent-ink) !important;
}
[data-testid="stMetricLabel"] p { color: var(--ap-muted) !important; }
[data-testid="stMetricValue"] { color: var(--ap-ink); }
""",
    },
}

BASE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@300;400;500;600;700&display=swap');

html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"],
button, input, textarea, select, .stMarkdown, [data-testid="stMetricValue"],
[data-testid="stMetricLabel"], [data-testid="stDataFrame"] {
    font-family: 'IBM Plex Sans Arabic', system-ui, -apple-system, 'Segoe UI', Tahoma, sans-serif !important;
}
html, body, [data-testid="stAppViewContainer"] { direction: rtl; }
.block-container { padding-top: 2rem; padding-bottom: 3.5rem; max-width: 1180px; }
h1, h2, h3, h4, h5, h6 { font-weight: 600; letter-spacing: -.01em; }
hr { border-color: var(--ap-line); }
.ap-svg { display: inline-block; vertical-align: middle; }

/* الشريط الجانبي العام */
[data-testid="stSidebar"] { direction: rtl; }
[data-testid="stSidebar"] [role="radiogroup"] { gap: 2px; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] {
    border-radius: 12px; padding: 9px 12px; margin: 1px 0;
    transition: background .15s ease, box-shadow .15s ease;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover { background: rgba(127,127,127,.12); }
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div { gap: 10px; align-items: center; }
/* دائرة الراديو نفسها بقت أيقونة SVG */
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child {
    width: 20px; height: 20px; flex: 0 0 20px; border: 0 !important; border-radius: 0;
    background-color: currentColor; opacity: .9;
    -webkit-mask-image: var(--ap-ic); mask-image: var(--ap-ic);
    -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat;
    -webkit-mask-position: center; mask-position: center;
    -webkit-mask-size: 20px 20px; mask-size: 20px 20px;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child > div { display: none !important; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] p { font-size: .95rem; margin: 0; }
[data-testid="stCaptionContainer"] p, [data-testid="stCaptionContainer"] { text-align: right; }

.ap-brand { display: flex; align-items: center; gap: 10px; padding: 4px 4px 14px; }
.ap-logo {
    width: 38px; height: 38px; border-radius: 12px; display: grid; place-items: center;
    font-weight: 700; font-size: 15px; box-shadow: 0 6px 16px rgba(13,122,112,.28);
}
.ap-brand-name { font-size: 1.02rem; font-weight: 700; letter-spacing: .02em; }
.ap-user { display: flex; align-items: center; gap: 10px; padding: 10px 12px; margin-top: 6px; border-radius: 12px; }
.ap-avatar { width: 32px; height: 32px; border-radius: 10px; display: grid; place-items: center; font-weight: 600; font-size: .85rem; }
.ap-user-name { font-size: .88rem; font-weight: 600; line-height: 1.2; }
.ap-user-role { font-size: .72rem; }

/* ترويسة الصفحة */
.ap-head { display: flex; align-items: center; gap: 14px; margin: 0 0 18px; }
.ap-head-ic {
    width: 44px; height: 44px; border-radius: 14px; display: grid; place-items: center;
    background: var(--ap-accent-soft); color: var(--ap-accent);
}
.ap-head-title { font-size: 1.5rem; font-weight: 700; line-height: 1.25; color: var(--ap-ink); }
.ap-head-sub { font-size: .85rem; color: var(--ap-muted); margin-top: 2px; }

.ap-section { display: flex; align-items: center; gap: 8px; margin: 6px 0 10px; color: var(--ap-accent); }
.ap-section-text { font-size: 1.05rem; font-weight: 600; color: var(--ap-ink); }

/* الحقول والأزرار */
.stTextInput input, .stNumberInput input, .stTextArea textarea, .stDateInput input {
    direction: rtl; text-align: right;
}
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div, [data-baseweb="base-input"] {
    border-radius: 12px !important;
}
[data-testid="stWidgetLabel"] p { font-size: .85rem; color: var(--ap-muted); font-weight: 500; }
.stButton > button, [data-testid="stFormSubmitButton"] > button, [data-testid="stDownloadButton"] > button {
    border-radius: 12px; font-weight: 500; font-size: .9rem; padding: .5rem 1rem;
    transition: background .15s ease, border-color .15s ease, transform .05s ease;
}
.stButton > button:active { transform: translateY(1px); }
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"] {
    border-color: transparent !important; box-shadow: 0 6px 16px rgba(13,122,112,.22);
}

/* البطاقات */
[data-testid="stMetric"] {
    border: 1px solid var(--ap-line); border-radius: var(--ap-radius);
    padding: 16px 18px; box-shadow: var(--ap-shadow);
}
[data-testid="stMetricLabel"] p { font-size: .82rem; }
[data-testid="stMetricValue"] { font-size: 1.5rem; font-weight: 700; }
[data-testid="stForm"] { border: 1px solid var(--ap-line); border-radius: 18px; padding: 18px 20px; box-shadow: var(--ap-shadow); }
[data-testid="stExpander"] details { border: 1px solid var(--ap-line); border-radius: 14px; }
[data-testid="stDataFrame"] { border: 1px solid var(--ap-line); border-radius: 14px; overflow: hidden; }
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stHeader"] { background: transparent !important; }
</style>
"""


def current_theme():
    try:
        value = st.query_params.get("t", "a")
    except Exception:
        value = "a"
    if isinstance(value, list):
        value = value[0] if value else "a"
    return value if value in THEMES else "a"


def page_config():
    st.set_page_config(
        page_title="Agro Power",
        page_icon="🚢",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def inject_css():
    theme = current_theme()
    st.markdown(BASE_CSS + "<style>" + THEMES[theme]["css"] + "</style>", unsafe_allow_html=True)
    st.markdown(
        "<style>" + _menu_icons_css('[data-testid="stSidebar"]') + "</style>",
        unsafe_allow_html=True,
    )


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
    sub = f'<div class="ap-head-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f'<div class="ap-head"><div class="ap-head-ic">{svg(icon, 24)}</div>'
        f'<div><div class="ap-head-title">{title}</div>{sub}</div></div>',
        unsafe_allow_html=True,
    )


def section(icon, title):
    st.markdown(
        f'<div class="ap-section">{svg(icon, 20)}<span class="ap-section-text">{title}</span></div>',
        unsafe_allow_html=True,
    )


def brand():
    st.sidebar.markdown(
        '<div class="ap-brand"><div class="ap-logo">AP</div>'
        '<div><div class="ap-brand-name">AGRO POWER</div></div></div>',
        unsafe_allow_html=True,
    )


def user_chip(user):
    if not user:
        return
    initial = (user.get("full_name") or user.get("username") or "?")[:1]
    st.sidebar.markdown(
        f'<div class="ap-user"><div class="ap-avatar">{initial}</div>'
        f'<div><div class="ap-user-name">{user.get("full_name") or user.get("username")}</div>'
        f'<div class="ap-user-role">{auth.ROLE_LABELS.get(user.get("role"), user.get("role"))}</div></div></div>',
        unsafe_allow_html=True,
    )


def sidebar():
    user = auth.current_user()
    brand()
    labels = [label for _, label, _ in MENU]
    choice = st.sidebar.radio("القائمة الرئيسية", labels, key="main_menu", label_visibility="collapsed")
    st.sidebar.divider()
    user_chip(user)
    if st.sidebar.button("خروج", key="logout_button"):
        auth.logout()
        st.rerun()
    for key, label, _ in MENU:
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
    col1, col2 = st.columns(2)
    with col1:
        if pdf_bytes:
            st.download_button("تحميل PDF", data=pdf_bytes, file_name=f"{base_name}.pdf",
                               mime="application/pdf", key=f"dl_pdf_{base_name}")
    with col2:
        if xlsx_bytes:
            st.download_button(
                "تحميل Excel", data=xlsx_bytes, file_name=f"{base_name}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"dl_xlsx_{base_name}",
            )


def empty_state(message):
    st.info(message)
