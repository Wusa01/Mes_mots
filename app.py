import os, random, re
from datetime import date
from pathlib import Path
from flask import Flask, render_template, request, redirect, session, Response
import db, quiz, progress, stages, dictation, lessons
from parser import parse
from tts import tts

app = Flask(__name__)
app.register_blueprint(tts)
KEY = Path(__file__).with_name("secret.key")
if not KEY.exists():
    KEY.write_bytes(os.urandom(24))
app.secret_key = KEY.read_bytes()

db.init()
progress.init()
db.backup()
stages.init()
lessons.init()
app.jinja_env.globals['counts'] = lessons.counts

def all_words():
    with db.connect() as con:
        return con.execute("SELECT * FROM words ORDER BY id DESC").fetchall()

def hard_words():
    with db.connect() as con:
        return con.execute("""SELECT * FROM words WHERE misses > 0 AND box < 3
            ORDER BY misses DESC, box""").fetchall()

@app.route("/hard")
def hard():
    return render_template("hard.html", words=hard_words())

@app.route("/stats")
def stats():
    words = all_words()
    today = date.today().isoformat()
    levels = [sum(w["box"] == i for w in words) for i in range(6)]
    return render_template("stats.html",
        total=len(words),
        new=sum(not w["seen"] for w in words),
        due=sum(bool(w["seen"]) and w["due"] <= today for w in words),
        mastered=sum(levels[3:]),
        hard=len(hard_words()),
        levels=levels)

@app.route("/")
def home():
    return render_template("quiz.html", state="home",
                           count=len(all_words()), streak=progress.streak())

@app.route("/add", methods=["GET", "POST"])
def add():
    text, good, bad, saved = "", [], [], 0
    if request.method == "POST":
        text = request.form["text"]
        good, bad = parse(text)
        if "save" in request.form:
            with db.connect() as con:
                con.executemany("""INSERT INTO words(word,ar,sentence,form)
                    VALUES(?,?,?,?) ON CONFLICT(word) DO UPDATE SET
                    ar=excluded.ar, sentence=excluded.sentence, form=excluded.form""", good)
            db.backup()
            saved, text, good = len(good), "", []
    return render_template("add.html", text=text, good=good, bad=bad, saved=saved)

@app.post("/start")
def start():
    mode = request.form["mode"]
    source = request.form.get("source")
    session["queue"], session["lesson"] = lessons.build(source, mode, all_words(), hard_words())
    session["review"] = source == "review"
    session["staged"] = False
    session["total"] = len(session["queue"])
    session["score"] = 0
    session["missed"] = []
    return redirect("/quiz")

@app.route("/quiz", methods=["GET", "POST"])
def play():
    queue = session.get("queue")
    if queue is None:
        return redirect("/")
    words = {r["id"]: r for r in all_words()}
    queue = [q for q in queue if q[0] in words]
    if not queue:
        lessons.finish(session.pop("lesson", []))
        ids = dict.fromkeys(session.get("missed", []))
        return render_template("quiz.html", state="end",
                               missed=[words[i] for i in ids if i in words],
                               streak=progress.streak(),
                               score=session["score"], total=session["total"])
    wid, mode, retry = queue[0]
    w = words[wid]
    if mode == "recall" and not w["ar"]:
        mode = "write"
    data = dict(w=w, mode=mode, retry=retry, left=len(queue),
                clean=w["sentence"].replace("*", ""),
                gap=re.sub(r"\*[^*]+\*", "_____", w["sentence"], count=1).replace("*", ""))

    if request.method == "POST" and request.form["key"] == f"{wid}-{retry}":
        answer = request.form.get("answer", "")
        target = w["word"] if mode == "recall" else w["form"]
        result = quiz.check(answer, target, w["word"])
        no_article, marks = False, []
        if mode == "dictation":
            result, marks = dictation.compare(answer, data["clean"], w["form"])
        elif mode != "choice" and result != "exact":
            marks = dictation.letters(answer, target)
        if mode == "recall" and result == "wrong":
            base = quiz.ARTICLE.sub("", quiz.norm(w["word"]))
            if quiz.bare(answer) == quiz.bare(base):
                result, no_article = "near", True
        queue.pop(0)
        if not retry:
            progress.mark_today()
            box, due = quiz.schedule(w["box"], w["due"], result)
            with db.connect() as con:
                con.execute("""UPDATE words SET box=?, due=?, seen=seen+1,
                            misses=misses+? WHERE id=?""",
                            (box, due, result == "wrong", wid))
            if result == "exact":
                session["score"] += 1
            else:
                session["missed"] = session.get("missed", []) + [wid]
            if session.get("staged"):
                stages.advance(w, result)
            if result == "wrong" and not session.get("lesson"):
                queue.append([wid, mode, True])
                lessons.forget(wid, session.get("review"))
        if session.get("lesson") and result != "exact":
            queue.append([wid, mode, True])
        session["queue"] = queue
        return render_template("quiz.html", state="result", result=result, marks=marks, answer=answer,
                               no_article=no_article, **data)

    options = []
    if mode == "choice":
        others = list({r["form"] for r in words.values()
                       if r["form"].lower() != w["form"].lower()})
        options = random.sample(others, min(3, len(others))) + [w["form"]]
        random.shuffle(options)
    return render_template("quiz.html", state="ask", options=options, **data)

@app.route("/words")
def word_list():
    return render_template("words.html", words=all_words())

@app.post("/delete/<int:wid>")
def delete(wid):
    with db.connect() as con:
        con.execute("DELETE FROM words WHERE id=?", (wid,))
    return redirect("/words")

@app.route("/export")
def export():
    lines = [f"- **{w['word']}**" + (f" ({w['ar']})" if w["ar"] else "")
             + f" : {w['sentence']}" for w in all_words()]
    return Response("\n".join(lines), mimetype="text/plain; charset=utf-8")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
