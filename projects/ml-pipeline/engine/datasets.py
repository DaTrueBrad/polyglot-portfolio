"""Synthetic 2D dataset generators for interactive ML visualization.

All coordinates are normalized into roughly [-1, 1] so gradient descent
learning rates behave predictably and canvas rendering stays crisp.
"""

from __future__ import annotations

import numpy as np


def generate_linear_dataset(
    preset: str = "linear_noisy",
    n_points: int = 36,
    seed: int | None = 42,
) -> list[dict[str, float]]:
    rng = np.random.default_rng(seed)

    if preset == "linear_clean":
        xs = np.linspace(-0.85, 0.85, n_points)
        ys = 0.65 * xs + 0.12 + rng.normal(0.0, 0.05, size=n_points)
    elif preset == "linear_outliers":
        xs = rng.uniform(-0.85, 0.85, size=n_points)
        ys = 0.55 * xs - 0.1 + rng.normal(0.0, 0.08, size=n_points)
        # Inject 3 high-leverage outliers to illustrate MSE sensitivity
        ys[:3] = np.array([0.85, -0.82, 0.78])
    else:  # linear_noisy
        xs = rng.uniform(-0.85, 0.85, size=n_points)
        ys = 0.72 * xs - 0.08 + rng.normal(0.0, 0.16, size=n_points)

    ys = np.clip(ys, -0.95, 0.95)
    return [{"x": round(float(x), 4), "y": round(float(y), 4)} for x, y in zip(xs, ys)]


