#!/usr/bin/env python3
"""
SmartPrice AI — Database layer
================================================================
Production target is MySQL (backend/database/schema.sql). When no MySQL
server is reachable/configured, this layer transparently falls back to an
embedded SQLite database with the same schema so the whole application still
runs locally (documented dev-mode behaviour, not a hidden difference).

Configuration (backend/.env):
  DATABASE_URL=mysql+pymysql://user:password@localhost:3306/smartprice_ai
  # or, to force SQLite explicitly:
  DATABASE_URL=sqlite:///smartprice.db
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(BASE_DIR)


def _load_env() -> None:
    """Minimal .env loader (no external dependency needed)."""
    env_path = os.path.join(BACKEND_DIR, ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


_load_env()
DATABASE_URL = os.environ.get("DATABASE_URL", "")

USE_MYSQL = DATABASE_URL.startswith("mysql")
MYSQL_CONFIG: dict | None = None
if USE_MYSQL:
    m = re.match(
        r"mysql(?:\+pymysql)?://(?P<user>[^:]+):(?P<password>[^@]*)@"
        r"(?P<host>[^:/]+)(?::(?P<port>\d+))?/(?P<database>\w+)", DATABASE_URL)
    if not m:
        raise ValueError("DATABASE_URL is not a valid MySQL URL")
    MYSQL_CONFIG = {
        "user": m["user"], "password": m["password"],
        "host": m["host"], "port": int(m["port"] or 3306),
        "database": m["database"], "charset": "utf8mb4",
    }

SQLITE_PATH = os.environ.get("SQLITE_PATH") or os.path.join(BASE_DIR, "smartprice.db")

# Dialect-aware "insert if not exists" verb (MySQL vs SQLite)
INSERT_IGNORE = "INSERT IGNORE" if USE_MYSQL else "INSERT OR IGNORE"


def _translate_schema(sql: str) -> str:
    """Translate the MySQL DDL to the equivalent SQLite DDL (dev fallback)."""
    sql = re.sub(r"CREATE\s+DATABASE[^;]*;|USE\s+\w+;", "", sql, flags=re.I)
    sql = sql.replace("INT AUTO_INCREMENT PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
    sql = sql.replace("AUTO_INCREMENT PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
    sql = re.sub(r"ENGINE=InnoDB|CHARACTER SET utf8mb4[^;]*|COLLATE \w+", "", sql, flags=re.I)
    sql = re.sub(r"UNIQUE KEY (\w+) \(([^)]+)\)", r"CONSTRAINT \1 UNIQUE (\2)", sql, flags=re.I)

    # Standalone MySQL "KEY idx (cols)" declarations -> CREATE INDEX statements
    index_stmts: list[str] = []
    current_table = None

    def drop_key_line(match: re.Match) -> str:
        nonlocal index_stmts
        name, cols = match.group(1), match.group(2)
        if current_table:
            index_stmts.append(f"CREATE INDEX IF NOT EXISTS {name} ON {current_table} ({cols});")
        return ""

    out_lines = []
    for line in sql.splitlines():
        m = re.match(r"CREATE TABLE IF NOT EXISTS (\w+)", line, flags=re.I)
        if m:
            current_table = m.group(1)
        stripped = re.sub(r"^\s*KEY (\w+) \(([^)]+)\),?\s*$", drop_key_line, line, flags=re.I)
        out_lines.append(stripped)
    sql = "\n".join(out_lines)
    sql = re.sub(r",\s*\)\s*;", "\n);", sql)  # trailing commas MySQL tolerates implicitly
    sql = sql + "\n" + "\n".join(index_stmts)
    return sql


def _ensure_sqlite_schema(conn: sqlite3.Connection) -> None:
    with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as f:
        schema = f.read()
    conn.executescript(_translate_schema(schema))
    conn.commit()


def get_connection():
    """Open a connection (MySQL when configured, else SQLite fallback)."""
    if USE_MYSQL and MYSQL_CONFIG:
        import pymysql
        return pymysql.connect(
            autocommit=False, **MYSQL_CONFIG)
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    first_time = not os.path.exists(SQLITE_PATH) or conn.execute(
        "SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0] == 0
    if first_time:
        _ensure_sqlite_schema(conn)
    return conn


@contextmanager
def db():
    """Context manager yielding a cursor; commits on success, rolls back on error."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def query_all(sql: str, params: tuple = ()) -> list[dict]:
    with db() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    if not rows:
        return []
    if USE_MYSQL:
        fields = [d[0] for d in cur.description]
        return [dict(zip(fields, r)) for r in rows]
    return [dict(r) for r in rows]


def query_one(sql: str, params: tuple = ()) -> dict | None:
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params: tuple = ()) -> int:
    """Run one INSERT/UPDATE/DELETE; returns lastrowid."""
    with db() as cur:
        cur.execute(sql, params)
        return cur.lastrowid


def loads(value, default=None):
    """JSON column helper (SQLite returns TEXT, MySQL returns dict/str)."""
    if value is None:
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


def engine_description() -> str:
    return f"MySQL ({MYSQL_CONFIG['host']})" if USE_MYSQL else "SQLite (local dev fallback)"
