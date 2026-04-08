import pandas as pd

from recommender.db import get_connection
from recommender.similarity.graph_similarity import (
    compute_similarity,
    get_course_features,
    aggregate_student_features
)

from recommender.similarity.semantic import semantic_score

# ===============================
# FUNGSI: BEST PAIR
# ===============================
def get_best_pair(student_list, target_list):
    max_score = 0
    best_pair = ("-", "-")

    for a in student_list:
        for b in target_list:
            score = semantic_score([a], [b])

            if score > max_score:
                max_score = score
                best_pair = (a, b)

    return best_pair


# ===============================
# KONEKSI
# ===============================
conn = get_connection()

# ===============================
# PILIH MAHASISWA
# ===============================
student_name = "Nadia Ayu"

# ===============================
# TENTUKAN SEMESTER SAAT INI
# ===============================
semester = 3

# ===============================
# AMBIL MK YANG SUDAH DIAMBIL
# ===============================
q_taken = """
MATCH (m:Mahasiswa {nama:$nama})-[r:MENILAI]->(mk:MK)
RETURN mk.kode AS kode
"""

taken_data = conn.run(q_taken, nama=student_name).data()
taken_codes = [x["kode"] for x in taken_data]

# ===============================
# AMBIL MK YANG LULUS
# ===============================
q_passed = """
MATCH (m:Mahasiswa {nama:$nama})-[r:MENILAI]->(mk:MK)
WHERE r.nilai >= 2.0
RETURN mk.kode AS kode
"""

passed_data = conn.run(q_passed, nama=student_name).data()
passed_codes = [x["kode"] for x in passed_data]

# ===============================
# AMBIL MK KANDIDAT
# ===============================
q_mk = """
MATCH (mk:MK)
WHERE mk.semester >= $sem AND mk.semester <= $sem + 1
RETURN mk.kode AS kode, mk.nama AS nama, mk.semester AS semester
"""

candidates = conn.run(q_mk, sem=semester).data()

# filter MK yang sudah diambil
candidates = [
    mk for mk in candidates
    if mk["kode"] not in taken_codes
]

# ===============================
# HITUNG SEMANTIC (TABEL)
# ===============================
rows = []

for mk in candidates:

    sim = compute_similarity(
        conn,
        taken_codes,
        passed_codes,
        mk["kode"]
    )

    rows.append({
        "kode": mk["kode"],
        "nama": mk["nama"],
        "semester": mk["semester"],
        "topic_score": sim["detail_score"]["topic_score"],
        "lo_score": sim["detail_score"]["lo_score"],
        "lg_score": sim["detail_score"]["lg_score"]
    })

df = pd.DataFrame(rows)

# rata-rata semantic
df["semantic_avg"] = (
    df["topic_score"] +
    df["lo_score"] +
    df["lg_score"]
) / 3

# sorting
df = df.sort_values(by="semantic_avg", ascending=False)

# rename kolom
df = df.rename(columns={
    "kode": "Kode MK",
    "nama": "Nama MK",
    "semester": "Semester",
    "topic_score": "Topic",
    "lo_score": "LO",
    "lg_score": "LG",
    "semantic_avg": "Rata-rata Semantic"
})

df = df.round(3)

print(f"\n=== SEMANTIC SIMILARITY UNTUK MAHASISWA: {student_name} ===")
print(df.head(10))


# =========================================================
# PEMBUKTIAN SEMANTIC (BEST PAIR)
# =========================================================
print("\n=== PEMBUKTIAN SEMANTIC (BEST PAIR) ===")

if df.empty:
    print("Tidak ada kandidat MK.")
    exit()

# ambil top 1 dari tabel
target_example = df.iloc[1]["Kode MK"]
print(f"\nMK Target: {target_example}")

# ambil hasil similarity langsung (INI KUNCI)
sim = compute_similarity(
    conn,
    taken_codes,
    passed_codes,
    target_example
)

evidence = sim["evidence"]

# ambil best pair (ranking pertama)
best_topic = evidence["similar_topics"][0] if evidence["similar_topics"] else ("-", "-", 0)
best_lo = evidence["similar_lo"][0] if evidence["similar_lo"] else ("-", "-", 0)
best_lg = evidence["similar_lg"][0] if evidence["similar_lg"] else ("-", "-", 0)

# ambil nilai dari tabel
row = df[df["Kode MK"] == target_example].iloc[0]

print("\n=== HASIL EXPLAINABILITY ===")

# ===============================
# TOPIC
# ===============================
print("\n[TOPIC]")
if best_topic:
    print("Topic Mahasiswa:")
    print(f"- {best_topic['textA']}")
    print(f"  (dari MK: {best_topic['mkA']})")

    print("\nTopic MK Kandidat:")
    print(f"- {best_topic['textB']}")
    print(f"  (dari MK: {best_topic['mkB']})")

    print(f"\nLocal Similarity : {best_topic['score']:.3f}")
else:
    print("-")

print(f"Score            : {row['Topic']}")


# ===============================
# LO
# ===============================
print("\n[LO]")
if best_lo:
    print("LO Mahasiswa:")
    print(f"- {best_lo['textA']}")
    print(f"  (dari MK: {best_lo['mkA']})")

    print("\nLO MK Kandidat:")
    print(f"- {best_lo['textB']}")
    print(f"  (dari MK: {best_lo['mkB']})")

    print(f"\nLocal Similarity : {best_lo['score']:.3f}")
else:
    print("-")

print(f"Score            : {row['LO']}")


# ===============================
# LG
# ===============================
print("\n[LG]")
if best_lg:
    print("LG Mahasiswa:")
    print(f"- {best_lg['textA']}")
    print(f"  (dari MK: {best_lg['mkA']})")

    print("\nLG MK Kandidat:")
    print(f"- {best_lg['textB']}")
    print(f"  (dari MK: {best_lg['mkB']})")

    print(f"\nLocal Similarity : {best_lg['score']:.3f}")
else:
    print("-")

print(f"Score            : {row['LG']}")