def generate_nonlinear_dataset(
    preset: str = "xor",
    n_points: int = 64,
    seed: int | None = 42,
) -> list[dict[str, float | int]]:
    """Non-linearly separable 2D binary classification benchmarks (XOR, Circles, Moons)."""
    rng = np.random.default_rng(seed)
    points: list[dict[str, float | int]] = []

    if preset == "circles":
        half = n_points // 2
        rem = n_points - half
        # Outer ring -> Class 0
        angles0 = rng.uniform(0.0, 2.0 * np.pi, size=half)
        radii0 = rng.normal(0.72, 0.055, size=half)
        x0 = np.clip(radii0 * np.cos(angles0), -0.95, 0.95)
        y0 = np.clip(radii0 * np.sin(angles0), -0.95, 0.95)

        # Inner core -> Class 1
        angles1 = rng.uniform(0.0, 2.0 * np.pi, size=rem)
        radii1 = np.abs(rng.normal(0.24, 0.055, size=rem))
        x1 = np.clip(radii1 * np.cos(angles1), -0.95, 0.95)
        y1 = np.clip(radii1 * np.sin(angles1), -0.95, 0.95)

        for x, y in zip(x0, y0):
            points.append({"x": round(float(x), 4), "y": round(float(y), 4), "label": 0})
        for x, y in zip(x1, y1):
            points.append({"x": round(float(x), 4), "y": round(float(y), 4), "label": 1})
        return points

    if preset == "moons":
        half = n_points // 2
        rem = n_points - half
        t0 = np.linspace(0.0, np.pi, half)
        t1 = np.linspace(0.0, np.pi, rem)

        # Upper arch (Class 0) & lower interleaving arch (Class 1) centered in [-1, 1]^2
        x0 = (np.cos(t0) - 0.5) * 0.52 + rng.normal(0.0, 0.055, size=half)
        y0 = (np.sin(t0) - 0.25) * 0.72 + rng.normal(0.0, 0.055, size=half)

        x1 = ((1.0 - np.cos(t1)) - 0.5) * 0.52 + rng.normal(0.0, 0.055, size=rem)
        y1 = ((0.42 - np.sin(t1)) - 0.25) * 0.72 + rng.normal(0.0, 0.055, size=rem)

        for x, y in zip(np.clip(x0, -0.95, 0.95), np.clip(y0, -0.95, 0.95)):
            points.append({"x": round(float(x), 4), "y": round(float(y), 4), "label": 0})
        for x, y in zip(np.clip(x1, -0.95, 0.95), np.clip(y1, -0.95, 0.95)):
            points.append({"x": round(float(x), 4), "y": round(float(y), 4), "label": 1})
        return points

    # Default: Classic 4-quadrant XOR
    q = max(4, n_points // 4)
    quadrants = [
        (0.46, 0.46, 0, q),
        (-0.46, -0.46, 0, q),
        (-0.46, 0.46, 1, q),
        (0.46, -0.46, 1, n_points - 3 * q),
    ]
    for cx, cy, label, count in quadrants:
        xs = np.clip(rng.normal(cx, 0.145, size=count), -0.95, 0.95)
        ys = np.clip(rng.normal(cy, 0.145, size=count), -0.95, 0.95)
        for x, y in zip(xs, ys):
            points.append({"x": round(float(x), 4), "y": round(float(y), 4), "label": label})
    return points


def generate_logistic_dataset(
    preset: str = "blobs",
    n_points: int = 44,
    seed: int | None = 42,
) -> list[dict[str, float | int]]:
    if preset in ("xor", "circles", "moons"):
        return generate_nonlinear_dataset(preset=preset, n_points=64, seed=seed)

    rng = np.random.default_rng(seed)
    half = n_points // 2

    if preset == "diagonal":
        x0 = rng.normal(-0.32, 0.24, size=half)
        y0 = rng.normal(0.32, 0.24, size=half)
        x1 = rng.normal(0.32, 0.24, size=n_points - half)
        y1 = rng.normal(-0.32, 0.24, size=n_points - half)
    elif preset == "overlapping":
        x0 = rng.normal(-0.2, 0.32, size=half)
        y0 = rng.normal(-0.15, 0.32, size=half)
        x1 = rng.normal(0.2, 0.32, size=n_points - half)
        y1 = rng.normal(0.15, 0.32, size=n_points - half)
    else:  # blobs
        x0 = rng.normal(-0.42, 0.2, size=half)
        y0 = rng.normal(-0.28, 0.22, size=half)
        x1 = rng.normal(0.42, 0.2, size=n_points - half)
        y1 = rng.normal(0.28, 0.22, size=n_points - half)

    points: list[dict[str, float | int]] = []
    for x, y in zip(np.clip(x0, -0.95, 0.95), np.clip(y0, -0.95, 0.95)):
        points.append({"x": round(float(x), 4), "y": round(float(y), 4), "label": 0})
    for x, y in zip(np.clip(x1, -0.95, 0.95), np.clip(y1, -0.95, 0.95)):
        points.append({"x": round(float(x), 4), "y": round(float(y), 4), "label": 1})
    return points


def generate_kmeans_dataset(
    preset: str = "three_clusters",
    n_points: int = 66,
    seed: int | None = 42,
) -> list[dict[str, float]]:
    """Unlabeled 2D spatial distributions for K-Means clustering."""
    rng = np.random.default_rng(seed)
    points: list[dict[str, float]] = []

    if preset == "anisotropic":
        per = n_points // 3
        counts = [per, per, n_points - 2 * per]
        centers = [(-0.42, 0.42), (0.04, -0.02), (0.45, -0.44)]
        transform = np.array([[0.28, -0.17], [0.15, 0.08]], dtype=np.float64)
        for (cx, cy), cnt in zip(centers, counts):
            raw = rng.normal(0.0, 1.0, size=(cnt, 2)) @ transform
            xs = np.clip(raw[:, 0] + cx, -0.95, 0.95)
            ys = np.clip(raw[:, 1] + cy, -0.95, 0.95)
            for x, y in zip(xs, ys):
                points.append({"x": round(float(x), 4), "y": round(float(y), 4)})
        return points

    if preset == "rings_blobs":
        # 5-way satellite + dense core distribution ideal for exploring K = 2..6
        centers = [
            (-0.54, 0.50, 0.12),
            (0.54, 0.50, 0.12),
            (-0.52, -0.50, 0.12),
            (0.52, -0.50, 0.12),
            (0.0, 0.0, 0.10),
        ]
        base_cnt = n_points // len(centers)
        for idx, (cx, cy, sd) in enumerate(centers):
            cnt = base_cnt if idx < len(centers) - 1 else n_points - base_cnt * (len(centers) - 1)
            xs = np.clip(rng.normal(cx, sd, size=cnt), -0.95, 0.95)
            ys = np.clip(rng.normal(cy, sd, size=cnt), -0.95, 0.95)
            for x, y in zip(xs, ys):
                points.append({"x": round(float(x), 4), "y": round(float(y), 4)})
        return points

    # Default: three_clusters
    per = n_points // 3
    counts = [per, per, n_points - 2 * per]
    centers = [(-0.52, 0.44), (0.54, 0.38), (-0.04, -0.54)]
    for (cx, cy), cnt in zip(centers, counts):
        xs = np.clip(rng.normal(cx, 0.16, size=cnt), -0.95, 0.95)
        ys = np.clip(rng.normal(cy, 0.16, size=cnt), -0.95, 0.95)
        for x, y in zip(xs, ys):
            points.append({"x": round(float(x), 4), "y": round(float(y), 4)})
    return points


def get_all_presets(seed: int | None = 42) -> dict[str, dict[str, list[dict]]]:
    xor_pts = generate_nonlinear_dataset("xor", seed=seed)
    circles_pts = generate_nonlinear_dataset("circles", seed=seed)
    moons_pts = generate_nonlinear_dataset("moons", seed=seed)
    blobs_pts = generate_logistic_dataset("blobs", seed=seed)

    return {
        "linear": {
            "linear_noisy": generate_linear_dataset("linear_noisy", seed=seed),
            "linear_clean": generate_linear_dataset("linear_clean", seed=seed),
            "linear_outliers": generate_linear_dataset("linear_outliers", seed=seed),
        },
        "logistic": {
            "blobs": blobs_pts,
            "diagonal": generate_logistic_dataset("diagonal", seed=seed),
            "overlapping": generate_logistic_dataset("overlapping", seed=seed),
            "xor": xor_pts,
            "circles": circles_pts,
            "moons": moons_pts,
        },
        "mlp": {
            "xor": xor_pts,
            "circles": circles_pts,
            "moons": moons_pts,
            "blobs": blobs_pts,
        },
        "kmeans": {
            "three_clusters": generate_kmeans_dataset("three_clusters", seed=seed),
            "anisotropic": generate_kmeans_dataset("anisotropic", seed=seed),
            "rings_blobs": generate_kmeans_dataset("rings_blobs", seed=seed),
        },
    }
