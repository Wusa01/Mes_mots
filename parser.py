import re

LINE = re.compile(r"^[-*•]\s*\*\*(.+?)\*\*\s*(?:[(（]([^)）]*)[)）])?\s*[:：]\s*(.+)$")
ARTICLE = re.compile(r"^(le |la |les |un |une |l['’])", re.I)

def parse(text):
    good, bad = [], []
    for line in map(str.strip, text.splitlines()):
        if not line or line.startswith("```"):
            continue
        m = LINE.match(line)
        if not m:
            bad.append(line)
            continue
        word, ar, sentence = m[1].strip(), (m[2] or "").strip(), m[3].strip()
        star = re.search(r"\*([^*]+)\*", sentence)
        if star:
            form = star[1]
        else:
            base = ARTICLE.sub("", word)
            found = re.search(re.escape(base), sentence, re.I)
            if not found:
                bad.append(line)
                continue
            form = found[0]
            sentence = sentence[:found.start()] + f"*{form}*" + sentence[found.end():]
        good.append((word, ar, sentence, form))
    return good, bad
