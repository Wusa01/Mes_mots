import random
from datetime import date, timedelta
import db, quiz

SIZE = 10
STEPS = ["choice", "choice", "listen", "write"]
REVIEW = ["write", "recall", "dictation"]

def init():
    with db.connect() as con:
        columns = [c["name"] for c in con.execute("PRAGMA table_info(words)")]
        if "learned" not in columns:
            con.execute("ALTER TABLE words ADD COLUMN learned INTEGER DEFAULT 0")

def due(rows):
    today = date.today().isoformat()
    return sorted((r for r in rows if r["learned"] and r["due"] <= today),
                  key=lambda r: r["due"])

def counts():
    with db.connect() as con:
        rows = con.execute("SELECT learned, due FROM words").fetchall()
    return {"new": sum(not r["learned"] for r in rows), "review": len(due(rows))}

def build(source, mode, rows, hard):
    """Return the question queue and the ids of the lesson words."""
    if source == "lesson":
        ids = [r["id"] for r in sorted(rows, key=lambda r: r["id"]) if not r["learned"]][:SIZE]
        queue = []
        for step in STEPS:
            random.shuffle(ids)
            queue += [[i, step, False] for i in ids]
        return queue, ids
    if source == "review":
        picked, modes = due(rows)[:20], REVIEW
    else:
        picked = hard[:20] if source == "hard" else quiz.pick(rows)
        modes = ["choice", "listen", "write", "recall", "dictation"]
    random.shuffle(picked)
    return [[r["id"], random.choice(modes) if source == "review" or mode == "mix" else mode, False]
            for r in picked], []

def finish(ids):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    with db.connect() as con:
        con.executemany("UPDATE words SET learned=1, box=1, due=? WHERE id=?",
                        [(tomorrow, i) for i in ids])

def forget(wid, review):
    if review:
        with db.connect() as con:
            con.execute("UPDATE words SET learned=0 WHERE id=?", (wid,))
