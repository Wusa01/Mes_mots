from datetime import date, timedelta
import db

def init():
    with db.connect() as con:
        con.execute("CREATE TABLE IF NOT EXISTS days(day TEXT PRIMARY KEY)")

def mark_today():
    with db.connect() as con:
        con.execute("INSERT OR IGNORE INTO days VALUES(?)",
                    (date.today().isoformat(),))

def streak():
    with db.connect() as con:
        days = {r["day"] for r in con.execute("SELECT day FROM days")}
    day = date.today()
    if day.isoformat() not in days:
        day -= timedelta(days=1)
    count = 0
    while day.isoformat() in days:
        count += 1
        day -= timedelta(days=1)
    return count
