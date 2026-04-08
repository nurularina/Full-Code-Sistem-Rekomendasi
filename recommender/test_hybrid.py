from recommender.db import get_connection
from recommender.hybrid import hybrid_recommend

# ===============================
# CONFIG TEST CASE
# ===============================

STUDENT_NAME = "Selvi Oktaviani"
CURRENT_SEMESTER = 2
TOP_K = 10

# ===============================
# GET TAKEN COURSES FROM DATABASE
# ===============================

def get_taken_courses(conn, student_name):
    """
    Ambil daftar MK yang sudah diambil mahasiswa
    berdasarkan relasi (mhs)-[:MENILAI]->(mk)
    """

    cypher = """
    MATCH (m:Mahasiswa {nama:$name})-[:MENILAI]->(mk:MK)
    RETURN collect(DISTINCT mk.kode) AS taken_list
    """

    data = conn.run(cypher, name=student_name).single()

    return data["taken_list"] if data else []


# ===============================
# MAIN TESTING FUNCTION
# ===============================

def test_hybrid():

    conn = get_connection()

    print("\n" + "="*60)
    print("TESTING HYBRID RECOMMENDER MODULE")
    print("="*60)

    # 1. Ambil MK yang sudah diambil mahasiswa
    print("\n[1] Getting taken courses from database...")
    taken_list = get_taken_courses(conn, STUDENT_NAME)

    print(f"Student: {STUDENT_NAME}")
    print(f"Total MK Taken: {len(taken_list)}")

    if len(taken_list) > 0:
        print("Sample Taken MK:", taken_list[:5])
    else:
        print("WARNING: taken_list kosong!")

    # 2. Jalankan Hybrid Recommendation
    print("\n[2] Running Hybrid Recommendation...\n")

    results = hybrid_recommend(
        conn=conn,
        taken_codes=taken_list,
        passed_codes=taken_list,
        semester=CURRENT_SEMESTER,
        top_k=TOP_K
    )

    # 3. Print Output
    print("\n" + "="*60)
    print(f"TOP {TOP_K} HYBRID RECOMMENDATIONS")
    print("="*60)

    if not results:
        print("Tidak ada rekomendasi yang dihasilkan.")
        return

    for i, rec in enumerate(results, start=1):

        print(f"\n{i}. {rec['kode']} - {rec['nama']}")
        print(f"   Semester    : {rec['semester']}")
        print(f"   Final Score : {rec['final_score']}")

        print("   Detail Score:")
        for k, v in rec["detail_score"].items():
            print(f"     - {k}: {v}")

        if rec["reason"]:
            print("   Reason:")
            for r in rec["reason"]:
                print(f"     • {r}")
        else:
            print("   Reason: -")


    print("\n" + "="*60)
    print("TEST COMPLETE")
    print("="*60)


# ===============================
# RUN TEST
# ===============================

if __name__ == "__main__":
    test_hybrid()