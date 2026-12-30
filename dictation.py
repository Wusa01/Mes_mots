import re
from difflib import SequenceMatcher
import quiz

def tokens(text):
    return re.findall(r"\w+(?:-\w+)*'?", text.replace("’", "'"))

def compare(answer, sentence, form):
    target, typed = tokens(sentence), tokens(answer)
    plain = lambda words: [quiz.bare(t) for t in words]
    marks = [[t, "no"] for t in target]
    extra = False
    matcher = SequenceMatcher(None, plain(target), plain(typed), autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for i, j in zip(range(i1, i2), range(j1, j2)):
                same = quiz.norm(target[i]) == quiz.norm(typed[j])
                marks[i][1] = "ok" if same else "near"
        elif j2 - j1 > i2 - i1:
            extra = True
    studied = plain(tokens(form))
    if any(s == "no" and quiz.bare(t) in studied for t, s in marks):
        return "wrong", marks
    if extra or any(s != "ok" for _, s in marks):
        return "near", marks
    return "exact", marks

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
