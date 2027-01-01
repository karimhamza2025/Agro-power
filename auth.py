"""تسجيل الدخول والصلاحيات.

ثلاث صلاحيات:
- admin     : كل شيء (إضافة/تعديل/حذف + إدارة المستخدمين + النسخ الاحتياطي)
- data_entry: إضافة وتعديل بدون حذف
- viewer    : مشاهدة وتقارير فقط

أول تشغيل: لا يوجد أي مستخدم، فيتم إنشاء المدير بكود SETUP_CODE الموجود في إعدادات Streamlit.
"""

import hashlib
import hmac
import os

import streamlit as st

import db

ROLE_ADMIN = "admin"
ROLE_ENTRY = "data_entry"
ROLE_VIEW = "viewer"

ROLE_LABELS = {
    ROLE_ADMIN: "مدير النظام",
    ROLE_ENTRY: "مدخل بيانات",
    ROLE_VIEW: "مشاهدة فقط",
}
ROLE_ORDER = [ROLE_ADMIN, ROLE_ENTRY, ROLE_VIEW]

PERMISSIONS = {
    ROLE_ADMIN: {"view", "add", "edit", "delete", "manage"},
    ROLE_ENTRY: {"view", "add", "edit"},
    ROLE_VIEW: {"view"},
}

_ITERATIONS = 200_000


# ---------------------------------------------------------------- كلمات المرور
def hash_password(password, salt_hex=None):
    salt = bytes.fromhex(salt_hex) if salt_hex else os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"), salt, _ITERATIONS)
    return salt.hex(), digest.hex()


def verify_password(password, salt_hex, password_hash):
    try:
        _, digest = hash_password(password, salt_hex)
        return hmac.compare_digest(digest, str(password_hash))
    except Exception:
        return False


# ---------------------------------------------------------------- الجلسة
def current_user():
    return st.session_state.get("user")


def _login(user):
    st.session_state["user"] = {
        "id": user["id"],
        "username": user["username"],
        "full_name": user.get("full_name") or user["username"],
        "role": user["role"],
    }


def logout():
    st.session_state.pop("user", None)
    for key in ("edit_party_id", "edit_product_id", "edit_tx_id", "edit_payment_id"):
        st.session_state.pop(key, None)


def can(action):
    user = current_user()
    if not user:
        return False
    return action in PERMISSIONS.get(user["role"], set())


def require(action, message=None):
    if not can(action):
        st.error(message or "ليس لديك صلاحية لهذا الإجراء. راجع مدير النظام.")
        st.stop()


def is_admin():
    return can("manage")


# ---------------------------------------------------------------- المستخدمون
def users_count():
    return db.scalar("SELECT count(*) FROM users", default=0)


def get_users():
    return db.query(
        "SELECT id, username, full_name, role, is_active, created_at, last_login_at "
        "FROM users ORDER BY id"
    )


def find_user(username):
    rows = db.query_dict(
        "SELECT id, username, full_name, role, password_hash, salt, is_active "
        "FROM users WHERE lower(username) = lower(%s)",
        (username.strip(),),
    )
    return rows[0] if rows else None


def create_user(username, password, role, full_name=""):
    salt, digest = hash_password(password)
    return db.insert(
        "INSERT INTO users (username, full_name, role, password_hash, salt) "
        "VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (username.strip(), full_name.strip(), role, digest, salt),
    )


def set_password(user_id, password):
    salt, digest = hash_password(password)
    db.execute(
        "UPDATE users SET password_hash = %s, salt = %s WHERE id = %s",
        (digest, salt, user_id),
    )


def set_role(user_id, role):
    db.execute("UPDATE users SET role = %s WHERE id = %s", (role, user_id))


def set_active(user_id, active):
    db.execute("UPDATE users SET is_active = %s WHERE id = %s", (bool(active), user_id))


def authenticate(username, password):
    user = find_user(username)
    if not user or not user["is_active"]:
        return None
    if not verify_password(password, user["salt"], user["password_hash"]):
        return None
    try:
        db.execute("UPDATE users SET last_login_at = now() WHERE id = %s", (user["id"],))
    except Exception:
        pass
    return user


