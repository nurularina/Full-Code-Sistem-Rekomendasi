# rules.py
# ============================================
# Academic Rules Module (Neo4j Query Functions)
# ============================================

# Modul ini berisi semua aturan akademik:
# - MK wajib semester berjalan
# - MK yang gagal (nilai < 2)
# - MK yang sudah diambil mahasiswa
# - MK gagal yang menjadi prasyarat MK lain


# ======================================================
# 1. Ambil histori MK mahasiswa sampai semester tertentu
# ======================================================

def get_taken_courses_by_semester(conn, student_id, current_semester):
    """
    Mengambil semua MK yang pernah diambil mahasiswa
    sampai semester sebelum semester berjalan.
    """

    cypher = """
    MATCH (m:Mahasiswa {nama:$student})-[r:MENILAI]->(mk:MK)
    WHERE mk.semester < $current_semester

    RETURN mk.kode AS kode,
           mk.nama AS nama,
           mk.semester AS semester,
           mk.sks AS sks,
           r.nilai AS nilai
    ORDER BY mk.semester
    """

    return conn.run(
        cypher,
        student=student_id,
        current_semester=current_semester
    ).data()


# ==========================================
# 2. Ambil semua MK wajib semester tertentu
# ==========================================

def get_mandatory_courses(conn, semester):
    """
    Mengambil MK wajib pada semester tertentu.
    """

    cypher = """
    MATCH (mk:MK)
    WHERE mk.semester = $semester
      AND mk.wajib = "true"

    RETURN mk.kode AS kode,
           mk.nama AS nama,
           mk.semester AS semester,
           mk.sks AS sks
    ORDER BY mk.kode
    """

    return conn.run(cypher, semester=semester).data()


# ==========================================
# 3. Ambil semua MK yang gagal (nilai < 2)
# ==========================================

def get_failed_courses(conn, student_id):
    """
    Mengambil semua MK dengan nilai < 2.0
    (harus retake).
    """

    cypher = """
    MATCH (m:Mahasiswa {nama:$student})-[r:MENILAI]->(mk:MK)
    WHERE r.nilai < 2.0

    RETURN mk.kode AS kode,
           mk.nama AS nama,
           mk.semester AS semester,
           mk.sks AS sks,
           r.nilai AS nilai
    ORDER BY mk.semester
    """

    return conn.run(cypher, student=student_id).data()


# ============================================================
# 4. MK gagal yang menjadi prasyarat MK lain (priority retake)
# ============================================================

def get_failed_prerequisite_courses(conn, student_id):
    """
    Mengambil MK gagal yang menjadi prasyarat MK lain.
    Artinya: MK ini harus diprioritaskan untuk retake.
    """

    cypher = """
    MATCH (m:Mahasiswa {nama:$student})-[r:MENILAI]->(mk:MK)
    WHERE r.nilai < 2.0

    MATCH (mk)<-[:HAS_PREREQUISITE]-(next:MK)

    RETURN mk.kode AS kode,
           mk.nama AS nama,
           mk.semester AS semester,
           mk.sks AS sks,
           r.nilai AS nilai,
           collect(next.kode) AS unlocks
    """

    return conn.run(cypher, student=student_id).data()


# ==============================================
# 5. Ambil daftar kode MK yang sudah lulus
# ==============================================

def get_passed_courses(conn, student_id, current_semester):
    """
    Mengambil MK yang sudah lulus (nilai >= 2.0).
    Dipakai untuk hybrid similarity.
    """

    history = get_taken_courses_by_semester(conn, student_id, current_semester)

    passed = [
        mk["kode"]
        for mk in history
        if mk["nilai"] >= 2.0
    ]

    return passed


# ==============================================
# 6. Utility: cek apakah MK sudah pernah diambil
# ==============================================

def is_course_taken(conn, student_id, kode_mk):
    """
    Mengecek apakah mahasiswa sudah pernah mengambil MK tertentu.
    """

    cypher = """
    MATCH (m:Mahasiswa {nama:$student})-[r:MENILAI]->(mk:MK {kode:$kode})
    RETURN count(r) > 0 AS taken
    """

    result = conn.run(
        cypher,
        student=student_id,
        kode=kode_mk
    ).single()

    return result["taken"]

def get_total_passed_sks(conn, student_id):

    cypher = """
    MATCH (m:Mahasiswa {nama:$student})-[r:MENILAI]->(mk:MK)
    WHERE r.nilai >= 2.0
    RETURN sum(mk.sks) AS total_sks
    """

    result = conn.run(cypher, student=student_id).single()

    return result["total_sks"] or 0

def check_special_course_requirement(kode, semester, total_sks):

    if kode == "UNU222001":
        return semester >= 7 and total_sks >= 100

    if kode == "TKU213142":
        return semester >= 5 and total_sks >= 80

    return True

def get_special_sks_courses(conn):
    cypher = """
    MATCH (mk:MK)
    WHERE mk.prasyarat CONTAINS "Jumlah SKS"
    RETURN mk.kode AS kode,
           mk.nama AS nama,
           mk.semester AS semester,
           mk.sks AS sks,
           mk.prasyarat AS prasyarat
    """
    return conn.run(cypher).data()

def get_course_category(conn, kode):

    cypher = """
    MATCH (mk:MK {kode:$kode})
    RETURN mk.tipe AS tipe,
           mk.jalur AS jalur
    """

    result = conn.run(cypher, kode=kode).single()

    if not result:
        return None, None

    return result["tipe"], result["jalur"]

def get_high_performance_courses(conn, student_id):

    cypher = """
    MATCH (m:Mahasiswa {nama:$id})-[r:MENILAI]->(mk:MK)
    WHERE r.nilai >= 3
    RETURN mk.kode AS kode,
           mk.nama AS nama,
           r.nilai AS nilai,
           mk.semester AS semester
    ORDER BY r.nilai DESC
    """

    return conn.run(cypher, id=student_id).data()


