from recommender.db import get_connection
from recommender.engine import recommend_courses, calculate_sks_limit
from recommender.llm.explanation import explain_recommendation


# =============================
# 🔍 MATCH COURSE DARI PERTANYAAN
# =============================
def find_course_by_question(course_data, question):
    q = question.lower()

    best_match = None
    max_score = 0

    for c in course_data:
        name_words = c["nama"].lower().split()

        score = sum(1 for w in name_words if w in q)

        if score > max_score:
            max_score = score
            best_match = c

    return best_match if max_score > 0 else None


# =============================
# 🤖 CHATBOT SESSION
# =============================
def chatbot_session():

    print("\n===================================")
    print("CHATBOT REKOMENDASI MATA KULIAH")
    print("===================================\n")

    student_name = input("Nama Mahasiswa : ")
    semester = int(input("Semester Saat Ini : "))
    ipk = float(input("IPS Terakhir : "))

    conn = get_connection()
    quota = calculate_sks_limit(ipk)

    print("\nMenghitung rekomendasi...\n")

    results = recommend_courses(conn, student_name, semester, ipk)

    course_data = []
    total_sks = 0

    # =============================
    # PREPARE DATA
    # =============================
    for rec in results:

        total_sks += rec["sks"]

        data = {
            "kode": rec["kode"],
            "nama": rec["nama"],
            "sks": rec["sks"],
            "type": rec["type"]
        }

        if rec["type"] == "HYBRID":
            data["score"] = rec["final_score"]
            data["detail"] = rec["detail_score"]
            data["prereq_fulfilled"] = rec["fulfilled_prereq_names"]

        course_data.append(data)

    # =============================
    # DISPLAY RECOMMENDATION
    # =============================
    print("\n===== REKOMENDASI MATA KULIAH =====\n")

    for rec in results:
        print(f"{rec['kode']} - {rec['nama']} ({rec['sks']} SKS)")

    print("\nTotal SKS :", total_sks)
    print("Quota SKS :", quota)
    print(f"Sisa SKS : {quota - total_sks}")

    # =============================
    # CHAT LOOP
    # =============================
    user_profile = f"""
Mahasiswa: {student_name}
Semester: {semester}
IPS: {ipk}
"""

    print("\nSilakan tanyakan terkait rekomendasi (ketik 'exit' untuk keluar)\n")

    while True:

        question = input("Anda: ")

        if question.lower() == "exit":
            break

        # 🔥 MATCH COURSE
        selected_course = find_course_by_question(course_data, question)

        # ❌ TIDAK ADA FALLBACK LAGI
        if not selected_course:
            print("\nChatbot:")
            print("Mata kuliah yang Anda maksud tidak ditemukan dalam rekomendasi.")
            print("\n-----------------------------------\n")
            continue

        context_courses = [selected_course]

        print(f"\n[DEBUG] Context digunakan: {context_courses[0]['nama']}\n")

        explanation = explain_recommendation(
            user_profile,
            context_courses,
            question[:200]
        )

        print("\nChatbot:")
        print(explanation)
        print("\n-----------------------------------\n")