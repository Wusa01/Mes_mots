from pathlib import Path

function = '''
def letters(answer, target):
    plain = lambda s: [quiz.bare(c) or c for c in s]
    typed = quiz.norm(answer)
    matcher = SequenceMatcher(None, plain(target), plain(typed), autojunk=False)
    marks = [[c, "no"] for c in target]
    if matcher.ratio() < 0.4:
        return marks
    for i, j, size in matcher.get_matching_blocks():
        for k in range(size):
            same = quiz.norm(target[i + k]) == quiz.norm(typed[j + k])
            marks[i + k][1] = "ok" if same else "near"
    return marks
'''
compare = '            result, marks = dictation.compare(answer, data["clean"], w["form"])\n'
changes = {
    "app.py": [
        (compare, compare + '''        elif mode != "choice" and result != "exact":
            marks = dictation.letters(answer, target)
'''),
        ("marks=marks,", "marks=marks, answer=answer,"),
    ],
    "templates/quiz.html": [
        ("{{ t }}</span> {% endfor %}</p>{% endif %}",
         '{{ t }}</span>{% if mode == "dictation" %} {% endif %}{% endfor %}</p>'
         '<p>كتبت: <bdi dir="ltr">{{ answer }}</bdi></p>{% endif %}'),
    ],
}

if "def letters" in Path("dictation.py").read_text():
    raise SystemExit("Already installed")
result = {"dictation.py": Path("dictation.py").read_text() + function}
for name, pairs in changes.items():
    text = Path(name).read_text()
    for old, new in pairs:
        if old not in text:
            raise SystemExit(f"Nothing changed. Not found in {name}: {old}")
        text = text.replace(old, new, 1)
    result[name] = text
for name, text in result.items():
    Path(name + ".bak").write_text(Path(name).read_text())
    Path(name).write_text(text)
print("OK")
