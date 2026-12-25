"""One-off: choose the step and the margin on the used squares alone, before any fresh square is read."""
import json
import sys
from pathlib import Path

from evaluate import LEVELS, MARGINS, cleared, level, margin, sides, yearly
from try_settings import spent

raw = Path(sys.argv[2])
used = spent(raw)
step, levels = level(used)
print("sites", len(cleared(used)), "step", step, levels)
d = cleared(used)
seen = yearly(raw, d)
print("chosen", margin(raw, used, step)[0])
for v in LEVELS:
    print(v, {m: sides(d, seen, m, v) for m in MARGINS})
p = Path(__file__).resolve().parents[1] / "data/settings.json"
if "--write" in sys.argv:
    p.write_text(json.dumps({**json.loads(p.read_text()), "step": step, "margin_days": margin(raw, used, step)[0]}, indent=1) + "\n")
    print(p.read_text())
