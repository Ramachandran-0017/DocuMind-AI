"""Rebuild the synthetic corpus and select a pipeline on validation macro F1."""

import hashlib
import json
import random
import re
from datetime import UTC, datetime
from itertools import combinations
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
import sklearn

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

root = Path(__file__).resolve().parents[1]
out = root / "models"
seed = 41
topics = {
    "Invoice": "Invoice number INV|Please remit the outstanding balance|Payment due date|Vendor name and customer name|Bill to client|Amount payable by bank transfer|Subtotal tax total amount currency|Invoice date and due date|Line items quantity unit price|Terms net thirty days",
    "Receipt": "Receipt for purchase|Amount paid in cash|Thank you for shopping|Card transaction approved|Cashier register number|Sales tax total change returned|Store terminal purchase date|Keep your receipt|Refund to original card|Item subtotal and tender",
    "Resume": "Resume candidate profile|Professional experience|Technical skills Python SQL|Education degree BTech|Projects and certifications|Contact information email phone|Developed software applications|Work history engineer|Internship experience|Curriculum vitae qualifications",
    "Contract": "Contract date expiration date|Agreement between parties|Payment terms and obligations|This agreement shall terminate|Governing law and jurisdiction|Confidentiality clauses|Party agrees to indemnify|Signed by both parties|Effective date of contract|Breach of terms",
    "Research paper": "Abstract and keywords|Introduction related work|Methods and results|Experimental dataset|References and citations|The proposed method|Statistical significance|Study participants|Model evaluation and discussion|Conclusion and future research",
    "Business report": "Quarterly business report|Executive summary revenue|Operating profit margin|Growth in sales|Financial results forecast|Market outlook analysis|Year over year performance|Management discussion|Quarterly expenses|Annual budget and strategy",
    "Employee policy": "Employee handbook|Workplace policy|Staff leave entitlement|Employees must comply|Human resources approval|Paid time off|Code of conduct|Remote work guidelines|Attendance policy|Disciplinary action",
    "Other": "Dear team|Meeting notes|Travel itinerary|Recipe ingredients|Agenda and schedule|Personal letter|Weekend plans|Weather update|Event invitation|General information",
}


def dataset():
    rng = random.Random(seed)
    fragments = [x for parts in topics.values() for x in parts.split("|")]
    rows = []
    for label, parts in topics.items():
        for a, b in combinations(parts.split("|"), 2):
            words = [
                a,
                b,
                rng.choice(fragments),
                rng.choice(["Northwind", "Lakeview", "Harbor", "Orchid"]),
            ]
            rng.shuffle(words)
            rows.append((label, ". ".join(words)))
    df = pd.DataFrame(rows, columns=["category", "text"])
    df.text = df.text.map(lambda x: re.sub(r"\s+", " ", x).strip().lower())
    return df.drop_duplicates("text")


def metrics(y, pred):
    p, r, f, _ = precision_recall_fscore_support(y, pred, average="macro", zero_division=0)
    return dict(
        accuracy=accuracy_score(y, pred),
        precision=float(p),
        recall=float(r),
        macro_f1=float(f),
        weighted_f1=f1_score(y, pred, average="weighted"),
    )


def train(track=True):
    out.mkdir(parents=True, exist_ok=True)
    df = dataset()
    (root / "datasets").mkdir(exist_ok=True)
    df.to_csv(root / "datasets/synthetic.csv", index=False)
    train_df, rest = train_test_split(df, stratify=df.category, test_size=0.4, random_state=seed)
    valid, test = train_test_split(rest, stratify=rest.category, test_size=0.5, random_state=seed)
    candidates = []
    if track:
        import mlflow

        if not __import__("os").getenv("MLFLOW_TRACKING_URI"):
            mlflow.set_tracking_uri("sqlite:///.runtime/experiments.db")
        mlflow.set_experiment("DocuMind")
    for name, make in [
        ("Naive Bayes", lambda c: MultinomialNB(alpha=c)),
        ("Logistic Regression", lambda c: LogisticRegression(C=c, max_iter=1000)),
        ("Linear SVM", lambda c: LinearSVC(C=c, random_state=seed)),
    ]:
        for c in (0.1, 1.0, 5.0):
            pipe = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), make(c))
            pipe.fit(train_df.text, train_df.category)
            row = {
                "name": name,
                "parameter": c,
                **metrics(valid.category, pipe.predict(valid.text)),
            }
            candidates.append((pipe, row))
            if track:
                with mlflow.start_run(run_name=name):
                    mlflow.log_params({"model": name, "alpha_or_C": c, "seed": seed})
                    mlflow.log_metrics(
                        {k: v for k, v in row.items() if k not in ("name", "parameter")}
                    )
    winner, choice = max(candidates, key=lambda pair: pair[1]["macro_f1"])
    predictions = winner.predict(test.text)
    labels = winner.classes_.tolist()
    cm = confusion_matrix(test.category, predictions, labels=labels)
    fig, ax = plt.subplots(figsize=(10, 8))
    ConfusionMatrixDisplay(cm, display_labels=labels).plot(
        ax=ax, cmap="Purples", xticks_rotation=35, colorbar=False
    )
    ax.set_title("Held-out documents • synthetic corpus")
    fig.tight_layout()
    fig.savefig(out / "confusion.png")
    plt.close(fig)
    version = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    joblib.dump(winner, out / f"{version}.joblib", compress=3)
    report = dict(
        version=version,
        sklearn=sklearn.__version__,
        trained_at=datetime.now(UTC).isoformat(),
        sha256=hashlib.sha256((out / f"{version}.joblib").read_bytes()).hexdigest(),
        distribution=df.category.value_counts().to_dict(),
        average_words=float(np.mean(df.text.str.split().str.len())),
        splits=[len(x) for x in (train_df, valid, test)],
        labels=labels,
        confusion=cm.tolist(),
        validation=[r for _, r in candidates],
        selected=choice,
        test=metrics(test.category, predictions),
    )
    for name in (version, "current"):
        (out / f"{name}.json").write_text(json.dumps(report, indent=2))
    print(choice, report["test"])
    return report


if __name__ == "__main__":
    import sys

    Path(".runtime").mkdir(exist_ok=True)
    train("--no-track" not in sys.argv)
