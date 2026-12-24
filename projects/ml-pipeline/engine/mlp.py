"""2-Layer Multi-Layer Perceptron (MLP) trained from scratch via NumPy Backpropagation.

Architecture:
    Input X in R^(N x 2)
    Hidden Layer: Z1 = X @ W1 + b1,  A1 = tanh(Z1)       where W1 in R^(2 x H), b1 in R^(1 x H)
    Output Layer: Z2 = A1 @ W2 + b2, P  = sigmoid(Z2)    where W2 in R^(H x 1), b2 in R

Loss:
    Binary Cross-Entropy (stabilized via logaddexp):
    L = (1 / N) * sum(log(1 + exp(Z2)) - Y * Z2)

Manual Backpropagation:
    dZ2 = (P - Y) / N
    dW2 = A1.T @ dZ2
    db2 = sum(dZ2)
    dA1 = dZ2 @ W2.T
    dZ1 = dA1 * (1 - A1^2)          # derivative of tanh(z) = 1 - tanh^2(z)
    dW1 = X.T @ dZ1
    db1 = sum(dZ1, axis=0)

Returns compact JSON weight matrices across up to 120 sampled frames so the client
canvas can evaluate the full 2D non-linear probability field at 60fps.
"""

from __future__ import annotations

import math
import warnings
import numpy as np
from sklearn.neural_network import MLPClassifier


MAX_HISTORY_FRAMES = 120


def _sigmoid(z: np.ndarray) -> np.ndarray:
    z_clipped = np.clip(z, -60.0, 60.0)
    return 1.0 / (1.0 + np.exp(-z_clipped))


def _bce_from_logits(logits: np.ndarray, targets: np.ndarray) -> float:
    return float(np.mean(np.logaddexp(0.0, logits) - logits * targets))


def _downsample_history(full_history: list[dict]) -> list[dict]:
    if len(full_history) <= MAX_HISTORY_FRAMES:
        return full_history
    indices = np.linspace(0, len(full_history) - 1, MAX_HISTORY_FRAMES, dtype=int)
    unique_indices = sorted(set(int(i) for i in indices))
    return [full_history[i] for i in unique_indices]


def _serialize_weights(
    W1: np.ndarray,
    b1: np.ndarray,
    W2: np.ndarray,
    b2: float,
) -> tuple[list[list[float]], list[float], list[float], float]:
    w1_list = [[round(float(v), 5) for v in row] for row in W1]
    b1_list = [round(float(v), 5) for v in b1.ravel()]
    w2_list = [round(float(v), 5) for v in W2.ravel()]
    b2_val = round(float(b2), 5)
    return w1_list, b1_list, w2_list, b2_val


def train_mlp_classifier(
    xs: list[float],
    ys: list[float],
    labels: list[int],
    hidden_units: int = 6,
    learning_rate: float = 1.5,
    epochs: int = 300,
    seed: int = 42,
) -> dict:
    if len(xs) < 2 or not (len(xs) == len(ys) == len(labels)):
        raise ValueError("Provide at least 2 labeled (x, y, label) points.")
    if hidden_units < 2 or hidden_units > 16:
        raise ValueError("hidden_units must be between 2 and 16.")

    X = np.column_stack([np.asarray(xs, dtype=np.float64), np.asarray(ys, dtype=np.float64)])
    Y = np.asarray(labels, dtype=np.float64).reshape(-1, 1)

    if len(np.unique(Y)) < 2:
        raise ValueError("Need at least one point from each class (0 and 1).")

    n = float(len(X))
    rng = np.random.default_rng(seed)

    # Symmetry-breaking Xavier initialization with non-zero hidden bias spread
    # so radial datasets centered at (0, 0) (like concentric circles) escape origin saddles immediately.
    W1 = rng.normal(0.0, 1.15, size=(2, hidden_units))
    b1 = rng.uniform(-0.55, 0.55, size=(1, hidden_units))
    W2 = rng.normal(0.0, np.sqrt(1.0 / hidden_units), size=(hidden_units, 1))
    b2 = 0.0

    full_history: list[dict] = []
    diverged = False
    peak_loss = 0.0

    for epoch in range(epochs + 1):
        with np.errstate(over="ignore", invalid="ignore"):
            Z1 = X @ W1 + b1
            A1 = np.tanh(Z1)
            Z2 = A1 @ W2 + b2
            P = _sigmoid(Z2)
            loss = _bce_from_logits(Z2, Y)

        if not math.isfinite(loss) or loss > 50.0:
            diverged = True
            break

        preds = (P >= 0.5).astype(np.float64)
        accuracy = float(np.mean(preds == Y))
        peak_loss = max(peak_loss, loss)

        w1_s, b1_s, w2_s, b2_s = _serialize_weights(W1, b1, W2, b2)
        full_history.append(
            {
                "epoch": epoch,
                "W1": w1_s,
                "b1": b1_s,
                "W2": w2_s,
                "b2": b2_s,
                "loss": round(loss, 6),
                "accuracy": round(accuracy, 4),
            }
        )

        if epoch < epochs:
            dZ2 = (P - Y) / n
            dW2 = A1.T @ dZ2
            db2 = float(np.sum(dZ2))
            dA1 = dZ2 @ W2.T
            dZ1 = dA1 * (1.0 - A1 ** 2)
            dW1 = X.T @ dZ1
            db1 = np.sum(dZ1, axis=0, keepdims=True)

            W1 -= learning_rate * dW1
            b1 -= learning_rate * db1
            W2 -= learning_rate * dW2
            b2 -= learning_rate * db2

    if not diverged and len(full_history) >= 5:
        initial_loss = float(full_history[0]["loss"])
        final_loss = float(full_history[-1]["loss"])
        if peak_loss > max(initial_loss * 2.2, 1.8) or final_loss > max(initial_loss * 1.15, 0.95):
            diverged = True

    history = _downsample_history(full_history)

    # Scikit-Learn MLPClassifier reference (quasi-Newton L-BFGS solver on matching tanh architecture)
    sk_model = MLPClassifier(
        hidden_layer_sizes=(hidden_units,),
        activation="tanh",
        solver="lbfgs",
        alpha=1e-3,
        max_iter=600,
        random_state=seed,
    )
    y_int = Y.ravel().astype(int)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        sk_model.fit(X, y_int)

    sk_probs = np.clip(sk_model.predict_proba(X)[:, 1], 1e-12, 1.0 - 1e-12)
    t_flat = Y.ravel()
    sk_loss = float(-np.mean(t_flat * np.log(sk_probs) + (1.0 - t_flat) * np.log(1.0 - sk_probs)))
    sk_acc = float(sk_model.score(X, y_int))
    sk_w1, sk_b1, sk_w2, sk_b2 = _serialize_weights(
        sk_model.coefs_[0],
        sk_model.intercepts_[0],
        sk_model.coefs_[1],
        float(sk_model.intercepts_[1][0]),
    )

    return {
        "history": history,
        "sklearn_reference": {
            "accuracy": round(sk_acc, 4),
            "loss": round(sk_loss, 6),
            "W1": sk_w1,
            "b1": sk_b1,
            "W2": sk_w2,
            "b2": sk_b2,
        },
        "diverged": diverged,
        "epochs_completed": history[-1]["epoch"] if history else 0,
        "hidden_units": hidden_units,
    }
