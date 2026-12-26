import random
import unicodedata
from datetime import date, timedelta
from parser import ARTICLE

GAPS = [0, 1, 3, 7, 14, 30]

def pick(rows, size=20):
    today = date.today().isoformat()
    new = [r for r in rows if not r["seen"]]
    due = [r for r in rows if r["seen"] and r["due"] <= today]
    random.shuffle(new)
    random.shuffle(due)
    due.sort(key=lambda r: (r["due"], r["box"]))
    old = due[:size - min(len(new), size // 2)]
    chosen = new[:size - len(old)] + old
    rest = [r for r in rows if r not in chosen]
    random.shuffle(rest)
    rest.sort(key=lambda r: (r["box"], r["due"]))
    chosen += rest[:size - len(chosen)]
    random.shuffle(chosen)
    return chosen

def norm(s):
    s = unicodedata.normalize("NFC", s).lower().replace("’", "'")
    return " ".join(s.split())

def bare(s):
    s = unicodedata.normalize("NFD", norm(s)).replace("œ", "oe")
    return "".join(c for c in s if not unicodedata.combining(c))

def check(answer, form, word):
    answer, form, word = norm(answer), norm(form), norm(word)
    base = ARTICLE.sub("", word)
    article = word[:len(word) - len(base)]
    accepted = [form]
    if article:
        accepted.append(article + form)
        if form != base:
            accepted.append("les " + form)
    if answer in accepted:
        return "exact"
    return "near" if bare(answer) in map(bare, accepted) else "wrong"

def schedule(box, due, result):
    today = date.today()
    # a correct answer before the due date does not promote the word
    if result == "exact" and due > today.isoformat():
        return box, due
    if result == "exact":
        box = min(box + 1, 5)
    elif result == "wrong":
        box = 0
    days = 1 if result == "near" else GAPS[box]
    return box, (today + timedelta(days=days)).isoformat()
