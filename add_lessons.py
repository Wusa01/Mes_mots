from pathlib import Path

app = Path("app.py").read_text()
page = Path("templates/quiz.html").read_text()
if "lessons" in app:
    raise SystemExit("Already installed")

def sub(text, old, new):
    if old not in text:
        raise SystemExit("Nothing changed. Not found: " + old)
    return text.replace(old, new, 1)

app = sub(app, "stages, dictation\n", "stages, dictation, lessons\n")
app = sub(app, "stages.init()\n", "stages.init()\nlessons.init()\napp.jinja_env.globals['counts'] = lessons.counts\n")
start = '    if request.form.get("source") == "hard":'
end = 'session["staged"] = mode == "mix"\n'
if start not in app or end not in app:
    raise SystemExit("Nothing changed. Start block not found")
block = '''    source = request.form.get("source")
    session["queue"], session["lesson"] = lessons.build(source, mode, all_words(), hard_words())
    session["review"] = source == "review"
    session["staged"] = False
'''
app = app[:app.index(start)] + block + app[app.index(end) + len(end):]
app = sub(app, "    if not queue:\n", '    if not queue:\n        lessons.finish(session.pop("lesson", []))\n')
app = sub(app, '''            if result == "wrong":
                queue.append([wid, mode, True])
''', '''            if result == "wrong" and not session.get("lesson"):
                queue.append([wid, mode, True])
                lessons.forget(wid, session.get("review"))
''')
app = sub(app, '        session["queue"] = queue\n', '''        if session.get("lesson") and result != "exact":
            queue.append([wid, mode, True])
        session["queue"] = queue
''')

buttons = '''{% if count %}
  {% set c = counts() %}
  {% for source, label, n in [("review", "🔁 مراجعة", c.review), ("lesson", "📖 درس جديد", c.new)] %}
    <form method="post" action="/start">
      <input type="hidden" name="source" value="{{ source }}">
      <input type="hidden" name="mode" value="mix">
      <button class="big" {% if not n %}disabled style="opacity:.4"{% endif %}>{{ label }} ({{ n }})</button>
    </form>
  {% endfor %}
  <h3>تدريب حر</h3>
  <form method="post" action="/start">'''
page = sub(page, '{% if count %}\n  <form method="post" action="/start">', buttons)

for name, text in {"app.py": app, "templates/quiz.html": page}.items():
    Path(name + ".bak").write_text(Path(name).read_text())
    Path(name).write_text(text)
print("OK")
