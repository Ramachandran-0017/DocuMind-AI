"""Run with PYTHONPATH=backend in the training environment after updating the SVM."""

import json
from pathlib import Path

from app.services.classifier import load

pipeline, report = load()
vec, svm = pipeline.steps[0][1], pipeline.steps[1][1]
assert vec.ngram_range == (1, 2) and vec.sublinear_tf and vec.norm == "l2"
model = dict(
    sha256=report["sha256"],
    vocabulary={k: int(v) for k, v in vec.vocabulary_.items()},
    idf=vec.idf_.tolist(),
    coefficients=svm.coef_.tolist(),
    intercept=svm.intercept_.tolist(),
    classes=svm.classes_.tolist(),
)
Path("ml/models/linear.json").write_text(json.dumps(model, separators=(",", ":")), encoding="utf8")
