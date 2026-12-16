"""Run from the project root: python -m evaluation.run_evaluation"""
import json
from collections import defaultdict
from pathlib import Path

from backend import config, search
from evaluation.metrics import hit_at_k, recall_at_k, reciprocal_rank

HERE = Path(__file__).parent


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


truth, groups, rows = read("ground_truth.json"), defaultdict(list), []
for q in read("test_queries.json"):
    ranked = [r["id"] for r in search.search(q["query"], top_k=10)]
    rel = truth[q["id"]]
    m = {"top1": hit_at_k(ranked, rel, 1), "hit3": hit_at_k(ranked, rel, 3),
         "recall3": recall_at_k(ranked, rel, 3), "mrr": reciprocal_rank(ranked, rel)}
    rows.append({**q, "ranked": ranked, **m})
    for g in ("all", q["language"], q["type"]):
        groups[g].append(m)

summary = {g: {"n": len(ms), **{k: round(sum(m[k] for m in ms) / len(ms), 3) for k in ms[0]}}
           for g, ms in groups.items()}
(HERE / "results" / f"{config.MODE}.json").write_text(
    json.dumps({"summary": summary, "queries": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
print("MODE:", config.MODE, "(mock numbers are meaningless)" if config.MODE == "mock" else "")
print(json.dumps(summary, indent=2))
