 # similarity/scoring.py
# ==========================================
# Scoring Utilities untuk Hybrid Similarity
# ==========================================

# Bobot kontribusi tiap komponen similarity
WEIGHTS = {
    "topic": 0.25,
    "lo":    0.25,
    "so":    0.20,
    "lg":    0.20,
    "prereq": 0.10
}


# ==========================================
# Jaccard Similarity (Exact Overlap)
# ==========================================
def jaccard_score(set_a, set_b):
    """
    Mengukur overlap exact antar dua set.

    Return:
        float antara 0.0 - 1.0
    """

    if not set_a or not set_b:
        return 0.0

    intersection = len(set_a.intersection(set_b))
    union = len(set_a.union(set_b))

    return intersection / union
