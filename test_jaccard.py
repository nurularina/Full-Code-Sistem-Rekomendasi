import pandas as pd

from recommender.db import get_connection
from recommender.similarity.graph_similarity import compute_similarity, get_course_features, aggregate_student_features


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
# (sementara manual)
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
# AMBIL MK KANDIDAT (SEMESTER SEKARANG & DEPAN)
# ===============================
q_mk = """
MATCH (mk:MK)
WHERE mk.semester >= $sem AND mk.semester <= $sem + 1
RETURN mk.kode AS kode, mk.nama AS nama, mk.semester AS semester
"""

candidates = conn.run(q_mk, sem=semester).data()

# ===============================
# FILTER: HINDARI MK YANG SUDAH DIAMBIL
# ===============================
candidates = [
    mk for mk in candidates
    if mk["kode"] not in taken_codes
]

# ===============================
# HITUNG JACCARD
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
        "jaccard_so": sim["detail_score"]["so_score"]
    })

# ===============================
# TAMPILKAN TABEL
# ===============================
df = pd.DataFrame(rows)

# (opsional) urutkan dari yang tertinggi
df = df.sort_values(by="jaccard_so", ascending=False)

print(f"\n=== JACCARD UNTUK MAHASISWA: {student_name} ===")
print(df)

# ===============================
# VALIDASI PERHITUNGAN JACCARD (1 CONTOH)
# ===============================

print("\n=== VALIDASI PERHITUNGAN JACCARD ===")

# pilih 1 MK dengan skor tertinggi (biar menarik)
if not df.empty:
    target_example = df.iloc[0]["kode"]
else:
    print("Tidak ada kandidat MK untuk divalidasi.")
    exit()

# ambil fitur mahasiswa & target
student_feat = aggregate_student_features(conn, taken_codes)
target_feat = get_course_features(conn, target_example)

# ambil SO
student_so = set(student_feat["so"].keys())
target_so = set(target_feat["so"].keys())

# hitung intersection & union
intersection = student_so.intersection(target_so)
union = student_so.union(target_so)

# tampilkan detail
print(f"\nMK Target: {target_example}")

print("\nSO Mahasiswa:")
print(student_so)

print("\nSO MK Kandidat:")
print(target_so)

print("\nIntersection:")
print(intersection)
print("Jumlah:", len(intersection))

print("\nUnion:")
print(union)
print("Jumlah:", len(union))

# hitung manual
if len(union) > 0:
    jaccard_manual = len(intersection) / len(union)
else:
    jaccard_manual = 0.0

print(f"\nJaccard Manual: {jaccard_manual:.3f}")