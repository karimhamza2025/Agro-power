"""الإعدادات: كلمة المرور، المستخدمون، النسخة الاحتياطية، سجل النشاط."""

from urllib.parse import urlparse

import pandas as pd
import streamlit as st

import auth
import db
import excel_utils
import ui

TABLES = [
    ("parties", "العملاء والموردين", ["id", "name", "party_type", "phone", "address", "notes", "is_active"]),
    ("products", "الأصناف", ["id", "name", "unit", "opening_qty", "notes", "is_active"]),
    ("transactions", "الأذونات", ["id", "transaction_date", "permission_number", "transaction_type", "party_id",
                                   "driver_name", "car_number", "responsible_person", "notes", "created_by"]),
    ("transaction_items", "أصناف الأذونات", ["id", "transaction_id", "product_id", "quantity", "price", "value"]),
    ("payments", "الحركات المالية", ["id", "payment_date", "party_id", "payment_type", "amount",
                                     "transaction_id", "notes", "created_by"]),
    ("users", "المستخدمون", ["id", "username", "full_name", "role", "is_active"]),
]


def _change_own_password():
    ui.section("lock", "تغيير كلمة المرور")
    user = auth.current_user()
    with st.form("change_password"):
        current = st.text_input("كلمة المرور الحالية", type="password")
        new = st.text_input("كلمة المرور الجديدة", type="password")
        confirm = st.text_input("تأكيد كلمة المرور الجديدة", type="password")
        submitted = st.form_submit_button("تغيير كلمة المرور", type="primary")

    if submitted:
        stored = auth.find_user(user["username"])
        if not stored or not auth.verify_password(current, stored["salt"], stored["password_hash"]):
            st.error("كلمة المرور الحالية غير صحيحة.")
        elif len(new) < 6:
            st.error("كلمة المرور الجديدة يجب أن تكون 6 حروف على الأقل.")
        elif new != confirm:
            st.error("كلمتا المرور غير متطابقتين.")
        else:
            auth.set_password(user["id"], new)
            db.log_action(user["username"], "تغيير كلمة المرور")
            st.success("تم تغيير كلمة المرور")


def _users_tab():
    ui.section("group", "المستخدمون")
    rows = auth.get_users()
    st.dataframe(
        pd.DataFrame([
            {
                "المستخدم": row[1],
                "الاسم": row[2] or "",
                "الصلاحية": auth.ROLE_LABELS.get(row[3], row[3]),
                "الحالة": "نشط" if row[4] else "موقوف",
            }
            for row in rows
        ]),
        hide_index=True,
    )

    with st.expander("إضافة مستخدم"):
        with st.form("add_user"):
            username = st.text_input("اسم المستخدم")
            full_name = st.text_input("الاسم")
            role = st.selectbox("الصلاحية", auth.ROLE_ORDER, format_func=lambda r: auth.ROLE_LABELS.get(r, r))
            password = st.text_input("كلمة المرور", type="password")
            submitted = st.form_submit_button("إضافة", type="primary")
        if submitted:
            if len(username.strip()) < 3:
                st.error("اسم المستخدم يجب أن يكون 3 حروف على الأقل.")
            elif len(password) < 6:
                st.error("كلمة المرور يجب أن تكون 6 حروف على الأقل.")
            elif auth.find_user(username):
                st.error("اسم المستخدم موجود بالفعل.")
            else:
                auth.create_user(username, password, role, full_name)
                db.log_action(auth.current_user()["username"], "إضافة مستخدم", username)
                st.success("تمت إضافة المستخدم")
                st.rerun()

    with st.expander("تعديل مستخدم"):
        labels = {f"{row[1]} ({auth.ROLE_LABELS.get(row[3], row[3])})": row[0] for row in rows}
        choice = st.selectbox("اختر المستخدم", list(labels.keys()), key="user_manage_choice")
        user_id = labels[choice]
        role = st.selectbox(
            "الصلاحية الجديدة", auth.ROLE_ORDER,
            format_func=lambda r: auth.ROLE_LABELS.get(r, r), key="user_role_choice",
        )
        new_password = st.text_input("كلمة مرور جديدة (اتركها فارغة لعدم التغيير)", type="password", key="user_new_pass")

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("حفظ الصلاحية", key="user_save_role"):
                if user_id == auth.current_user()["id"] and role != auth.ROLE_ADMIN:
                    st.error("لا يمكنك تغيير صلاحيتك أنت. اطلب من مدير آخر.")
                else:
                    auth.set_role(user_id, role)
                    db.log_action(auth.current_user()["username"], "تغيير صلاحية مستخدم", choice)
                    st.success("تم تحديث الصلاحية")
                    st.rerun()
        with col2:
            if st.button("تعيين كلمة المرور", key="user_save_pass"):
                if len(new_password) < 6:
                    st.error("كلمة المرور يجب أن تكون 6 حروف على الأقل.")
                else:
                    auth.set_password(user_id, new_password)
                    db.log_action(auth.current_user()["username"], "تعيين كلمة مرور مستخدم", choice)
                    st.success("تم تعيين كلمة المرور")
        with col3:
            if st.button("إيقاف / تنشيط", key="user_toggle"):
                if user_id == auth.current_user()["id"]:
                    st.error("لا يمكنك إيقاف حسابك أنت.")
                else:
                    current = next((row for row in rows if row[0] == user_id), None)
                    if current:
                        auth.set_active(user_id, not current[4])
                        db.log_action(auth.current_user()["username"], "تغيير حالة مستخدم", choice)
                        st.rerun()


