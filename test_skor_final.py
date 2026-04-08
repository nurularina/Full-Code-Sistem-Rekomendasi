import pandas as pd

from recommender.db import get_connection
from recommender.similarity.graph_similarity import compute_similarity

# ===============================
# KONEKSI
# ===============================
conn = get_connection()

# ===============================
# INPUT
# ===============================
student_name = "Nadia Ayu"
semester = 3

# ===============================
# AMBIL MK YANG SUDAH DIAMBIL
# ===============================
q_taken = """
MATCH (m:Mahasiswa {nama:$nama})-[r:MENILAI]->(mk:MK)
RETURN mk.kode AS kode, r.nilai AS nilai
"""

taken_data = conn.run(q_taken, nama=student_name).data()

taken_codes = [x["kode"] for x in taken_data]
passed_codes = [x["kode"] for x in taken_data if x["nilai"] >= 2.0]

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
# HITUNG HYBRID SCORE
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
        "Kode MK": mk["kode"],
        "Nama MK": mk["nama"],
        "Semester": mk["semester"],

        # DETAIL SCORE
        "Topic": sim["detail_score"]["topic_score"],
        "LO": sim["detail_score"]["lo_score"],
        "LG": sim["detail_score"]["lg_score"],
        "SO": sim["detail_score"]["so_score"],
        "Prereq": sim["detail_score"]["prereq_score"],

        # FINAL SCORE
        "Final Score": sim["final_score"]
    })

# ===============================
# DATAFRAME
# ===============================
df = pd.DataFrame(rows)

# sorting berdasarkan hybrid score
df = df.sort_values(by="Final Score", ascending=False)

# pembulatan
df = df.round(3)

# ===============================
# OUTPUT
# ===============================
print(f"\n=== HYBRID RECOMMENDATION (FINAL SCORE) ===")
print(df.head(10))


# DETAIL 
print("\n=== DETAIL PERHITUNGAN (TOP 3) ===")

top_n = 7

for i in range(min(top_n, len(df))):

    row = df.iloc[i]

    print("\n----------------------------------------")
    print(f"{row['Kode MK']} - {row['Nama MK']}")
    print("----------------------------------------")
    print(f"Topic   : {row['Topic']}")
    print(f"LO      : {row['LO']}")
    print(f"LG      : {row['LG']}")
    print(f"SO      : {row['SO']}")
    print(f"Prereq  : {row['Prereq']}")
    print(f"Final   : {row['Final Score']}")