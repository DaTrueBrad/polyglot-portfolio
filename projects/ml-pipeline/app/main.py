"""FastAPI service exposing the pure-Python ML engine over HTTP.

Designed for Google Cloud Run (stateless, listens on $PORT, CORS-enabled).
"""

from __future__ import annotations

from collections import OrderedDict, deque
import os
import time

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from engine.datasets import get_all_presets
from engine.kmeans import train_kmeans_clustering
from engine.linear_reg import train_linear_regression
from engine.logistic_reg import train_logistic_regression
from engine.mlp import train_mlp_classifier

app = FastAPI(
    title="Polyglot Portfolio — ML Pipeline API",
    description="From-scratch NumPy gradient descent, backpropagation, and Lloyd's K-Means compared against Scikit-Learn.",
    version="2.0.0",
)

DEFAULT_CORS_ORIGINS = [
    "https://host-app-924816119236.us-central1.run.app",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


def _parse_cors_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "").strip()
    if not raw:
        return list(DEFAULT_CORS_ORIGINS)
    origins = [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]
    return origins or list(DEFAULT_CORS_ORIGINS)


_TRAIN_WINDOW_SECONDS = 60.0
_TRAIN_MAX_REQUESTS = int(os.environ.get("ML_TRAIN_RATE_LIMIT_PER_MIN", "30"))
_TRAIN_MAX_KEYS = 1024
_train_buckets: OrderedDict[str, deque[float]] = OrderedDict()


def _extract_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if parts:
            return parts[-1]
    return request.client.host if request.client else "unknown"


def _enforce_train_rate_limit(request: Request) -> None:
    ip = _extract_client_ip(request)
    now = time.monotonic()
    cutoff = now - _TRAIN_WINDOW_SECONDS
    bucket = _train_buckets.get(ip)
    if bucket is None:
        if len(_train_buckets) >= _TRAIN_MAX_KEYS:
            _train_buckets.popitem(last=False)
        bucket = deque()
        _train_buckets[ip] = bucket
    else:
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        _train_buckets.move_to_end(ip)
    if len(bucket) >= _TRAIN_MAX_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail="Training rate limit exceeded. Please wait a minute before retrying.",
        )
    bucket.append(now)


app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


class LinearPoint(BaseModel):
    x: float = Field(..., ge=-2.0, le=2.0)
    y: float = Field(..., ge=-2.0, le=2.0)


class LogisticPoint(BaseModel):
    x: float = Field(..., ge=-2.0, le=2.0)
    y: float = Field(..., ge=-2.0, le=2.0)
    label: int = Field(..., ge=0, le=1)


class LinearTrainRequest(BaseModel):
    points: list[LinearPoint] = Field(..., min_length=2, max_length=500)
    learning_rate: float = Field(0.25, gt=0.0, le=10.0)
    epochs: int = Field(80, ge=1, le=1000)


class LogisticTrainRequest(BaseModel):
    points: list[LogisticPoint] = Field(..., min_length=2, max_length=500)
    learning_rate: float = Field(0.8, gt=0.0, le=50.0)
    epochs: int = Field(120, ge=1, le=1000)


class MLPTrainRequest(BaseModel):
    points: list[LogisticPoint] = Field(..., min_length=2, max_length=500)
    learning_rate: float = Field(1.5, gt=0.0, le=50.0)
    epochs: int = Field(300, ge=1, le=2000)
    hidden_units: int = Field(6, ge=2, le=16)
    seed: int = Field(42, ge=0, le=100000)


class KMeansTrainRequest(BaseModel):
    points: list[LinearPoint] = Field(..., min_length=2, max_length=500)
    k: int = Field(3, ge=2, le=8)
    max_iters: int = Field(25, ge=1, le=100)
    init: str = Field("kmeans++", pattern=r"^(kmeans\+\+|random)$")
    seed: int = Field(42, ge=0, le=100000)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "engine": "numpy+scikit-learn"}


@app.get("/datasets")
def datasets(seed: int | None = Query(default=42, ge=0, le=100000)) -> dict:
    return get_all_presets(seed=seed)


@app.post("/train/linear", dependencies=[Depends(_enforce_train_rate_limit)])
def train_linear(req: LinearTrainRequest) -> dict:
    try:
        return train_linear_regression(
            xs=[p.x for p in req.points],
            ys=[p.y for p in req.points],
            learning_rate=req.learning_rate,
            epochs=req.epochs,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/train/logistic", dependencies=[Depends(_enforce_train_rate_limit)])
def train_logistic(req: LogisticTrainRequest) -> dict:
    try:
        return train_logistic_regression(
            xs=[p.x for p in req.points],
            ys=[p.y for p in req.points],
            labels=[p.label for p in req.points],
            learning_rate=req.learning_rate,
            epochs=req.epochs,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/train/mlp", dependencies=[Depends(_enforce_train_rate_limit)])
def train_mlp(req: MLPTrainRequest) -> dict:
    try:
        return train_mlp_classifier(
            xs=[p.x for p in req.points],
            ys=[p.y for p in req.points],
            labels=[p.label for p in req.points],
            hidden_units=req.hidden_units,
            learning_rate=req.learning_rate,
            epochs=req.epochs,
            seed=req.seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/train/kmeans", dependencies=[Depends(_enforce_train_rate_limit)])
def train_kmeans(req: KMeansTrainRequest) -> dict:
    try:
        return train_kmeans_clustering(
            xs=[p.x for p in req.points],
            ys=[p.y for p in req.points],
            k=req.k,
            max_iters=req.max_iters,
            init=req.init,
            seed=req.seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
