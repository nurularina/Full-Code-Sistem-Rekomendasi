from recommender.rules import (
    get_mandatory_courses,
    get_taken_courses_by_semester,
    get_failed_prerequisite_courses,
    get_special_sks_courses
)
from collections import Counter

from recommender.hybrid import hybrid_recommend


# ===============================
# Hitung quota SKS berdasarkan IPS
# ===============================
def calculate_sks_limit(ipk):
    if 1.50 <= ipk <= 1.99:
        return 15
    elif 2.00 <= ipk <= 2.49:
        return 18
    elif 2.50 <= ipk <= 2.95:
        return 21
    elif 2.96 <= ipk <= 4.00:
        return 24
    return 0


# ===============================
# MAIN ENGINE (FINAL VERSION)
# ===============================
def recommend_courses(conn, student_id, semester, ipk):

    final_list = []
    total_sks = 0

    # =====================================
    # 1️⃣ Hitung quota SKS
    # =====================================
    sks_quota = calculate_sks_limit(ipk)
    sks_remaining = sks_quota

    # =====================================
    # 2️⃣ Ambil histori MK mahasiswa
    # =====================================
    taken_list = get_taken_courses_by_semester(conn, student_id, semester)

    passed_codes = [
        x["kode"]
        for x in taken_list
        if x["nilai"] >= 2.0
    ]

    taken_codes = [x["kode"] for x in taken_list]

    total_passed_sks = sum(
        x["sks"] for x in taken_list if x["nilai"] >= 2.0
    )

    # =====================================
    # 3️⃣ PRIORITAS 1: SPECIAL (KP/KKN)
    # =====================================
    special_courses = get_special_sks_courses(conn)
    special_codes = {mk["kode"] for mk in special_courses}

    for mk in special_courses:

        if mk["kode"] in taken_codes:
            continue

        req = int(mk["prasyarat"].split(">=")[1])
        mk_sks = mk["sks"] or 0

        if total_passed_sks >= req and semester >= mk["semester"]:
            if mk_sks <= sks_remaining:

                final_list.append({
                    "type": "SPECIAL",
                    "kode": mk["kode"],
                    "nama": mk["nama"],
                    "semester": mk["semester"],
                    "sks": mk_sks,
                    "reason": [
                        "MK prioritas utama (KP/KKN)",
                        f"Syarat minimal {req} SKS terpenuhi",
                        f"Mahasiswa sudah lulus {total_passed_sks} SKS"
                    ]
                })

                sks_remaining -= mk_sks
                total_sks += mk_sks

    # =====================================
    # 4️⃣ PRIORITAS 2: MK WAJIB
    # =====================================
    mandatory_current = get_mandatory_courses(conn, semester)
    mandatory_codes = {mk["kode"] for mk in mandatory_current}

    for mk in mandatory_current:

        if mk["kode"] in taken_codes:
            continue

        mk_sks = mk["sks"] or 0

        if mk_sks <= sks_remaining:

            final_list.append({
                "type": "WAJIB",
                "kode": mk["kode"],
                "nama": mk["nama"],
                "semester": mk["semester"],
                "sks": mk_sks,
                "reason": [
                    "MK wajib semester berjalan",
                    "Harus diambil sesuai kurikulum"
                ]
            })

            sks_remaining -= mk_sks
            total_sks += mk_sks

    # =====================================
    # 5️⃣ PRIORITAS 3: RETAKE
    # =====================================
    failed_retake = get_failed_prerequisite_courses(conn, student_id)

    for mk in failed_retake:

        if mk["kode"] in [c["kode"] for c in final_list]:
            continue

        mk_sks = mk["sks"] or 0

        if mk_sks <= sks_remaining:

            final_list.append({
                "type": "RETAKE",
                "kode": mk["kode"],
                "nama": mk["nama"],
                "semester": mk["semester"],
                "sks": mk_sks,
                "reason": [
                    f"Mengulang karena nilai {mk['nilai']} < 2.0",
                    "MK ini merupakan prasyarat MK lain"
                ]
            })

            sks_remaining -= mk_sks
            total_sks += mk_sks

    # =====================================
    # 6️⃣ PRIORITAS 4: HYBRID
    # =====================================
    if sks_remaining > 0:

        excluded_codes = set(taken_codes)
        excluded_codes.update([c["kode"] for c in final_list])
        excluded_codes.update(special_codes)
        excluded_codes.update(mandatory_codes)

        # ===============================
        # CALL HYBRID
        # ===============================
        hybrid_results = hybrid_recommend(
            conn,
            taken_codes,
            passed_codes,
            semester=semester,
            excluded_codes=excluded_codes,
            top_k=10
        )

        # =====================================
        # 🔎 DETEKSI JALUR DARI HYBRID
        # =====================================
        jalur_scores = Counter()

        for mk in hybrid_results:
            if mk["kategori"] == "Pilihan" and mk["konsentrasi"]:
                jalur_scores[mk["konsentrasi"]] += mk["final_score"]

        dominan = None
        if jalur_scores:
            dominan = jalur_scores.most_common(1)[0][0]

        print("DEBUG DOMINAN (Hybrid Based):", dominan)

        # =====================================
        # APPEND HASIL HYBRID
        # =====================================
        for mk in hybrid_results:

            mk_sks = mk["sks"] or 0

            if mk_sks > sks_remaining:
                continue

            reason_list = mk["reason"][:]

            if semester >= 7 and mk["kategori"] == "Pilihan":

                if mk["konsentrasi"]:
                    reason_list.insert(0, f"MK Pilihan A (Jalur {mk['konsentrasi']})")

                    if dominan and mk["konsentrasi"].lower() == dominan.lower():
                        reason_list.insert(1, "Direkomendasikan karena sesuai jalur dominan berdasarkan similarity")
                    else:
                        reason_list.insert(1, "Direkomendasikan sebagai alternatif jalur")

                else:
                    reason_list.insert(0, "MK Pilihan B (Non-Jalur)")
                    reason_list.insert(1, "Direkomendasikan sebagai pelengkap SKS")

            final_list.append({
                "type": "HYBRID",
                "kode": mk["kode"],
                "nama": mk["nama"],
                "semester": mk["semester"],
                "sks": mk["sks"],
                "kategori": mk["kategori"],
                "konsentrasi": mk["konsentrasi"],
                "final_score": mk["final_score"],
                "detail_score": mk["detail_score"],
                "evidence": mk["evidence"],
                "reason": reason_list,
                "has_prereq": mk["has_prereq"],
                "prereq_fulfilled": mk["prereq_fulfilled"],
                "fulfilled_prereq_names": mk["fulfilled_prereq_names"],
                "missing_prereq_names": mk["missing_prereq_names"]
            })

            sks_remaining -= mk_sks
            total_sks += mk_sks

    # =====================================
    # SUMMARY
    # =====================================
    print("\n============================================================")
    print("SUMMARY SKS")
    print("============================================================")
    print("Total SKS Diambil :", total_sks)
    print("Sisa SKS          :", sks_remaining)
    print("============================================================")

    return final_list