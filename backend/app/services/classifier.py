import hashlib
import json
from functools import lru_cache

import numpy as np

from ..config import cfg


@lru_cache
def load():
    metrics = json.loads((cfg.model_dir / "current.json").read_text())
    if cfg.supabase_url:
        model = json.loads((cfg.model_dir / "linear.json").read_text())
        if model["sha256"] != metrics["sha256"]:
            raise RuntimeError("Re-export the compact classifier")
        return model, metrics
    import joblib

    path = cfg.model_dir / (metrics["version"] + ".joblib")
    if hashlib.sha256(path.read_bytes()).hexdigest() != metrics["sha256"]:
        raise RuntimeError("Artifact mismatch")
    return joblib.load(path), metrics


def classify(text: str):
    model, report = load()
    if cfg.supabase_url:
        from .linear import predict

        return (*predict(model, text), report)
    values = (
        model.decision_function([text])[0]
        if hasattr(model, "decision_function")
        else model.predict_log_proba([text])[0]
    )
    rank = np.argsort(values)
    margin = float(values[rank[-1]] - values[rank[-2]])
    label = (
        str(model.classes_[rank[-1]])
        if margin >= 0.16 and model[0].transform([text]).nnz >= 2
        else "Other"
    )
    return label, margin, report
