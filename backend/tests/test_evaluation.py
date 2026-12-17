from evaluation import run_evaluation
from backend import config, search
from backend.param2 import EmbeddingError
import pytest


def _setup(monkeypatch, tmp_path, query, relevant, ranked):
    scheme_id = search.load_schemes()[0]["id"]
    monkeypatch.setattr(config, "MODE", "mock")
    monkeypatch.setattr(run_evaluation, "HERE", tmp_path)
    monkeypatch.setattr(run_evaluation.search, "scheme_vectors", lambda schemes: [])
    (tmp_path / "results").mkdir()
    monkeypatch.setattr(run_evaluation, "read", lambda name: {
        "ground_truth.json": {"q1": [scheme_id] if relevant is None else relevant},
        "test_queries.json": [query],
    }[name])
    monkeypatch.setattr(run_evaluation.search, "search", lambda *args, **kwargs: [
        {"id": result_id} for result_id in ranked
    ])
    return scheme_id


def test_unreviewed_pilot_is_not_counted_as_quality_evidence(monkeypatch, tmp_path):
    scheme_id = search.load_schemes()[0]["id"]
    _setup(
        monkeypatch, tmp_path,
        {"id": "q1", "query": "example", "language": "en", "type": "same-language",
         "label_review": "unverified", "split": "pilot"},
        [scheme_id], [],
    )

    output = run_evaluation.evaluate()

    assert output["summary"]["all"]["n"] == 0
    assert output["summary"]["all"]["metrics_available"] is False
    assert output["summary"]["unreviewed_pilot"]["n"] == 1
    assert output["summary"]["unreviewed_pilot"]["recall1"] == 0.0


def test_reviewed_queries_require_recorded_reviewer_and_split(monkeypatch, tmp_path):
    scheme_id = search.load_schemes()[0]["id"]
    query = {"id": "q1", "query": "example", "language": "en", "type": "same-language",
             "label_review": "human-reviewed", "split": "holdout", "reviewed_by": "reviewer"}
    _setup(monkeypatch, tmp_path, query, [scheme_id], [scheme_id])

    output = run_evaluation.evaluate()

    assert output["summary"]["all"]["n"] == 1
    assert output["summary"]["split:holdout"]["recall1"] == 1.0


def test_no_relevant_query_reports_false_positive_results(monkeypatch, tmp_path):
    scheme_id = search.load_schemes()[0]["id"]
    _setup(
        monkeypatch, tmp_path,
        {"id": "q1", "query": "unrelated request", "language": "en", "type": "no-match",
         "label_review": "unverified", "split": "pilot"},
        [], [scheme_id],
    )

    output = run_evaluation.evaluate()

    pilot = output["summary"]["unreviewed_pilot"]
    assert pilot["no_relevant_queries"] == 1
    assert pilot["results_for_no_relevant_queries"] == 1
    assert pilot["no_result_evaluated"] == 0
    assert "no_result_accuracy" not in pilot
    assert pilot["metrics_available"] is False


def test_failed_search_is_not_scored_as_a_retrieval_miss(monkeypatch, tmp_path):
    scheme_id = search.load_schemes()[0]["id"]
    query = {"id": "q1", "query": "example", "language": "en", "type": "same-language",
             "label_review": "human-reviewed", "split": "dev", "reviewed_by": "reviewer"}
    _setup(monkeypatch, tmp_path, query, [scheme_id], [])

    def fail(*args, **kwargs):
        raise EmbeddingError("offline")

    monkeypatch.setattr(run_evaluation.search, "search", fail)
    output = run_evaluation.evaluate()

    summary = output["summary"]["all"]
    assert summary["errors"] == 1
    assert summary["evaluated"] == 0
    assert summary["metrics_available"] is False
    assert "recall1" not in summary
    assert output["queries"][0]["recall1"] is None


def test_evaluation_reports_hit_precision_and_macro_language_metrics(monkeypatch, tmp_path):
    scheme_id = search.load_schemes()[0]["id"]
    _setup(
        monkeypatch, tmp_path,
        {"id": "q1", "query": "example", "language": "en", "type": "same-language",
         "label_review": "human-reviewed", "split": "dev", "reviewed_by": "reviewer"},
        [scheme_id], [scheme_id],
    )

    output = run_evaluation.evaluate()

    summary = output["summary"]
    assert summary["all"]["hit1"] == 1.0
    assert summary["all"]["hit3"] == 1.0
    assert summary["all"]["precision3"] == pytest.approx(1 / 3, abs=0.001)
    assert summary["all"]["no_result_accuracy"] == 1.0
    assert summary["macro_language"]["n_languages"] == 1


def test_language_review_template_has_twenty_unscored_slots_for_each_language():
    import csv
    from pathlib import Path

    template = Path(__file__).resolve().parents[2] / "evaluation" / "language_review_template.csv"
    with template.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))

    assert len(rows) == 440
    counts = {}
    for row in rows:
        counts[row["query_language_code"]] = counts.get(row["query_language_code"], 0) + 1
        assert row["query_text"] == ""
        assert row["label_review"] == "needs-human"
        assert row["split"] == "pending"
    assert len(counts) == 22
    assert set(counts.values()) == {20}


def test_evaluation_rejects_unknown_scheme_ids(monkeypatch, tmp_path):
    query = {"id": "q1", "query": "example", "language": "en", "type": "same-language",
             "label_review": "unverified", "split": "pilot"}
    _setup(monkeypatch, tmp_path, query, ["not-a-real-scheme"], [])

    with pytest.raises(ValueError, match="Unknown scheme ids"):
        run_evaluation.evaluate()
