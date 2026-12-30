import random
import db

# stage: (exercise, correct answers needed to move on)
STAGES = {1: ("choice", 3), 2: ("listen", 2), 3: ("write", 2), 4: ("recall", 2), 5: ("dictation", 2)}
MODES = ["choice", "listen", "write", "recall", "dictation"]
LIMIT = 30

def init():
    with db.connect() as con:
        columns = [c["name"] for c in con.execute("PRAGMA table_info(words)")]
        if "stage" not in columns:
            con.execute("ALTER TABLE words ADD COLUMN stage INTEGER DEFAULT 1")
            con.execute("ALTER TABLE words ADD COLUMN hits INTEGER DEFAULT 0")
            con.execute("UPDATE words SET stage=3 WHERE seen > 0")

def build(rows, mode):
    if mode != "mix":
        return [[r["id"], mode, False] for r in rows]
    queue, repeats, total = [], [], 0
    for r in rows:
        stage = r["stage"]
        exercise = STAGES[stage][0] if stage in STAGES else random.choice(MODES)
        times = STAGES[1][1] - r["hits"] if stage == 1 else 1
        if total + times > LIMIT:
            continue
        total += times
        item = [r["id"], exercise, False]
        queue.append(item)
        if times > 1:
            repeats.append((item, times - 1))
    # put each repeat a few questions after the previous one
    for item, extra in repeats:
        position = queue.index(item)
        for _ in range(extra):
            position = min(position + random.randint(3, 6), len(queue))
            queue.insert(position, list(item))
    return queue

def advance(w, result):
    stage, hits = w["stage"], w["hits"]
    if result == "exact" and stage in STAGES:
        hits += 1
        if hits >= STAGES[stage][1]:
            stage, hits = stage + 1, 0
    elif result == "wrong":
        stage, hits = max(1, stage - 1), 0
    with db.connect() as con:
        con.execute("UPDATE words SET stage=?, hits=? WHERE id=?",
                    (stage, hits, w["id"]))
