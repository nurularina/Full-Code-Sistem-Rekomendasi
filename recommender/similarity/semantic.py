from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer("all-MiniLM-L6-v2")

def semantic_score(setA, setB):
    """
    Semantic similarity antar dua set teks.
    Output: max cosine similarity (0–1)
    """

    if not setA or not setB:
        return 0.0

    textsA = list(setA)
    textsB = list(setB)

    embA = model.encode(textsA)
    embB = model.encode(textsB)

    sim_matrix = cosine_similarity(embA, embB)

    return float(sim_matrix.max())


def semantic_evidence(featureA, featureB, top_k=3, threshold=0.0):

    if not featureA or not featureB:
        return []

    textsA = list(featureA.keys())
    textsB = list(featureB.keys())

    embA = model.encode(textsA)
    embB = model.encode(textsB)

    sim_matrix = cosine_similarity(embA, embB)

    pairs = []

    for i, a in enumerate(textsA):
        for j, b in enumerate(textsB):

            score = float(sim_matrix[i][j])

            mkA = featureA[a]
            mkB = featureB[b]

            pairs.append({
                "textA": a,
                "textB": b,
                "score": score,
                "mkA": mkA,
                "mkB": mkB
            })

    # sort dari paling mirip
    pairs = sorted(pairs, key=lambda x: x["score"], reverse=True)

    return pairs[:top_k]
