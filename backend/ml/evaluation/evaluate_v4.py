"""
PRD v4.0 Phase 3 Evaluation Framework (§5).

Implements exact, leakage-free evaluation metrics:
- NDCG@5 vs baseline ("district's most-grown 5 crops")
- Yield interval coverage P10-P90 (pass condition: 75%-85%)
- Land-class confusion matrix & per-class recall
"""
from __future__ import annotations

import math
from collections import Counter
from typing import Sequence


def ndcg_at_k(predicted: Sequence[str], relevant: Sequence[str], k: int = 5) -> float:
    """Computes binary-relevance NDCG@k."""
    if not relevant:
        return 0.0
    rel_set = set(relevant)
    dcg = sum(
        (1.0 / math.log2(i + 2))
        for i, item in enumerate(predicted[:k])
        if item in rel_set
    )
    ideal_hits = min(k, len(rel_set))
    idcg = sum(1.0 / math.log2(i + 2) for i in range(ideal_hits))
    return round(dcg / idcg, 4) if idcg > 0 else 0.0


def evaluate_yield_coverage(
    actuals: Sequence[float],
    p10: Sequence[float],
    p90: Sequence[float],
) -> dict:
    """Evaluates P10-P90 empirical interval coverage against target [75%, 85%]."""
    if not (len(actuals) == len(p10) == len(p90)) or not actuals:
        raise ValueError("actuals, p10, and p90 must be non-empty sequences of equal length.")
    inside = sum(1 for y, lo, hi in zip(actuals, p10, p90) if lo <= y <= hi)
    coverage_pct = round(100.0 * inside / len(actuals), 2)
    return {
        "n_samples": len(actuals),
        "coverage_p10_p90_pct": coverage_pct,
        "passes_target_75_85": 75.0 <= coverage_pct <= 85.0,
    }


def land_class_confusion_matrix(
    y_true: Sequence[str],
    y_pred: Sequence[str],
) -> dict:
    """Computes confusion matrix and per-class recall for hand-labelled points."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("y_true and y_pred must be non-empty sequences of equal length.")
    labels = sorted(set(y_true) | set(y_pred))
    matrix = {t: {p: 0 for p in labels} for t in labels}
    for t, p in zip(y_true, y_pred):
        matrix[t][p] += 1

    recalls = {}
    for lbl in labels:
        row_total = sum(matrix[lbl].values())
        recalls[lbl] = round(matrix[lbl][lbl] / row_total, 4) if row_total > 0 else 0.0

    accuracy = round(sum(1 for t, p in zip(y_true, y_pred) if t == p) / len(y_true), 4)
    return {
        "labels": labels,
        "n_samples": len(y_true),
        "accuracy": accuracy,
        "per_class_recall": recalls,
        "matrix": matrix,
    }


def compare_recommender_to_baseline(
    eval_cases: Sequence[dict],
    most_grown_top5: Sequence[str],
    k: int = 5,
) -> dict:
    """Compares model NDCG@k against the naive 'district top-5 most-grown' baseline."""
    if not eval_cases:
        return {"status": "no_eval_cases"}
    model_scores = [ndcg_at_k(c["predicted"], c["actual_top"], k=k) for c in eval_cases]
    base_scores = [ndcg_at_k(most_grown_top5, c["actual_top"], k=k) for c in eval_cases]
    avg_model = round(sum(model_scores) / len(model_scores), 4)
    avg_base = round(sum(base_scores) / len(base_scores), 4)
    return {
        "n_cases": len(eval_cases),
        "metric": f"NDCG@{k}",
        "model_score": avg_model,
        "baseline_score": avg_base,
        "beats_baseline": avg_model > avg_base,
    }
