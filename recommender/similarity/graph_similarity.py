from recommender.similarity.scoring import jaccard_score, WEIGHTS
from recommender.similarity.semantic import semantic_score
from recommender.similarity.semantic import semantic_score, semantic_evidence


# ================================
# Ambil fitur node dari sebuah MK
# ================================
def get_course_features(conn, kode):

    cypher = """
    MATCH (mk:MK {kode:$kode})

    OPTIONAL MATCH (t:topic)-[:PURSUED_IN]->(mk)
    OPTIONAL MATCH (lo:LO)-[:PURSUED_IN]->(mk)
    OPTIONAL MATCH (so:SO)-[:PURSUED_IN]->(mk)
    OPTIONAL MATCH (lg:LG)-[:PURSUED_IN]->(mk)

    OPTIONAL MATCH (pre:MK)<-[:HAS_PREREQUISITE]-(mk)

    RETURN
    collect(DISTINCT {text:t.deskripsi, mk:mk.nama}) AS topics,
    collect(DISTINCT {text:lo.deskripsi, mk:mk.nama}) AS lo,
    collect(DISTINCT {text:so.deskripsi, mk:mk.nama}) AS so,
    collect(DISTINCT {text:lg.deskripsi, mk:mk.nama}) AS lg,
    collect(DISTINCT pre.kode) AS prereq
    """

    data = conn.run(cypher, kode=kode).single()

    return {
        "topics": {x["text"]: x["mk"] for x in data["topics"] if x["text"]},
        "lo": {x["text"]: x["mk"] for x in data["lo"] if x["text"]},
        "so": {x["text"]: x["mk"] for x in data["so"] if x["text"]},
        "lg": {x["text"]: x["mk"] for x in data["lg"] if x["text"]},
        "prereq": set(data["prereq"]) if data["prereq"] else set()
    }


# ==========================================
# Gabungkan semua fitur MK yang sudah diambil
# ==========================================
def aggregate_student_features(conn, taken_list):

    all_topics, all_lo, all_so, all_lg = {}, {}, {}, {}

    for kode in taken_list:

        f = get_course_features(conn, kode)

        all_topics.update(f["topics"])
        all_lo.update(f["lo"])
        all_so.update(f["so"])
        all_lg.update(f["lg"])

    return {
        "topics": all_topics,
        "lo": all_lo,
        "so": all_so,
        "lg": all_lg,
        "mk": set(taken_list)
    }

# ==========================================
# Hybrid Similarity: Semantic + Jaccard
# ==========================================
def compute_similarity(conn, taken_list, passed_list, target_kode):

    target = get_course_features(conn, target_kode)
    student = aggregate_student_features(conn, taken_list)

    # ---------------------------
    # Semantic Similarity (Topic, LO, LG)
    # ---------------------------
    topic_score = semantic_score(
        student["topics"].keys(),
        target["topics"].keys()
    )
    lo_score = semantic_score(
        student["lo"].keys(),
        target["lo"].keys()
    )

    lg_score = semantic_score(
        student["lg"].keys(),
        target["lg"].keys()
    )

    # ---------------------------
    # Exact Overlap (SO pakai Jaccard)
    # ---------------------------
    so_score = jaccard_score(
        set(student["so"].keys()),
        set(target["so"].keys())
    )

    # ---------------------------
    # Prerequisite Check
    # ---------------------------
    all_prereq_codes = target["prereq"]

    passed_codes = set(passed_list)
    fulfilled_codes = passed_codes.intersection(all_prereq_codes)
    missing_codes = all_prereq_codes - fulfilled_codes

    fulfilled_names = []
    missing_names = []

    if not all_prereq_codes:
        prereq_score = 0.0
        prereq_fulfilled = False
    else:
        total = len(all_prereq_codes)
        prereq_score = len(fulfilled_codes) / total
        prereq_fulfilled = (len(missing_codes) == 0)

    # Ambil nama MK yang terpenuhi
    if fulfilled_codes:
        rows = conn.run("""
            MATCH (mk:MK)
            WHERE mk.kode IN $codes
            RETURN mk.nama AS nama
        """, codes=list(fulfilled_codes)).data()

        fulfilled_names = [r["nama"] for r in rows]

    # Ambil nama MK yang belum terpenuhi
    if missing_codes:
        rows = conn.run("""
            MATCH (mk:MK)
            WHERE mk.kode IN $codes
            RETURN mk.nama AS nama
        """, codes=list(missing_codes)).data()

        missing_names = [r["nama"] for r in rows]

    # ---------------------------
    # Evidence untuk Explainability
    # ---------------------------
    similar_topics = semantic_evidence(
        student["topics"],
        target["topics"]
    )

    similar_lo = semantic_evidence(
        student["lo"],
        target["lo"]
    )

    similar_lg = semantic_evidence(
        student["lg"],
        target["lg"]
    )

    overlap_so = list(
        set(student["so"]).intersection(target["so"])
    )

    # batasi agar tidak terlalu panjang untuk LLM
    similar_topics = similar_topics[:5]
    similar_lo = similar_lo[:5]
    overlap_so = overlap_so[:5]

    # ---------------------------
    # Final Weighted Score
    # ---------------------------
    final_score = (
        WEIGHTS["topic"] * topic_score +
        WEIGHTS["lo"]    * lo_score +
        WEIGHTS["so"]    * so_score +
        WEIGHTS["lg"]    * lg_score +
        WEIGHTS["prereq"]* prereq_score
    )

    # ---------------------------
    # Reason Explanation
    # ---------------------------
    reason = []

    if topic_score > 0.6:
        reason.append("Topic memiliki kemiripan makna (semantic)")

    if lo_score > 0.6:
        reason.append("Learning Outcome relevan secara semantic")

    if lg_score > 0.6:
        reason.append("Learning Goal selaras dengan histori mahasiswa")

    if so_score > 0:
        reason.append("Student Outcome overlap secara exact")

    if prereq_fulfilled:
        reason.append("Seluruh prasyarat sudah terpenuhi")
    elif prereq_score > 0:
        reason.append("Sebagian prasyarat sudah ditempuh")

    return {
        "final_score": round(final_score, 3),

        "detail_score": {
            "topic_score": round(topic_score, 3),
            "lo_score": round(lo_score, 3),
            "so_score": round(so_score, 3),
            "lg_score": round(lg_score, 3),
            "prereq_score": round(prereq_score, 3)
        },
        "has_prereq": bool(target["prereq"]),
        "prereq_fulfilled": prereq_fulfilled,
        "fulfilled_prereq_names": fulfilled_names,
        "missing_prereq_names": missing_names,
        "evidence": {
            "similar_topics": similar_topics,
            "similar_lo": similar_lo,
            "similar_lg": similar_lg,
            "overlap_so": overlap_so
        },
        "reason": reason
    }

