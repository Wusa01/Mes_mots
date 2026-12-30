from pathlib import Path

option = '<option value="recall">من العربية إلى الفرنسية</option>'
new_option = option + '\n      <option value="dictation">إملاء الجملة</option>'
ask = '''{% if mode == "dictation" %}
    <p class="q">اسمع الجملة واكتبها كاملة</p>
    <button type="button" data-say="{{ clean }}" data-auto>🔊 الجملة</button>
  {% elif mode == "recall" %}
'''
listen = '<button type="button" data-say="{{ clean }}">🔊 استمع</button>'
marks = '''{% if marks %}<p class="q" dir="ltr">{% for t, s in marks %}<span class="{{ 'ok' if s == 'ok' else 'no' }}" {% if s == 'near' %}style="color:#c77700"{% endif %}>{{ t }}</span> {% endfor %}</p>{% endif %}
  '''
changes = {
    "app.py": [
        ("quiz, progress, stages\n", "quiz, progress, stages, dictation\n"),
        ("        no_article = False\n", '''        no_article, marks = False, []
        if mode == "dictation":
            result, marks = dictation.compare(answer, data["clean"], w["form"])
'''),
        ('state="result", result=result,', 'state="result", result=result, marks=marks,'),
    ],
    "stages.py": [
        ('4: ("recall", 2)}', '4: ("recall", 2), 5: ("dictation", 2)}'),
        ('"write", "recall"]', '"write", "recall", "dictation"]'),
    ],
    "templates/quiz.html": [
        (option, new_option),
        ('{% if mode == "recall" %}\n', ask),
        (listen, marks + listen),
    ],
    "templates/hard.html": [(option, new_option)],
}

if "dictation" in Path("app.py").read_text():
    raise SystemExit("Already installed")
result = {}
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
