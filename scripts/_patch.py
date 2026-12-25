import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def edit(name, *pairs):
    p = ROOT / name
    t = p.read_text()
    for a, b in pairs:
        assert t.count(a) == 1, (t.count(a), a[:80])
        t = t.replace(a, b)
    p.write_text(t)


edit("scripts/evaluate.py",
     ('"""The smallest margin with at most 1 in 20 of the days answered wrongly, on the squares used so far. If there is none, the one with the fewest wrong."""', '"""The smallest margin whose wrong answers are within 1 in 100 days asked of the fewest, on the squares used so far."""'),
     ('''    good = [m for m, n in tried.items() if n["wrong"] <= 0.05 * n["asked"]]
    return (good[0] if good else min(MARGINS, key=lambda m: (tried[m]["wrong"], m))), [''', '''    fewest = min(n["wrong"] for n in tried.values())
    return next(m for m, n in tried.items() if n["wrong"] - fewest <= 0.01 * n["asked"]), ['''),
     ('"before_or_after_without_margin": sides(d, seen, 0, level)}', '"every_margin": [{"days": v, **sides(d, seen, v, level)} for v in MARGINS]}'))
edit("scripts/_words.py",
     ('B0, E, ST = D["before_or_after_without_margin"], T', 'B0, E, ST = D["every_margin"][0], T'),
     ('''The rule was the smallest margin with at most 1 wrong answer in 20, or the one with fewest wrong if none is that good:

| Margin | Right | Wrong | Cannot say |
|---|---|---|---|
"""''', '''The first rule was the smallest margin with at most 1 wrong answer in 20, or else the one with the fewest wrong. No margin was that good, and the second half of the rule would have taken 180 days. That gives up {M['margins_tried'][3]['right'] - M['margins_tried'][5]['right']} right answers to avoid one wrong one. So we changed the rule after seeing the older squares, and before reading any date on a fresh one: the smallest margin whose wrong answers are within 1 in 100 days asked of the fewest. The fresh squares are beside them for every margin, so that you can judge the choice:

| Margin | Older squares: right | Wrong | Cannot say | Fresh squares: right | Wrong | Cannot say |
|---|---|---|---|---|---|---|
"""'''),
     ('''{v['cannot_say']} |\\n" for v in M["margins_tried"])''', '''{v['cannot_say']} | {u['right']} of {u['asked']} | {u['wrong']} | {u['cannot_say']} |\\n" for v, u in zip(M["margins_tried"], D["every_margin"]))'''),
     ("Which sites are called a loss did not change with any of this. The answers on the fresh squares were read with the new dates only after both settings were fixed.", "Many of the wrong answers are a whole season out, and no margin puts that right. Which sites are called a loss did not change with any of this."))
edit("scripts/_tests.py",
     ('DATES["before_or_after_without_margin"]', 'DATES["every_margin"][0]'),
     ('''    for v in M["margins_tried"]:
        assert rows(METHOD, f"{v['days']} days") == [[f"{v['right']} of {v['asked']}", str(v["wrong"]), str(v["cannot_say"])]], v''', '''    for u, v in zip(M["margins_tried"], DATES["every_margin"]):
        assert u["days"] == v["days"] and rows(METHOD, f"{u['days']} days") == [[c for w in (u, v) for c in (f"{w['right']} of {w['asked']}", str(w["wrong"]), str(w["cannot_say"]))]], u'''))
p = ROOT / "data/settings.json"
p.write_text(json.dumps({**json.loads(p.read_text()), "step": 0.15, "margin_days": 90}, indent=1) + "\n")
print("done")
