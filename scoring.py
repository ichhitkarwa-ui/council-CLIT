"""Bayesian score aggregation — variance-weighted voting."""

import math


def compute_evaluator_weights(all_scores: dict[str, dict[str, float]]) -> dict[str, float]:
    """
    Compute reliability weights for each evaluator based on score variance.

    Evaluators who give consistent, spread-out scores (not all 7s, not all 1s and 10s)
    get higher weight. Erratic evaluators get downweighted.

    Args:
        all_scores: {evaluator_name: {target_name: score}}

    Returns:
        {evaluator_name: weight} where weights sum to 1.0
    """
    weights = {}

    for evaluator, scores in all_scores.items():
        values = list(scores.values())
        if len(values) < 2:
            weights[evaluator] = 1.0
            continue

        # Compute variance
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        std_dev = math.sqrt(variance)

        # Ideal std_dev is around 1.5-2.5 (meaningful differentiation)
        # Too low (< 0.5) = everything scored the same = useless evaluator
        # Too high (> 3.5) = random/extreme scoring = unreliable

        if std_dev < 0.3:
            # Nearly identical scores — this evaluator isn't differentiating
            weight = 0.3
        elif std_dev > 3.5:
            # Wild swings — unreliable evaluator
            weight = 0.5
        else:
            # Good range — reward moderate variance
            # Peak weight at std_dev ≈ 2.0
            weight = 1.0 - 0.15 * abs(std_dev - 2.0)
            weight = max(weight, 0.4)

        weights[evaluator] = round(weight, 3)

    # Normalize so weights sum to 1.0
    total = sum(weights.values())
    if total > 0:
        weights = {k: round(v / total, 4) for k, v in weights.items()}

    return weights


def weighted_aggregate(
    all_scores: dict[str, dict[str, float]],
    weights: dict[str, float],
) -> dict[str, float]:
    """
    Compute weighted average scores for each target agent.

    Args:
        all_scores: {evaluator_name: {target_name: score}}
        weights: {evaluator_name: weight}

    Returns:
        {target_name: weighted_avg_score}
    """
    # Collect all target names
    targets = set()
    for scores in all_scores.values():
        targets.update(scores.keys())

    result = {}
    for target in targets:
        weighted_sum = 0.0
        weight_sum = 0.0

        for evaluator, scores in all_scores.items():
            if target in scores:
                w = weights.get(evaluator, 1.0)
                weighted_sum += scores[target] * w
                weight_sum += w

        result[target] = round(weighted_sum / weight_sum, 2) if weight_sum > 0 else 5.0

    return result


def get_evaluator_report(
    all_scores: dict[str, dict[str, float]],
    weights: dict[str, float],
) -> list[tuple[str, float, float, str]]:
    """
    Generate a report of evaluator reliability.

    Returns list of (name, weight, std_dev, verdict) sorted by weight desc.
    """
    report = []

    for evaluator, scores in all_scores.items():
        values = list(scores.values())
        mean = sum(values) / len(values) if values else 0
        variance = sum((v - mean) ** 2 for v in values) / len(values) if len(values) > 1 else 0
        std_dev = math.sqrt(variance)
        weight = weights.get(evaluator, 0)

        if std_dev < 0.3:
            verdict = "⚠️  flat scorer"
        elif std_dev > 3.5:
            verdict = "⚠️  erratic"
        elif weight >= 0.18:
            verdict = "✅ reliable"
        else:
            verdict = "  neutral"

        report.append((evaluator, weight, round(std_dev, 2), verdict))

    report.sort(key=lambda x: x[1], reverse=True)
    return report
