"""Independent implementation of arXiv:2511.14769v1 Algorithm 1."""
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score


def boundary_cut(distances, labels):
    d = np.asarray(distances, dtype=float)
    boundaries = np.flatnonzero(np.diff(labels) != 0) + 1
    if not len(boundaries):
        return len(d), []
    gaps = d[boundaries] - d[boundaries - 1]
    if gaps.max() <= 0:
        return len(d), []
    scores = gaps / gaps.max() + (boundaries + 1) / len(d)
    details = [dict(first_rank=int(b + 1), gap=float(g), score=float(s))
               for b, g, s in zip(boundaries, gaps, scores)]
    return int(boundaries[np.argmax(scores)]), details


def select(distances, normalize_rank=False):
    """Accept only sorted distances; never access question, answer, or gold facts.

    Rank scaling is ambiguous in the paper. Raw 1-based rank is Algorithm 1's
    literal interpretation; normalized rank is a separately reported sensitivity.
    Degenerate inputs conservatively retain all. Score ties choose first boundary.
    """
    d = np.asarray(distances, dtype=float)
    if d.ndim != 1 or not np.all(np.isfinite(d)) or np.any(np.diff(d) < 0):
        raise ValueError('Expected finite, ascending, one-dimensional distances')
    n = len(d)
    if n < 3 or np.ptp(d) <= 1e-12:
        return dict(cutoff=n, clusters=None, boundaries=[], reason='degenerate')
    d = (d - d.min()) / np.ptp(d)
    rank = np.arange(1, n + 1, dtype=float)
    if normalize_rank:
        rank = (rank - 1) / (n - 1)
    x = np.column_stack([d, rank])
    best_score, best_k = -np.inf, None
    for k in range(2, max(2, n // 2) + 1):
        labels = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(x)
        score = silhouette_score(x, labels)
        if score > best_score:
            best_score, best_k = score, k
    labels = KMeans(n_clusters=best_k, random_state=42, n_init=10).fit_predict(x)
    cutoff, boundaries = boundary_cut(d, labels)
    return dict(cutoff=cutoff, clusters=best_k, silhouette=float(best_score),
                labels=labels.tolist(), boundaries=boundaries, reason='cluster_boundary')