# ---------------------------------------------------------------- الشاشات
def _setup_code():
    try:
        return str(st.secrets["SETUP_CODE"]).strip()
    except Exception:
        return os.environ.get("SETUP_CODE", "").strip()


def _first_run():
    import ui as _ui
    _ui.section("person_add", "أول تشغيل — إنشاء حساب المدير")
    st.info(
        "لا يوجد أي مستخدم في قاعدة البيانات بعد. "
        "أدخل كود الإعداد (SETUP_CODE) الذي وضعته في إعدادات Streamlit، "
        "ثم اختر اسم المستخدم وكلمة المرور الخاصة بك كمدير للنظام."
    )

    code = _setup_code()
    if not code:
        st.error(
            "كود الإعداد SETUP_CODE غير موجود في إعدادات Streamlit. "
            "أضفه من Settings ← Secrets ثم أعد تحميل الصفحة."
        )
        return

    with st.form("first_run_form"):
        entered_code = st.text_input("كود الإعداد (SETUP_CODE)", type="password")
        username = st.text_input("اسم المستخدم للمدير", value="admin")
        full_name = st.text_input("الاسم الظاهر")
        password = st.text_input("كلمة المرور", type="password")
        confirm = st.text_input("تأكيد كلمة المرور", type="password")
        submitted = st.form_submit_button("إنشاء الحساب وبدء الاستخدام", type="primary")

    if not submitted:
        return

    if not hmac.compare_digest(str(entered_code).strip(), code):
        st.error("كود الإعداد غير صحيح.")
        return
    if len(str(username).strip()) < 3:
        st.error("اسم المستخدم يجب أن يكون 3 حروف على الأقل.")
        return
    if len(str(password)) < 6:
        st.error("كلمة المرور يجب أن تكون 6 حروف أو أرقام على الأقل.")
        return
    if password != confirm:
        st.error("كلمتا المرور غير متطابقتين.")
        return
    if users_count() > 0:
        st.warning("تم إنشاء المدير بالفعل. أعد تحميل الصفحة لتسجيل الدخول.")
        return

    user_id = create_user(username, password, ROLE_ADMIN, full_name or username)
    db.log_action(username, "إنشاء حساب المدير", "أول تشغيل")
    _login({"id": user_id, "username": username.strip(), "full_name": full_name, "role": ROLE_ADMIN})
    st.success("تم إنشاء حساب المدير بنجاح")
    st.rerun()


def _login_form():
    import ui as _ui
    _ui.section("lock", "تسجيل الدخول")
    with st.form("login_form"):
        username = st.text_input("اسم المستخدم")
        password = st.text_input("كلمة المرور", type="password")
        submitted = st.form_submit_button("دخول", type="primary")

    if submitted:
        user = authenticate(username, password)
        if not user:
            st.error("اسم المستخدم أو كلمة المرور غير صحيحة، أو الحساب موقوف.")
            return
        _login(user)
        db.log_action(user["username"], "تسجيل دخول")
        st.rerun()


def login_screen():
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.markdown(
            '<div style="text-align:center;margin:8px 0 18px">'
            '<div style="width:64px;height:64px;border-radius:20px;margin:0 auto 12px;'
            'display:grid;place-items:center;background:linear-gradient(135deg,#0d7a70,#16a394);'
            'color:#fff;font-weight:700;font-size:22px;box-shadow:0 10px 24px rgba(13,122,112,.35)">AP</div>'
            '<div style="font-size:1.6rem;font-weight:700;color:#0f172a;letter-spacing:.02em">AGRO POWER</div>'
            '<div style="font-size:.9rem;color:#6b7688;margin-top:4px">برنامج إدارة الأذونات والحسابات</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        try:
            count = users_count()
        except Exception as exc:
            st.error("تعذر الاتصال بقاعدة البيانات. راجع DATABASE_URL في إعدادات Streamlit.")
            with st.expander("تفاصيل الخطأ"):
                st.code(str(exc))
            st.stop()
        if count == 0:
            _first_run()
        else:
            _login_form()
