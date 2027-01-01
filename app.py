"""AGRO POWER — برنامج إدارة الأذونات والحسابات.

نقطة البداية: تسجيل الدخول ثم القائمة الجانبية.
"""

import streamlit as st

import auth
import balances
import constants
import dashboard
import db
import importer
import parties
import payments
import products
import reports
import schema
import settings_page
import transactions
import ui

ui.page_config()
ui.inject_css()

# ---------------------------------------------------------------- قاعدة البيانات
try:
    schema.ensure_schema()
except db.DBNotConfigured:
    ui.secrets_missing()
    st.stop()
except Exception as exc:
    ui.connection_error(exc)
    st.stop()

# ---------------------------------------------------------------- تسجيل الدخول
if not auth.current_user():
    auth.login_screen()
    st.stop()

# ---------------------------------------------------------------- التوجيه
page = ui.sidebar()

if page == "dashboard":
    dashboard.show()
elif page == "in":
    transactions.show(constants.T_IN)
elif page == "out":
    transactions.show(constants.T_OUT)
elif page == "parties":
    parties.show()
elif page == "products":
    products.show()
elif page == "payments":
    payments.show()
elif page == "balances":
    balances.show()
elif page == "reports":
    reports.show()
elif page == "import":
    importer.show()
elif page == "settings":
    settings_page.show()
else:
    dashboard.show()
