from evaluation import run_evaluation
from backend import config, search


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
