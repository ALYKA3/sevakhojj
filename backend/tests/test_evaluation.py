from evaluation.metrics import ndcg_at_k, recall_at_k, reciprocal_rank


def test_ranking_metrics_handle_multiple_and_empty_relevant_sets():
    ranked = ["a", "b", "c"]
    relevant = ["b", "c"]

    assert recall_at_k(ranked, relevant, 1) == 0
    assert recall_at_k(ranked, relevant, 3) == 1
    assert reciprocal_rank(ranked, relevant) == 0.5
    assert 0 < ndcg_at_k(ranked, relevant, 3) < 1
    assert recall_at_k(ranked, [], 3) == 0
    assert reciprocal_rank(ranked, []) == 0
    assert ndcg_at_k(ranked, [], 3) == 0


def test_ndcg_is_one_for_an_ideal_ranking():
    assert ndcg_at_k(["a", "b", "c"], ["a", "b"], 3) == 1
