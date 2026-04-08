from recommender.db import get_connection
from recommender.engine import recommend_courses, calculate_sks_limit


def run_scenario(title, student_name, semester, ipk):

    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

    conn = get_connection()

    quota = calculate_sks_limit(ipk)

    print(f"\nMahasiswa : {student_name}")
    print(f"Semester  : {semester}")
    print(f"IPS       : {ipk}")
    print(f"Quota SKS : {quota}")

    results = recommend_courses(conn, student_name, semester, ipk)

    total_sks = 0

    for rec in results:

        total_sks += rec["sks"]

        print(f"\n[{rec['type']}] {rec['kode']} - {rec['nama']} (Sem {rec['semester']})")
        print(f"   SKS        : {rec['sks']}")

        if rec["type"] == "HYBRID":
            print(f"   Final Score: {rec['final_score']:.3f}")

            detail = rec["detail_score"]

            print("   Breakdown Score:")
            print(f"     - Topic (semantic) : {detail['topic_score']:.3f}")
            print(f"     - LO    (semantic) : {detail['lo_score']:.3f}")
            print(f"     - SO    (jaccard)  : {detail['so_score']:.3f}")
            print(f"     - LG    (semantic) : {detail['lg_score']:.3f}")
            print(f"     - Prereq Score     : {detail['prereq_score']:.3f}")

            # ===============================
            # DETAIL PRASYARAT
            # ===============================

            if rec["has_prereq"]:

                if rec["fulfilled_prereq_names"]:
                    print("   Prasyarat terpenuhi:")
                    for mk in rec["fulfilled_prereq_names"]:
                        print(f"     - {mk}")

                if rec["missing_prereq_names"]:
                    print("   Prasyarat belum terpenuhi:")
                    for mk in rec["missing_prereq_names"]:
                        print(f"     - {mk}")

        print("   Alasan:")
        for r in rec["reason"]:
            print(f"     • {r}")

        print("-" * 55)

    print("\n" + "=" * 60)
    print("SUMMARY SKS")
    print("=" * 60)
    print(f"Total SKS Diambil : {total_sks}")
    print(f"Sisa SKS          : {quota - total_sks}")
    print("=" * 60)


if __name__ == "__main__":
    run_scenario(
        "Scenario 1 - Semester Normal",
        "Putri Rianti",
        8,
        1.75
    )

