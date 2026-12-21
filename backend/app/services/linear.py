"""Inference for the trained TF-IDF unigram/bigram LinearSVC without SciPy."""

import re
from collections import Counter

import numpy as np


def predict(model, text):
    words = re.findall(r"(?u)\b\w\w+\b", text.lower())
    counts = Counter(words)
    counts.update(f"{a} {b}" for a, b in zip(words, words[1:], strict=False))
    vocab = model["vocabulary"]
    weights = np.zeros(len(vocab))
    for word, count in counts.items():
        i = vocab.get(word)
        if i is not None:
            weights[i] = (1 + np.log(count)) * model["idf"][i]
    norm = np.linalg.norm(weights)
    if norm:
        weights /= norm
    scores = np.asarray(model["coefficients"]) @ weights + model["intercept"]
    rank = scores.argsort()
    margin = float(scores[rank[-1]] - scores[rank[-2]])
    label = (
        model["classes"][rank[-1]] if margin >= 0.16 and np.count_nonzero(weights) >= 2 else "Other"
    )
    return label, margin
