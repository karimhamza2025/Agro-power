"""طبقة قاعدة البيانات - الاتصال بـ PostgreSQL (Supabase) والاستعلامات.

كل الاتصالات تخرج من هذا الملف، ولا يوجد أي ملف محلي على الجهاز.
"""

import os
from contextlib import contextmanager

import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
import streamlit as st


class DBNotConfigured(Exception):
    """لم يتم وضع DATABASE_URL في إعدادات Streamlit (Secrets)."""


def _secret(name):
    """يقرأ الإعداد من Streamlit Secrets أو من متغيرات البيئة."""
    try:
        value = st.secrets[name]
        if value:
            return str(value)
    except Exception:
        pass
    return os.environ.get(name, "")


def get_dsn():
    dsn = _secret("DATABASE_URL")
    if not dsn or not dsn.strip():
        raise DBNotConfigured("DATABASE_URL")
    dsn = dsn.replace("\n", "").replace("\r", "").strip()
    if dsn.startswith("postgres://"):
        dsn = "postgresql://" + dsn[len("postgres://"):]
    low = dsn.lower()
    local = ("localhost" in low) or ("127.0.0.1" in low) or ("host=/" in low)
    if "sslmode=" not in low and not local:
        dsn += ("&" if "?" in dsn else "?") + "sslmode=require"
    return dsn


@st.cache_resource(show_spinner=False)
def _pool_for(dsn):
    return pool.ThreadedConnectionPool(1, 5, dsn=dsn)


def get_pool():
    return _pool_for(get_dsn())


@contextmanager
def cursor(commit=False, dict_rows=False):
    pg_pool = get_pool()
    conn = pg_pool.getconn()
    cur = None
    try:
        factory = RealDictCursor if dict_rows else None
        cur = conn.cursor(cursor_factory=factory)
        yield cur
        if commit:
            conn.commit()
        else:
            conn.rollback()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        if cur is not None:
            try:
                cur.close()
            except Exception:
                pass
        pg_pool.putconn(conn)


def _reset_pool():
    try:
        _pool_for.clear()
    except Exception:
        pass


def query(sql, params=None):
    """قراءة صفوف. يعيد محاولة واحدة لو كان الاتصال مقطوعاً."""

    def run():
        with cursor() as cur:
            cur.execute(sql) if params is None else cur.execute(sql, params)
            return cur.fetchall()

    try:
        return run()
    except (psycopg2.OperationalError, psycopg2.InterfaceError):
        _reset_pool()
        return run()


def query_dict(sql, params=None):
    """قراءة صفوف كقواميس (RealDictRow)."""

    def run():
        with cursor(dict_rows=True) as cur:
            cur.execute(sql) if params is None else cur.execute(sql, params)
            return cur.fetchall()

    try:
        return run()
    except (psycopg2.OperationalError, psycopg2.InterfaceError):
        _reset_pool()
        return run()


def scalar(sql, params=None, default=None):
    rows = query(sql, params)
    if not rows:
        return default
    value = rows[0][0]
    return default if value is None else value


def execute(sql, params=None):
    """تنفيذ أمر كتابة. يعيد عدد الصفوف المتأثرة."""
    with cursor(commit=True) as cur:
        cur.execute(sql) if params is None else cur.execute(sql, params)
        return cur.rowcount


def insert(sql, params=None):
    """تنفيذ INSERT ... RETURNING id ويعيد المعرف الجديد."""
    with cursor(commit=True) as cur:
        cur.execute(sql) if params is None else cur.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else None


def log_action(username, action, details=""):
    """تسجيل الحركات في سجل النشاط. لا يوقف العمل لو فشل."""
    try:
        execute(
            "INSERT INTO audit_log (username, action, details) VALUES (%s, %s, %s)",
            (username or "", action or "", (details or "")[:2000]),
        )
    except Exception:
        pass


def health():
    try:
        return scalar("SELECT 1") == 1
    except Exception:
        return False
