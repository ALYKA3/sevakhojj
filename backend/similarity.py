import numpy as np


def cosine(a, b):
    a, b = _as_vector(a), _as_vector(b)
    if a.ndim != 1 or a.shape != b.shape:
        raise ValueError("Vector dimensions do not match")
    scale_a, scale_b = np.max(np.abs(a)), np.max(np.abs(b))
    if scale_a == 0 or scale_b == 0:
        raise ValueError("Zero or invalid vector")
    # Scale before dot products so very large finite vectors cannot overflow.
    a, b = a / scale_a, b / scale_b
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    score = float(a @ b / denominator)
    if not np.isfinite(score):
        raise ValueError("Zero or invalid vector")
    return score


def _as_vector(values):
    try:
        raw = list(values)
    except (TypeError, ValueError) as exc:
        raise ValueError("Embedding must be a one-dimensional numeric vector") from exc
    if not raw or any(
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, (int, float, np.integer, np.floating))
        for value in raw
    ):
        raise ValueError("Embedding must be a non-empty numeric vector")
    try:
        vector = np.asarray(raw, dtype=float)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Embedding must be a one-dimensional numeric vector") from exc
    if vector.ndim != 1 or not np.all(np.isfinite(vector)):
        raise ValueError("Embedding must contain only finite numbers")
    return vector
