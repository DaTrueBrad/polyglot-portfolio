"""2D Binary Logistic Regression trained from scratch via Batch Gradient Descent.

Model:   z = w1 * x + w2 * y + b
         p = sigmoid(z) = 1 / (1 + exp(-z))
Loss:    BCE = -(1 / N) * sum(label * log(p) + (1 - label) * log(1 - p))
Grads:   dL/dw1 = (1 / N) * sum((p - label) * x)
         dL/dw2 = (1 / N) * sum((p - label) * y)
         dL/db  = (1 / N) * sum(p - label)

Also computes a Scikit-Learn LogisticRegression reference for comparison.
"""

from __future__ import annotations

import math
import numpy as np
from sklearn.linear_model import LogisticRegression


MAX_HISTORY_FRAMES = 150


def _sigmoid(z: np.ndarray) -> np.ndarray:
    z_clipped = np.clip(z, -60.0, 60.0)
    return 1.0 / (1.0 + np.exp(-z_clipped))


def _bce_from_logits(logits: np.ndarray, targets: np.ndarray) -> float:
    return float(np.mean(np.logaddexp(0.0, logits) - logits * targets))


def _downsample_history(full_history: list[dict[str, float | int]]) -> list[dict[str, float | int]]:
    if len(full_history) <= MAX_HISTORY_FRAMES:
        return full_history
    indices = np.linspace(0, len(full_history) - 1, MAX_HISTORY_FRAMES, dtype=int)
    unique_indices = sorted(set(int(i) for i in indices))
    return [full_history[i] for i in unique_indices]


def train_logistic_regression(
    xs: list[float],
    ys: list[float],
    labels: list[int],
    learning_rate: float = 0.8,
    epochs: int = 120,
) -> dict:
    if len(xs) < 2 or not (len(xs) == len(ys) == len(labels)):
        raise ValueError("Provide at least 2 labeled (x, y, label) points.")

    x = np.asarray(xs, dtype=np.float64)
    y = np.asarray(ys, dtype=np.float64)
    t = np.asarray(labels, dtype=np.float64)

    if len(np.unique(t)) < 2:
        raise ValueError("Need at least one point from each class (0 and 1).")

    n = float(len(x))
    w1 = 0.0
    w2 = 0.0
    b = 0.0

    full_history: list[dict[str, float | int]] = []
    diverged = False
    peak_loss = 0.0

    for epoch in range(epochs + 1):
        with np.errstate(over="ignore", invalid="ignore"):
            logits = w1 * x + w2 * y + b
            probs = _sigmoid(logits)
            loss = _bce_from_logits(logits, t)
        preds = (probs >= 0.5).astype(np.float64)
        accuracy = float(np.mean(preds == t))

        if not math.isfinite(loss) or loss > 50.0:
            diverged = True
            break

        peak_loss = max(peak_loss, loss)

        full_history.append(
            {
                "epoch": epoch,
                "w1": round(float(w1), 6),
                "w2": round(float(w2), 6),
                "b": round(float(b), 6),
                "loss": round(loss, 6),
                "accuracy": round(accuracy, 4),
            }
        )

        if epoch < epochs:
            diff = probs - t
            dw1 = (1.0 / n) * float(np.sum(diff * x))
            dw2 = (1.0 / n) * float(np.sum(diff * y))
            db = (1.0 / n) * float(np.sum(diff))
            w1 -= learning_rate * dw1
            w2 -= learning_rate * dw2
            b -= learning_rate * db

    if not diverged and len(full_history) >= 3:
        initial_loss = float(full_history[0]["loss"])
        final_loss = float(full_history[-1]["loss"])
        # Convex BCE with stable step size never overshoots far above initial ln(2) loss
        if peak_loss > initial_loss * 1.35 or final_loss > initial_loss * 1.05:
            diverged = True

    history = _downsample_history(full_history)

    # Scikit-Learn reference (high C = minimal L2 regularization for fair comparison)
    features = np.column_stack([x, y])
    sk_model = LogisticRegression(C=100.0, max_iter=500)
    sk_model.fit(features, t.astype(int))
    sk_w1 = float(sk_model.coef_[0][0])
    sk_w2 = float(sk_model.coef_[0][1])
    sk_b = float(sk_model.intercept_[0])
    sk_acc = float(sk_model.score(features, t.astype(int)))
    sk_loss = _bce_from_logits(sk_w1 * x + sk_w2 * y + sk_b, t)

    return {
        "history": history,
        "sklearn_reference": {
            "w1": round(sk_w1, 6),
            "w2": round(sk_w2, 6),
            "b": round(sk_b, 6),
            "loss": round(sk_loss, 6),
            "accuracy": round(sk_acc, 4),
        },
        "diverged": diverged,
        "epochs_completed": history[-1]["epoch"] if history else 0,
    }
