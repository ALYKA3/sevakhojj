def recall_at_k(ranked, relevant, k):
    return len(set(ranked[:k]) & set(relevant)) / len(relevant)


def hit_at_k(ranked, relevant, k):
    return float(bool(set(ranked[:k]) & set(relevant)))


def reciprocal_rank(ranked, relevant):
    return next((1 / i for i, x in enumerate(ranked, 1) if x in relevant), 0.0)
