"""One-off: the new answers beside those of round 1."""
import json
import sys
from pathlib import Path

raw = Path(sys.argv[2])
n = same = losses = many = early = 0
for p in sorted(raw.glob("tool_*.json")):
    new, old = json.loads(p.read_text()), json.loads((raw / "round1" / p.name).read_text())
    for k, v in new.items():
        o = old[k]
        n += 1
        same += v["answer"] == o["answer"]
        if v["answer"] != o["answer"]:
            print("ANSWER", k, o["answer"], "->", v["answer"])
        if v["answer"] == "lasting loss" == o["answer"]:
            losses += 1
            many += len(v["steps"]) > 1
            big = next(s for s in v["steps"] if s["season"] == v["largest"])
            if v["largest"] != o["season"] or big["between"] != o["between"]:
                print("LARGEST", k, o["season"], o["between"], "->", v["largest"], big["between"])
            if v["steps"][0]["season"] < o["season"]:
                early += 1
                print("EARLIER", k, "was", o["season"], "now", [(s["season"], s["share_of_site"], s["between"]) for s in v["steps"]])
print(len(list(raw.glob("tool_*.json"))), "squares", n, "sites, same answer", same, "| losses", losses, "in steps", many, "first season now earlier", early)
