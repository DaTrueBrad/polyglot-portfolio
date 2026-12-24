"""K-Means Clustering trained from scratch via pure NumPy (Lloyd's Algorithm).

Objective (Within-Cluster Sum of Squares / Inertia):
    J(C, mu) = sum_{i=1}^N || x_i - mu_{c_i} ||_2^2

Alternating Coordinate Descent Steps:
    1. Initialization: k-means++ (D^2 weighted seeding) or uniform random points.
    2. Assignment (Voronoi Partition): c_i = argmin_k || x_i - mu_k ||_2^2
    3. Centroid Update: mu_k = (1 / |S_k|) * sum_{i in S_k} x_i

Records every iteration so the UI can animate Voronoi cells, cluster assignments,
centroid trajectories, and the monotonically decreasing Inertia curve.
"""

from __future__ import annotations

import warnings
import numpy as np
from sklearn.cluster import KMeans


def _init_centroids(X: np.ndarray, k: int, init: str, rng: np.random.Generator) -> np.ndarray:
    n = len(X)
    if init == "random":
        chosen = rng.choice(n, size=k, replace=False)
        return X[chosen].copy()

    # Arthur & Vassilvitskii k-means++ initialization
    centroids = np.empty((k, 2), dtype=np.float64)
    first_idx = int(rng.integers(0, n))
    centroids[0] = X[first_idx]

    for m in range(1, k):
        # Squared distance from each point to its nearest existing centroid
        diffs = X[:, None, :] - centroids[None, :m, :]
        sq_dists = np.sum(diffs ** 2, axis=2)
        min_sq = np.min(sq_dists, axis=1)
        total = float(np.sum(min_sq))
        if total <= 1e-12:
            next_idx = int(rng.integers(0, n))
        else:
            probs = min_sq / total
            next_idx = int(rng.choice(n, p=probs))
        centroids[m] = X[next_idx]

    return centroids


def _assign_clusters(X: np.ndarray, centroids: np.ndarray) -> tuple[np.ndarray, float, np.ndarray]:
    diffs = X[:, None, :] - centroids[None, :, :]
    sq_dists = np.sum(diffs ** 2, axis=2)
    assignments = np.argmin(sq_dists, axis=1)
    min_sq = sq_dists[np.arange(len(X)), assignments]
    inertia = float(np.sum(min_sq))
    return assignments, inertia, min_sq


def train_kmeans_clustering(
    xs: list[float],
    ys: list[float],
    k: int = 3,
    max_iters: int = 25,
    init: str = "kmeans++",
    seed: int = 42,
) -> dict:
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("Provide at least 2 (x, y) points of equal length.")
    if k < 2 or k > 8:
        raise ValueError("k must be between 2 and 8.")
    if len(xs) < k:
        raise ValueError(f"Need at least k={k} points to form {k} clusters.")

    X = np.column_stack([np.asarray(xs, dtype=np.float64), np.asarray(ys, dtype=np.float64)])
    rng = np.random.default_rng(seed)

    centroids = _init_centroids(X, k=k, init=init, rng=rng)
    assignments, inertia, min_sq = _assign_clusters(X, centroids)

    history: list[dict] = [
        {
            "iteration": 0,
            "epoch": 0,
            "centroids": [[round(float(c[0]), 5), round(float(c[1]), 5)] for c in centroids],
            "assignments": [int(a) for a in assignments],
            "inertia": round(inertia, 6),
            "loss": round(inertia, 6),
        }
    ]

    converged = False
    for it in range(1, max_iters + 1):
        new_centroids = centroids.copy()
        for cluster_idx in range(k):
            mask = assignments == cluster_idx
            if np.any(mask):
                new_centroids[cluster_idx] = np.mean(X[mask], axis=0)
            else:
                # Re-seed empty cluster to the point currently farthest from its centroid
                farthest_idx = int(np.argmax(min_sq))
                new_centroids[cluster_idx] = X[farthest_idx]
                min_sq[farthest_idx] = 0.0

        shift = float(np.max(np.linalg.norm(new_centroids - centroids, axis=1)))
        centroids = new_centroids
        assignments, inertia, min_sq = _assign_clusters(X, centroids)

        history.append(
            {
                "iteration": it,
                "epoch": it,
                "centroids": [[round(float(c[0]), 5), round(float(c[1]), 5)] for c in centroids],
                "assignments": [int(a) for a in assignments],
                "inertia": round(inertia, 6),
                "loss": round(inertia, 6),
            }
        )

        if shift < 1e-5:
            converged = True
            break

    # Scikit-Learn KMeans multi-init benchmark
    sk_init = "k-means++" if init == "kmeans++" else "random"
    sk_model = KMeans(n_clusters=k, init=sk_init, n_init=10, max_iter=300, random_state=seed)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        sk_model.fit(X)

    sk_inertia = float(sk_model.inertia_)
    sk_centroids = [
        [round(float(c[0]), 5), round(float(c[1]), 5)] for c in sk_model.cluster_centers_
    ]

    return {
        "history": history,
        "sklearn_reference": {
            "centroids": sk_centroids,
            "inertia": round(sk_inertia, 6),
            "loss": round(sk_inertia, 6),
        },
        "diverged": False,
        "converged": converged,
        "iterations_completed": history[-1]["iteration"],
        "epochs_completed": history[-1]["iteration"],
        "k": k,
    }
