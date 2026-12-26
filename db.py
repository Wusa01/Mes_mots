import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

DB = Path(__file__).with_name("words.db")
DOWNLOADS = Path.home() / "storage" / "downloads"
KEEP = 14

@contextmanager
def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()

def init():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS words(
            id INTEGER PRIMARY KEY,
            word TEXT NOT NULL UNIQUE COLLATE NOCASE,
            ar TEXT, sentence TEXT NOT NULL, form TEXT NOT NULL,
            box INTEGER DEFAULT 0, due TEXT DEFAULT '',
            seen INTEGER DEFAULT 0)""")
        columns = [c["name"] for c in con.execute("PRAGMA table_info(words)")]
        if "misses" not in columns:
            con.execute("ALTER TABLE words ADD COLUMN misses INTEGER DEFAULT 0")

def backup():
    root = DOWNLOADS if DOWNLOADS.exists() else DB.parent
    folder = root / "mes-mots-backup"
    try:
        with connect() as con:
            if not con.execute("SELECT COUNT(*) FROM words").fetchone()[0]:
                return
            folder.mkdir(exist_ok=True)
            target = sqlite3.connect(folder / f"words-{date.today()}.db")
            try:
                con.backup(target)
            finally:
                target.close()
        for old in sorted(folder.glob("words-*.db"))[:-KEEP]:
            old.unlink()
        print("Backup:", folder)
    except (OSError, sqlite3.Error) as e:
        print("Backup failed:", e)
