"""
storage.py – SQLite persistence layer for MyScreener.

Schema
──────
stocks              – one row per company (symbol, name, sector, …)
ratios              – key ratios as a JSON blob, one row per company per scrape
financial_tables    – quarterly / P&L / balance-sheet / cash-flow / ratios table
                      all stored as JSON (header list + rows list) in a single
                      flexible table, keyed by (company_id, section, scraped_at)
shareholding        – quarterly + yearly shareholding as JSON, one row per scrape
scrape_log          – tracks which symbols have been scraped and their status

Using JSON columns lets us store tables with any number of columns without
schema migrations as screener adds/removes columns over time.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import config

log = logging.getLogger(__name__)

_DB: sqlite3.Connection | None = None


# ── Connection ────────────────────────────────────────────────────────────────

def get_connection(db_path: str = config.DB_PATH) -> sqlite3.Connection:
    global _DB
    if _DB is None:
        _DB = sqlite3.connect(db_path, check_same_thread=False)
        _DB.row_factory = sqlite3.Row
        _DB.execute("PRAGMA journal_mode=WAL")
        _DB.execute("PRAGMA synchronous=NORMAL")
        _create_tables(_DB)
    return _DB


def close():
    global _DB
    if _DB:
        _DB.close()
        _DB = None


# ── DDL ───────────────────────────────────────────────────────────────────────

_CREATE_SQL = """
-- Master stock list
CREATE TABLE IF NOT EXISTS stocks (
    company_id      INTEGER PRIMARY KEY,
    warehouse_id    INTEGER,
    symbol          TEXT    NOT NULL UNIQUE,
    name            TEXT,
    sector          TEXT,
    industry        TEXT,
    is_consolidated INTEGER DEFAULT 0,
    about           TEXT,
    key_points      TEXT,
    first_seen      TEXT,
    last_scraped    TEXT
);

-- Key ratios (top card + custom quick-ratios)
-- One row per company per scrape run; full dict stored as JSON for flexibility
CREATE TABLE IF NOT EXISTS ratios (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id  INTEGER NOT NULL REFERENCES stocks(company_id),
    scraped_at  TEXT    NOT NULL,
    data        TEXT    NOT NULL   -- JSON: {"Market Cap": ..., "ROE": ..., ...}
);

-- All financial tables: quarters / profit-loss / balance-sheet / cash-flow / ratios
-- data column: {"headers": [...], "rows": [{label, values, expandable, children?}, ...]}
CREATE TABLE IF NOT EXISTS financial_tables (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id  INTEGER NOT NULL REFERENCES stocks(company_id),
    section     TEXT    NOT NULL,   -- 'quarters' | 'profit-loss' | ...
    scraped_at  TEXT    NOT NULL,
    data        TEXT    NOT NULL    -- JSON
);

-- Shareholding pattern
-- data column: {"quarterly": {headers, rows}, "yearly": {headers, rows}}
CREATE TABLE IF NOT EXISTS shareholding (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id  INTEGER NOT NULL REFERENCES stocks(company_id),
    scraped_at  TEXT    NOT NULL,
    data        TEXT    NOT NULL    -- JSON
);

-- Registered documents for the "Analyse Documents" feature (annual reports,
-- concalls, credit ratings, …). One row per (company_id, doc_type) — re-registering
-- replaces the previous entry so this table always reflects the latest known link.
CREATE TABLE IF NOT EXISTS documents (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id  INTEGER NOT NULL REFERENCES stocks(company_id),
    doc_type    TEXT    NOT NULL,   -- 'annual_report' | ...
    label       TEXT,               -- e.g. 'Financial Year 2026'
    url         TEXT    NOT NULL,
    registered_at TEXT  NOT NULL,
    UNIQUE(company_id, doc_type)
);

-- AI analyser answers (Claude) — one row per (company_id, question). Re-running
-- a question replaces the cached answer so repeat visits don't re-spend tokens
-- unless the user explicitly refreshes.
CREATE TABLE IF NOT EXISTS analyser_answers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id  INTEGER NOT NULL REFERENCES stocks(company_id),
    question    TEXT    NOT NULL,
    answer      TEXT    NOT NULL,
    model       TEXT    NOT NULL,
    created_at  TEXT    NOT NULL,
    UNIQUE(company_id, question)
);

