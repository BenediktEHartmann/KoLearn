"""SQLite database initialization."""

import os
import sqlite3

from .config import DATA_DIR, DB_PATH

def open_db():
  os.makedirs(DATA_DIR, exist_ok=True)
  conn = sqlite3.connect(DB_PATH)
  with conn:
    conn.execute(
        """CREATE TABLE IF NOT EXISTS vocabulary (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               word TEXT NOT NULL,
               translation TEXT NOT NULL,
               tag TEXT DEFAULT 'General')"""
    )
    if "tag" not in {c[1] for c in conn.execute("PRAGMA table_info(vocabulary)")}:
      conn.execute("ALTER TABLE vocabulary ADD COLUMN tag TEXT DEFAULT 'General'")
  return conn
