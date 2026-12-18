-- Dữ liệu mẫu cho API lab (mật khẩu giả, chỉ dùng trong lab 127.0.0.1)
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY, name TEXT NOT NULL, price NUMERIC(10,2) NOT NULL);
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY, username TEXT NOT NULL, password TEXT NOT NULL);
INSERT INTO products (name, price) VALUES
  ('Laptop', 900), ('Phone', 500), ('Mouse', 20), ('Keyboard', 45), ('Monitor', 220);
INSERT INTO users (username, password) VALUES
  ('admin', 'fake_admin_pw_lab'), ('alice', 'fake_alice_pw_lab'), ('bob', 'fake_bob_pw_lab');

-- Sự kiện của lớp bảo vệ
CREATE TABLE IF NOT EXISTS guard_events (
    id BIGSERIAL PRIMARY KEY,
    event_code TEXT UNIQUE,                 -- mã hiển thị cho người dùng, ví dụ EV-000123
    ts TIMESTAMPTZ NOT NULL DEFAULT now(),
    ip TEXT, path TEXT, method TEXT,
    location TEXT,                          -- query | json
    field TEXT,
    input TEXT,                             -- cắt tối đa 500 ký tự
    normalized TEXT,
    score REAL, attack_type TEXT, stage INT,
    action TEXT,                            -- pass | log | block
    reasons JSONB,                          -- các đoạn đáng ngờ
    latency_ms REAL,
    model_version TEXT,
    label TEXT CHECK (label IN ('attack','benign') OR label IS NULL),  -- do admin gán
    labeled_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_events_ts ON guard_events (ts DESC);
CREATE INDEX IF NOT EXISTS ix_events_action ON guard_events (action);

CREATE TABLE IF NOT EXISTS guard_config (
    id INT PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    mode TEXT NOT NULL DEFAULT 'monitor',
    th_monitor REAL NOT NULL DEFAULT 0.30,
    th_block REAL NOT NULL DEFAULT 0.50,
    updated_at TIMESTAMPTZ DEFAULT now());
INSERT INTO guard_config DEFAULT VALUES ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS guard_whitelist (
    id SERIAL PRIMARY KEY, path TEXT, field TEXT, reason TEXT NOT NULL,
    created_by TEXT, created_at TIMESTAMPTZ DEFAULT now());

CREATE TABLE IF NOT EXISTS model_versions (
    name TEXT PRIMARY KEY, trained_at TIMESTAMPTZ DEFAULT now(),
    notes TEXT, metrics JSONB);
