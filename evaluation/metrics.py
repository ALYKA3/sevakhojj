import math


def recall_at_k(ranked, relevant, k):
    if not relevant:
        return 0.0
    return len(set(ranked[:k]) & set(relevant)) / len(relevant)


def hit_at_k(ranked, relevant, k):
    return float(bool(set(ranked[:k]) & set(relevant)))


def precision_at_k(ranked, relevant, k):
    if k <= 0:
        return 0.0
    return len(set(ranked[:k]) & set(relevant)) / k


def reciprocal_rank(ranked, relevant):
    return next((1 / i for i, x in enumerate(ranked, 1) if x in relevant), 0.0)


def ndcg_at_k(ranked, relevant, k):
    if not relevant:
        return 0.0
    relevant = set(relevant)
    dcg = sum(1 / math.log2(rank + 1)
              for rank, item in enumerate(ranked[:k], 1) if item in relevant)
    ideal_dcg = sum(1 / math.log2(rank + 1)
                    for rank in range(1, min(len(relevant), k) + 1))
    return dcg / ideal_dcg
