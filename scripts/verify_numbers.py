"""Recompute every published Stealth Bench V2 rate from the per-attempt files. No API calls."""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "stealth_bench/official_results"


def rates(path, reps):
    ok, unres = defaultdict(int), defaultdict(int)
    for line in path.read_text().splitlines():
        a = json.loads(line)
        ok[a["configuration"]] += a["score"] == 1
        unres[a["configuration"]] += a["score"] is None
    n = 100 * reps
    return {c: (100 * ok[c] / n, 100 * (ok[c] + unres[c]) / n) for c in ok}


main = rates(RES / "attempts.jsonl", 2)
conf = rates(RES / "confirmation-20260925/attempts.jsonl", 1)
summary = {c["configuration"]: c for c in json.loads((RES / "summary.json").read_text())["configurations"]}
site = json.loads((ROOT / "website/stealth-bench-v2.json").read_text())

print(f"{'configuration':24} {'access':>7} {'possible':>9} {'confirm':>8}")
for cfg in sorted(main, key=lambda c: -main[c][0]):
    acc, pos = main[cfg]
    assert abs(summary[cfg]["confirmed_access_percent"] - acc) < 1e-9, cfg
    assert abs(summary[cfg]["possible_access_percent"] - pos) < 1e-9, cfg
    c = conf.get(cfg, (None,))[0]
    print(f"{cfg:24} {acc:6.1f}% {pos:8.1f}% {'' if c is None else f'{c:6.0f}%':>8}")

for row in site["configs"]:
    acc, pos = main[row["id"]]
    assert abs(row["access"] - acc) < 1e-9 and abs(row["possible"] - pos) < 1e-9, row["id"]
    if row["rerun"] is not None:
        assert abs(row["rerun"] - conf[row["id"]][0]) < 1e-9, row["id"]
print("OK: attempts.jsonl, summary.json and the browser-use.com data file agree.")