-- Scrape progress log  (lets us resume interrupted runs)
CREATE TABLE IF NOT EXISTS scrape_log (
    symbol      TEXT    PRIMARY KEY,
    status      TEXT    NOT NULL DEFAULT 'pending',  -- pending | done | error
    message     TEXT,
    started_at  TEXT,
    finished_at TEXT
);

-- Indexes for fast look-ups
CREATE INDEX IF NOT EXISTS idx_ratios_company      ON ratios(company_id);
CREATE INDEX IF NOT EXISTS idx_fin_company_section ON financial_tables(company_id, section);
CREATE INDEX IF NOT EXISTS idx_shp_company         ON shareholding(company_id);
CREATE INDEX IF NOT EXISTS idx_scrape_log_status   ON scrape_log(status);
CREATE INDEX IF NOT EXISTS idx_documents_company   ON documents(company_id);
CREATE INDEX IF NOT EXISTS idx_analyser_company     ON analyser_answers(company_id);
"""


def _migrate(conn: sqlite3.Connection):
    """Add columns to pre-existing tables that predate them (SQLite has no ADD COLUMN IF NOT EXISTS)."""
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(stocks)").fetchall()}
    if "about" not in cols:
        conn.execute("ALTER TABLE stocks ADD COLUMN about TEXT")
    if "key_points" not in cols:
        conn.execute("ALTER TABLE stocks ADD COLUMN key_points TEXT")
    conn.commit()


def _create_tables(conn: sqlite3.Connection):
    conn.executescript(_CREATE_SQL)
    conn.commit()
    _migrate(conn)
    log.debug("Database tables ensured.")


# ── Upserts ───────────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def upsert_stock(meta: dict):
    """Insert or update the stocks master row."""
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO stocks (company_id, warehouse_id, symbol, name, sector, industry,
                            is_consolidated, first_seen, last_scraped)
        VALUES (:company_id, :warehouse_id, :symbol, :name, :sector, :industry,
                :is_consolidated, :now, :now)
        ON CONFLICT(company_id) DO UPDATE SET
            warehouse_id    = excluded.warehouse_id,
            name            = excluded.name,
            sector          = excluded.sector,
            industry        = excluded.industry,
            is_consolidated = excluded.is_consolidated,
            last_scraped    = excluded.last_scraped
        """,
        {**meta, "is_consolidated": int(meta.get("is_consolidated", False)), "now": _now()},
    )
    conn.commit()


def save_ratios(company_id: int, data: dict):
    conn = get_connection()
    conn.execute(
        "INSERT INTO ratios (company_id, scraped_at, data) VALUES (?, ?, ?)",
        (company_id, _now(), json.dumps(data, ensure_ascii=False)),
    )
    conn.commit()


def save_financial_table(company_id: int, section: str, data: dict):
    conn = get_connection()
    conn.execute(
        "INSERT INTO financial_tables (company_id, section, scraped_at, data) VALUES (?, ?, ?, ?)",
        (company_id, section, _now(), json.dumps(data, ensure_ascii=False)),
    )
    conn.commit()


def save_shareholding(company_id: int, data: dict):
    conn = get_connection()
    conn.execute(
        "INSERT INTO shareholding (company_id, scraped_at, data) VALUES (?, ?, ?)",
        (company_id, _now(), json.dumps(data, ensure_ascii=False)),
    )
    conn.commit()


def save_about(company_id: int, about: str):
    conn = get_connection()
    conn.execute("UPDATE stocks SET about=? WHERE company_id=?", (about, company_id))
    conn.commit()


def get_about(company_id: int) -> str:
    conn = get_connection()
    row = conn.execute("SELECT about FROM stocks WHERE company_id=?", (company_id,)).fetchone()
    return (row["about"] or "") if row else ""


def save_key_points(company_id: int, key_points: str):
    conn = get_connection()
    conn.execute("UPDATE stocks SET key_points=? WHERE company_id=?", (key_points, company_id))
    conn.commit()


