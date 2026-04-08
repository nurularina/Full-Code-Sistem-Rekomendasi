from recommender.similarity.graph_similarity import compute_similarity
from recommender.rules import get_course_category


def hybrid_recommend(conn, taken_codes, passed_codes, semester,
                     excluded_codes=None,
                     top_k=10):

    taken_codes = set(taken_codes)

    if excluded_codes is None:
        excluded_codes = set()
    else:
        excluded_codes = set(excluded_codes)

    results = []

    # 1️⃣ Kandidat semester sekarang & depan
    cypher = """
    MATCH (mk:MK)
    WHERE mk.semester >= $sem AND mk.semester <= $sem+1
    RETURN mk.kode AS kode,
           mk.nama AS nama,
           mk.semester AS semester,
           mk.sks AS sks,
           mk.wajib AS wajib
    """

    candidates = conn.run(cypher, sem=semester).data()

    # 2️⃣ Filter dasar
    filtered_candidates = [
        mk for mk in candidates
        if mk["kode"] not in taken_codes
        and mk["kode"] not in excluded_codes
        and mk.get("wajib") != "true"
    ]

    # 3️⃣ Similarity scoring
    for mk in filtered_candidates:

        sim = compute_similarity(
            conn,
            list(taken_codes),
            list(passed_codes),
            mk["kode"]
        )
        print(f"{mk['nama']} -> Jaccard SO: {sim['detail_score']['so_score']}")

        # skip jika prereq belum terpenuhi
        if sim["has_prereq"] and not sim["prereq_fulfilled"]:
            continue

        tipe, konsentrasi = get_course_category(conn, mk["kode"])

        reason_list = sim["reason"][:]  # FIXED

        results.append({
            "kode": mk["kode"],
            "nama": mk["nama"],
            "semester": mk["semester"],
            "sks": mk["sks"],
            "kategori": tipe,
            "konsentrasi": konsentrasi,
            "final_score": sim["final_score"],
            "detail_score": sim["detail_score"],
            "evidence": sim["evidence"],
            "reason": reason_list,
            "has_prereq": sim["has_prereq"],
            "prereq_fulfilled": sim["prereq_fulfilled"],
            "fulfilled_prereq_names": sim["fulfilled_prereq_names"],
            "missing_prereq_names": sim["missing_prereq_names"]
        })

    # 4️⃣ Ranking
    results = sorted(
        results,
        key=lambda x: (
            x["semester"] != semester,
            -x["final_score"]
        )
    )

    return results[:top_k]