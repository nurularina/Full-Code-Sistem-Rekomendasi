from .groq_client import GroqClient

client = GroqClient()


def format_course_data(recommendations):

    c = recommendations[0]

    # HANDLE NESTED LIST
    if isinstance(c, list):
        c = c[0]

    return f"""
Nama: {c['nama']}
Kode: {c['kode']}
SKS: {c['sks']}

Final Score: {c.get('score',0):.3f}
LO Score: {c.get('detail',{}).get('lo_score',0):.3f}
SO Score: {c.get('detail',{}).get('so_score',0):.3f}

Prasyarat: {", ".join(c.get("prereq_fulfilled", [])) if c.get("prereq_fulfilled") else "Tidak ada data"}
"""


def explain_recommendation(user_profile, courses, question):

    course_text = format_course_data(courses)

    prompt = f"""
Anda adalah sistem penjelas rekomendasi mata kuliah.

PERAN:
Anda hanya menjelaskan alasan berdasarkan hasil sistem.
Anda bukan pemberi rekomendasi baru.

DATA:
{course_text}

PERTANYAAN:
{question}

INSTRUKSI:
- Jawab hanya berdasarkan data
- Fokus pada mata kuliah di atas saja
- Maksimal 2 kalimat
- Jangan membahas mata kuliah lain
- Jangan menambahkan rekomendasi baru
- Jangan membuat analisis panjang

Jika data tidak tersedia, katakan dengan jelas.

Jawaban:
"""

    result = client.generate(prompt)

    # 🔥 clean output
    if "Q:" in result or "A:" in result:
        result = result.split("Q:")[0]

    return result.strip()