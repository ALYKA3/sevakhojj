"""Run from the project root: python -m evaluation.run_evaluation"""
import json
import statistics
import time
from collections import defaultdict
from pathlib import Path

from backend import config, param2, search
from evaluation.metrics import hit_at_k, ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank

HERE = Path(__file__).parent
REVIEWED = "human-reviewed"


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def evaluate():
    truth = read("ground_truth.json")
    queries = read("test_queries.json")
    query_ids = [q["id"] for q in queries]
    if len(query_ids) != len(set(query_ids)):
        raise ValueError("Duplicate query ids in test_queries.json")
    if set(query_ids) != set(truth):
        raise ValueError("Query ids and ground-truth ids do not match")
    for query in queries:
        status = query.get("label_review", "unverified")
        split = query.get("split")
        if status not in ("unverified", REVIEWED):
            raise ValueError(f"Invalid label_review for {query['id']}: {status}")
        if status == REVIEWED:
            if split not in ("dev", "validation", "holdout"):
                raise ValueError(f"Human-reviewed query {query['id']} must have split dev, validation, or holdout")
            if not query.get("reviewed_by"):
                raise ValueError(f"Human-reviewed query {query['id']} must record reviewed_by")
        elif split != "pilot":
            raise ValueError(f"Unverified query {query['id']} must use split pilot")

    scheme_ids = {s["id"] for s in search.load_schemes()}
    for query_id, relevant in truth.items():
        if (not isinstance(relevant, list)
                or any(not isinstance(scheme_id, str) for scheme_id in relevant)
                or len(relevant) != len(set(relevant))):
            raise ValueError(f"Invalid relevant scheme ids for {query_id}")
        unknown = set(relevant) - scheme_ids
        if unknown:
            raise ValueError(f"Unknown scheme ids for {query_id}: {sorted(unknown)}")

    indexing_started = time.perf_counter()
    indexing_error = None
    try:
        search.scheme_vectors(search.load_schemes())
    except param2.EmbeddingError as exc:
        indexing_error = type(exc).__name__
    indexing_latency_ms = round((time.perf_counter() - indexing_started) * 1000, 2)

    groups, rows = defaultdict(list), []
    reviewed_rows, pilot_rows = [], []
    for query in queries:
        query_id = query["id"]
        relevant = truth[query_id]
        started = time.perf_counter()
        error = None
        try:
            ranked = [result["id"] for result in search.search(query["query"], top_k=10)]
        except param2.EmbeddingError as exc:
            ranked = []
            error = type(exc).__name__
        latency_ms = (time.perf_counter() - started) * 1000
        metrics = ({
            "recall1": recall_at_k(ranked, relevant, 1),
            "recall3": recall_at_k(ranked, relevant, 3),
            "hit1": hit_at_k(ranked, relevant, 1),
            "hit3": hit_at_k(ranked, relevant, 3),
            "precision3": precision_at_k(ranked, relevant, 3),
            "mrr": reciprocal_rank(ranked, relevant),
            "ndcg3": ndcg_at_k(ranked, relevant, 3),
        } if error is None and relevant else {
            "recall1": None, "recall3": None, "hit1": None, "hit3": None,
            "precision3": None, "mrr": None, "ndcg3": None,
        })
        row = {
            **query,
            "ranked": ranked,
            **metrics,
            "latency_ms": round(latency_ms, 2),
            "error": error,
            "no_relevant_schemes": not relevant,
            "no_result_correct": (
                (not ranked) == (not relevant)
                if error is None and query.get("label_review") == REVIEWED else None
            ),
        }
        rows.append(row)

        is_reviewed = query.get("label_review") == REVIEWED
        target_rows = reviewed_rows if is_reviewed else pilot_rows
        target_rows.append(row)
        group_names = (["all", f"language:{query['language']}", f"type:{query['type']}"]
                       if is_reviewed else ["unreviewed_pilot"])
        if "language_pair" in query:
            if is_reviewed:
                group_names.append(f"language_pair:{query['language_pair']}")
        if is_reviewed:
            split = query.get("split")
            group_names.append(f"split:{split}")
            group_names.append(f"label_review:{REVIEWED}")
        for group_name in group_names:
            groups[group_name].append(row)

    def summarize(group_rows):
        if not group_rows:
            return {"n": 0, "evaluated": 0, "metrics_available": False}
        metric_rows = [
            row for row in group_rows
            if row["error"] is None and not row["no_relevant_schemes"]
        ]
        summary = {
            "n": len(group_rows),
            "evaluated": len(metric_rows),
            "metrics_available": bool(metric_rows),
            "errors": sum(row["error"] is not None for row in group_rows),
            "mean_latency_ms": round(statistics.mean(row["latency_ms"] for row in group_rows), 2),
            "no_relevant_queries": sum(row["no_relevant_schemes"] for row in group_rows),
            "results_for_no_relevant_queries": sum(
                row["no_relevant_schemes"] and row["error"] is None and bool(row["ranked"])
                for row in group_rows
            ),
            "no_result_evaluated": sum(row["no_result_correct"] is not None for row in group_rows),
        }
        no_result_rows = [row for row in group_rows if row["no_result_correct"] is not None]
        if no_result_rows:
            summary["no_result_accuracy"] = round(
                statistics.mean(row["no_result_correct"] for row in no_result_rows), 3
            )
        if metric_rows:
            summary.update({
                metric: round(statistics.mean(row[metric] for row in metric_rows), 3)
                for metric in ("recall1", "recall3", "hit1", "hit3", "precision3", "mrr", "ndcg3")
            })
        return summary

    summary = {}
    for group_name, group_rows in groups.items():
        summary[group_name] = summarize(group_rows)

    summary.setdefault("all", summarize(reviewed_rows))
    summary.setdefault("unreviewed_pilot", summarize(pilot_rows))
    language_groups = [value for key, value in summary.items()
                       if key.startswith("language:") and value.get("metrics_available")]
    summary["macro_language"] = ({
        "n_languages": len(language_groups),
        **{
            metric: round(statistics.mean(group[metric] for group in language_groups), 3)
            for metric in ("recall1", "recall3", "hit1", "hit3", "precision3", "mrr", "ndcg3")
        },
    } if language_groups else {"n_languages": 0, "metrics_available": False})

    output = {
        "mode": config.MODE,
        "indexing_latency_ms": indexing_latency_ms,
        "indexing_error": indexing_error,
        "quality_evidence": "human-reviewed labels only; unreviewed metrics are pilot checks",
        "summary": summary,
        "queries": rows,
    }
    output_path = HERE / "results" / f"{config.MODE}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("MODE:", config.MODE, "(mock numbers are plumbing checks, not semantic results)"
          if config.MODE == "mock" else "")
    print(json.dumps(summary, indent=2))
    return output


if __name__ == "__main__":
    evaluate()