def _backup_tab():
    ui.section("backup", "نسخة احتياطية من كل البيانات")
    st.caption("ملف Excel به ورقة لكل جدول. احتفظ به على جهازك، ويمكن فتحه بأي برنامج Excel.")
    if st.button("تجهيز النسخة الاحتياطية", type="primary"):
        sheets = []
        for table, label, columns in TABLES:
            try:
                rows = db.query(f"SELECT {', '.join(columns)} FROM {table} ORDER BY id")
                sheets.append((label, columns, [list(row) for row in rows]))
            except Exception as exc:
                st.warning(f"تعذر قراءة الجدول {label}: {exc}")
        st.session_state["backup_bytes"] = excel_utils.multi_sheet_xlsx(sheets)
        db.log_action(auth.current_user()["username"], "نسخة احتياطية")

    if st.session_state.get("backup_bytes"):
        st.download_button(
            "تحميل النسخة الاحتياطية",
            data=st.session_state["backup_bytes"],
            file_name="agro_power_backup.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )


def _audit_tab():
    ui.section("history", "سجل النشاط")
    rows = db.query(
        "SELECT ts, username, action, details FROM audit_log ORDER BY id DESC LIMIT 200"
    )
    if not rows:
        st.info("لا توجد حركات مسجلة بعد.")
        return
    st.dataframe(
        pd.DataFrame([
            {
                "الوقت": row[0].strftime("%Y-%m-%d %H:%M") if row[0] else "",
                "المستخدم": row[1] or "",
                "العملية": row[2] or "",
                "التفاصيل": row[3] or "",
            }
            for row in rows
        ]),
        hide_index=True,
    )


def _info_tab():
    ui.section("info", "معلومات النظام")
    try:
        dsn = db.get_dsn()
        parsed = urlparse(dsn)
        host = parsed.hostname or "غير معروف"
        database = (parsed.path or "/").lstrip("/") or "postgres"
        st.write(f"**الخادم:** {host}")
        st.write(f"**قاعدة البيانات:** {database}")
    except Exception as exc:
        st.error(f"لا يمكن قراءة إعداد الاتصال: {exc}")

    st.write(f"**حالة الاتصال:** {'متصلة' if db.health() else 'غير متصلة ❌'}")

    counts = []
    for table, label, _ in TABLES:
        try:
            counts.append({"الجدول": label, "عدد السجلات": db.scalar(f"SELECT count(*) FROM {table}", default=0)})
        except Exception:
            pass
    st.dataframe(pd.DataFrame(counts), hide_index=True)

    st.caption(
        "كل البيانات محفوظة في قاعدة بيانات واحدة، ويمكن الدخول عليها من أي جهاز بنفس اسم المستخدم وكلمة المرور."
    )


def show():
    ui.page_header("settings", "الإعدادات", "المستخدمون والنسخة الاحتياطية")
    user = auth.current_user()
    st.caption(f"أنت مسجل الدخول باسم: {user['username']} — {auth.ROLE_LABELS.get(user['role'], user['role'])}")

    if auth.is_admin():
        tabs = st.tabs(["حسابي", "المستخدمون", "النسخة الاحتياطية", "سجل النشاط", "النظام"])
        with tabs[0]:
            _change_own_password()
        with tabs[1]:
            _users_tab()
        with tabs[2]:
            _backup_tab()
        with tabs[3]:
            _audit_tab()
        with tabs[4]:
            _info_tab()
    else:
        _change_own_password()
        st.divider()
        _info_tab()
