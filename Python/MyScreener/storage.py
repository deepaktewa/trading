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
"""


def _create_tables(conn: sqlite3.Connection):
    conn.executescript(_CREATE_SQL)
    conn.commit()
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
