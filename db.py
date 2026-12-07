"""SQLite helpers. One short-lived connection per call keeps threads safe."""
import sqlite3
from contextlib import closing

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  first_name TEXT NOT NULL,
  locality_id TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('need','offer')),
  skill_id TEXT NOT NULL,
  level TEXT NOT NULL,
  languages TEXT NOT NULL,
  slots TEXT NOT NULL,
  raw_text TEXT NOT NULL,
  parsed_by TEXT NOT NULL,
  risk TEXT NOT NULL,
  is_org INTEGER NOT NULL DEFAULT 0,
  org_type TEXT,
  handles_high_risk INTEGER NOT NULL DEFAULT 0,
  is_simulated INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS matches (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  need_id INTEGER NOT NULL REFERENCES profiles(id),
  offer_id INTEGER NOT NULL REFERENCES profiles(id),
  score REAL NOT NULL,
  breakdown_json TEXT NOT NULL,
  why_text TEXT,
  intro_text TEXT,
  status TEXT NOT NULL DEFAULT 'suggested'
    CHECK (status IN ('suggested','need_accepted','offer_accepted','confirmed','declined')),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  confirmed_at TEXT,
  UNIQUE (need_id, offer_id)
);
CREATE TABLE IF NOT EXISTS rule_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  profile_id INTEGER,
  rule_id TEXT NOT NULL,
  message TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def connect():
    con = sqlite3.connect(config.db_path())
    con.row_factory = sqlite3.Row
    return con


def init():
    with closing(connect()) as con:
        con.executescript(SCHEMA)


def query(sql, args=()):
    with closing(connect()) as con:
        return [dict(r) for r in con.execute(sql, args).fetchall()]


def one(sql, args=()):
    rows = query(sql, args)
    return rows[0] if rows else None


def execute(sql, args=()):
    """Run a write and return the new row id."""
    with closing(connect()) as con:
        cur = con.execute(sql, args)
        con.commit()
        return cur.lastrowid
