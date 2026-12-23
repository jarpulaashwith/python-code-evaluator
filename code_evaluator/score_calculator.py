"""Transparent scoring; scores are heuristics, not correctness guarantees."""
from collections import Counter
from .rules import RULES, WEIGHTS

def calculate_score(codes):
    """Return a 0–100 grade and category scores from issue codes.

    Repeated findings count up to five times per rule. A parse/read error
    invalidates the result and returns zero rather than a misleading grade.
    """
    counts = Counter(codes)
    scores = dict(WEIGHTS)
    if any(RULES[code].severity == "error" for code in counts):
        return 0, {category: 0 for category in scores}
    for code, count in counts.items():
        rule = RULES[code]
        scores[rule.category] = max(0, scores[rule.category] -
                                    rule.penalty * min(count, 5))
    return sum(scores.values()), scores
