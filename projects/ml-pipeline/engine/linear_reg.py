"""Linear Regression trained from scratch via Batch Gradient Descent.

Model:   y_hat = w * x + b
Loss:    MSE = (1 / N) * sum((y_hat - y)^2)
Grads:   dL/dw = (2 / N) * sum((y_hat - y) * x)
         dL/db = (2 / N) * sum(y_hat - y)

Also computes the exact Scikit-Learn OLS solution so the UI can overlay
the theoretical optimum alongside our manual gradient descent trajectory.
"""

from __future__ import annotations

import math
import numpy as np
from sklearn.linear_model import LinearRegression


MAX_HISTORY_FRAMES = 150


def _downsample_history(full_history: list[dict[str, float | int]]) -> list[dict[str, float | int]]:
    if len(full_history) <= MAX_HISTORY_FRAMES:
        return full_history
    indices = np.linspace(0, len(full_history) - 1, MAX_HISTORY_FRAMES, dtype=int)
    unique_indices = sorted(set(int(i) for i in indices))
    return [full_history[i] for i in unique_indices]


def train_linear_regression(
    xs: list[float],
    ys: list[float],
    learning_rate: float = 0.25,
    epochs: int = 80,
) -> dict:
    if len(xs) < 2 or len(xs) != len(ys):
        raise ValueError("Provide at least 2 (x, y) points of equal length.")

    x = np.asarray(xs, dtype=np.float64)
    y = np.asarray(ys, dtype=np.float64)
    n = float(len(x))

    # Start from a deliberately neutral initial guess so convergence is visible
    w = 0.0
    b = 0.0

    full_history: list[dict[str, float | int]] = []
    diverged = False

    for epoch in range(epochs + 1):
        with np.errstate(over="ignore", invalid="ignore"):
            preds = w * x + b
            errors = preds - y
            loss = float(np.mean(errors ** 2))

        if not math.isfinite(loss) or loss > 1e6:
            diverged = True
            break

        full_history.append(
            {
                "epoch": epoch,
                "w": round(float(w), 6),
                "b": round(float(b), 6),
                "loss": round(loss, 6),
            }
        )

        if epoch < epochs:
            dw = (2.0 / n) * float(np.sum(errors * x))
            db = (2.0 / n) * float(np.sum(errors))
            w -= learning_rate * dw
            b -= learning_rate * db

    if not diverged and len(full_history) >= 3:
        initial_loss = float(full_history[0]["loss"])
        final_loss = float(full_history[-1]["loss"])
        if final_loss > max(initial_loss * 1.05, initial_loss + 1e-4):
            diverged = True

    history = _downsample_history(full_history)

    # Scikit-Learn closed-form reference (Ordinary Least Squares)
    sk_model = LinearRegression()
    sk_model.fit(x.reshape(-1, 1), y)
    sk_w = float(sk_model.coef_[0])
    sk_b = float(sk_model.intercept_)
    sk_loss = float(np.mean((sk_w * x + sk_b - y) ** 2))

    return {
        "history": history,
        "sklearn_reference": {
            "w": round(sk_w, 6),
            "b": round(sk_b, 6),
            "loss": round(sk_loss, 6),
        },
        "diverged": diverged,
        "epochs_completed": history[-1]["epoch"] if history else 0,
    }
