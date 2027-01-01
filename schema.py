"""جداول قاعدة البيانات - تُنشأ تلقائياً أول مرة يعمل فيها البرنامج."""

import streamlit as st

import db

DDL = """
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    full_name TEXT,
    role TEXT NOT NULL DEFAULT 'viewer',
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_login_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS parties (
    id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    party_type TEXT NOT NULL DEFAULT 'عميل',
    phone TEXT,
    address TEXT,
    notes TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_parties_name ON parties (name);

CREATE TABLE IF NOT EXISTS products (
    id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    unit TEXT NOT NULL DEFAULT 'كجم',
    opening_qty NUMERIC(16,3) NOT NULL DEFAULT 0,
    notes TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_products_name ON products (name);

CREATE TABLE IF NOT EXISTS transactions (
    id BIGSERIAL PRIMARY KEY,
    transaction_date DATE NOT NULL,
    permission_number TEXT NOT NULL,
    transaction_type TEXT NOT NULL,
    party_id BIGINT NOT NULL REFERENCES parties (id),
    driver_name TEXT,
    car_number TEXT,
    responsible_person TEXT,
    notes TEXT,
    created_by TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_tx_type_date ON transactions (transaction_type, transaction_date);
CREATE INDEX IF NOT EXISTS idx_tx_party ON transactions (party_id);

CREATE TABLE IF NOT EXISTS transaction_items (
    id BIGSERIAL PRIMARY KEY,
    transaction_id BIGINT NOT NULL REFERENCES transactions (id) ON DELETE CASCADE,
    product_id BIGINT NOT NULL REFERENCES products (id),
    quantity NUMERIC(16,3) NOT NULL,
    price NUMERIC(16,2) NOT NULL DEFAULT 0,
    value NUMERIC(16,2) NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_items_tx ON transaction_items (transaction_id);
CREATE INDEX IF NOT EXISTS idx_items_product ON transaction_items (product_id);

CREATE TABLE IF NOT EXISTS payments (
    id BIGSERIAL PRIMARY KEY,
    payment_date DATE NOT NULL,
    party_id BIGINT NOT NULL REFERENCES parties (id),
    payment_type TEXT NOT NULL,
    amount NUMERIC(16,2) NOT NULL,
    transaction_id BIGINT REFERENCES transactions (id) ON DELETE SET NULL,
    notes TEXT,
    created_by TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_pay_party ON payments (party_id);
CREATE INDEX IF NOT EXISTS idx_pay_tx ON payments (transaction_id);

CREATE TABLE IF NOT EXISTS audit_log (
    id BIGSERIAL PRIMARY KEY,
    ts TIMESTAMPTZ NOT NULL DEFAULT now(),
    username TEXT,
    action TEXT,
    details TEXT
);
"""


@st.cache_resource(show_spinner=False)
def ensure_schema():
    """إنشاء الجداول لو غير موجودة. تُنفذ مرة واحدة في كل تشغيل."""
    db.execute(DDL)
    return True