def get_key_points(company_id: int) -> str:
    conn = get_connection()
    row = conn.execute("SELECT key_points FROM stocks WHERE company_id=?", (company_id,)).fetchone()
    return (row["key_points"] or "") if row else ""


def save_analyser_answer(company_id: int, question: str, answer: str, model: str):
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO analyser_answers (company_id, question, answer, model, created_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(company_id, question) DO UPDATE SET
            answer = excluded.answer, model = excluded.model, created_at = excluded.created_at
        """,
        (company_id, question, answer, model, _now()),
    )
    conn.commit()


def get_analyser_answer(company_id: int, question: str) -> dict | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM analyser_answers WHERE company_id=? AND question=?",
        (company_id, question),
    ).fetchone()
    return dict(row) if row else None


def get_analyser_answers(company_id: int) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM analyser_answers WHERE company_id=? ORDER BY created_at", (company_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def save_document(company_id: int, doc_type: str, label: str, url: str):
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO documents (company_id, doc_type, label, url, registered_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(company_id, doc_type) DO UPDATE SET
            label = excluded.label, url = excluded.url, registered_at = excluded.registered_at
        """,
        (company_id, doc_type, label, url, _now()),
    )
    conn.commit()


def get_document(company_id: int, doc_type: str) -> dict | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM documents WHERE company_id=? AND doc_type=?",
        (company_id, doc_type),
    ).fetchone()
    return dict(row) if row else None


def get_documents(company_id: int) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM documents WHERE company_id=? ORDER BY doc_type", (company_id,)
    ).fetchall()
    return [dict(r) for r in rows]


# ── Scrape log helpers ────────────────────────────────────────────────────────

def log_start(symbol: str):
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO scrape_log (symbol, status, started_at)
        VALUES (?, 'in_progress', ?)
        ON CONFLICT(symbol) DO UPDATE SET status='in_progress', started_at=excluded.started_at
        """,
        (symbol, _now()),
    )
    conn.commit()


def log_done(symbol: str):
    conn = get_connection()
    conn.execute(
        "UPDATE scrape_log SET status='done', finished_at=? WHERE symbol=?",
        (_now(), symbol),
    )
    conn.commit()


def log_error(symbol: str, message: str):
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO scrape_log (symbol, status, message, started_at, finished_at)
        VALUES (?, 'error', ?, ?, ?)
        ON CONFLICT(symbol) DO UPDATE SET
            status=excluded.status, message=excluded.message,
            finished_at=excluded.finished_at
        """,
        (symbol, message, _now(), _now()),
    )
    conn.commit()


def get_done_symbols() -> set[str]:
    """Return symbols that were successfully scraped (to allow resume)."""
    conn = get_connection()
    rows = conn.execute("SELECT symbol FROM scrape_log WHERE status='done'").fetchall()
    return {r["symbol"] for r in rows}


def get_pending_symbols() -> list[str]:
    """Return symbols not yet successfully scraped."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT symbol FROM scrape_log WHERE status != 'done'"
    ).fetchall()
    return [r["symbol"] for r in rows]


# ── Read helpers (for analysis / export) ─────────────────────────────────────

def get_latest_ratios(company_id: int) -> dict:
    conn = get_connection()
    row = conn.execute(
        "SELECT data FROM ratios WHERE company_id=? ORDER BY scraped_at DESC LIMIT 1",
        (company_id,),
    ).fetchone()
    return json.loads(row["data"]) if row else {}


def get_latest_financial_table(company_id: int, section: str) -> dict:
    conn = get_connection()
    row = conn.execute(
        "SELECT data FROM financial_tables WHERE company_id=? AND section=? "
        "ORDER BY scraped_at DESC LIMIT 1",
        (company_id, section),
    ).fetchone()
    return json.loads(row["data"]) if row else {}


def get_all_stocks() -> list[dict]:
    conn = get_connection()
    return [dict(r) for r in conn.execute("SELECT * FROM stocks ORDER BY symbol").fetchall()]


def get_scrape_stats() -> dict:
    conn = get_connection()
    rows = conn.execute(
        "SELECT status, COUNT(*) as cnt FROM scrape_log GROUP BY status"
    ).fetchall()
    return {r["status"]: r["cnt"] for r in rows}
