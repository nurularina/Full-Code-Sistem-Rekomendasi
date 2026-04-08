import streamlit as st

from recommender.db import get_connection
from recommender.engine import recommend_courses, calculate_sks_limit
from recommender.llm.explanation import explain_recommendation


st.title("Course Recommendation Chatbot")
st.write("Hybrid Knowledge Graph Based Recommender System")


#SESSION STATE
if "courses" not in st.session_state:
    st.session_state.courses = None

if "messages" not in st.session_state:
    st.session_state.messages = []



# INPUT USER
student_name = st.text_input("Nama Mahasiswa")

semester = st.number_input(
    "Semester Saat Ini",
    min_value=1,
    max_value=14,
    step=1
)

ipk = st.number_input(
    "IPS Terakhir",
    min_value=0.0,
    max_value=4.0,
    step=0.01
)


#BUTTON REKOMENDASI
if st.button("Rekomendasikan Mata Kuliah"):

    conn = get_connection()

    quota = calculate_sks_limit(ipk)

    results = recommend_courses(conn, student_name, semester, ipk)

    total_sks = 0
    course_data = []

    st.subheader("Rekomendasi Mata Kuliah")

    for rec in results:

        total_sks += rec["sks"]

        st.write(f"**{rec['kode']} - {rec['nama']} ({rec['sks']} SKS)**")

        data = {
            "kode": rec["kode"],
            "nama": rec["nama"],
            "sks": rec["sks"],
            "type": rec["type"]
        }

        if rec["type"] == "HYBRID":

            data["score"] = rec["final_score"]
            data["detail"] = rec["detail_score"]

            data["similar_topics"] = rec["evidence"]["similar_topics"]
            data["similar_lo"] = rec["evidence"]["similar_lo"]
            data["shared_so"] = rec["evidence"]["overlap_so"]

            data["prereq_fulfilled"] = rec["fulfilled_prereq_names"]

            data["reason"] = rec["reason"]

        course_data.append(data)

    st.write("Total SKS:", total_sks)
    st.write("Quota SKS:", quota)
    st.write("Sisa SKS:", quota - total_sks)

    st.session_state.courses = course_data


# CHAT HISTORY
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


# CHAT INPUT
if st.session_state.courses:

    prompt = st.chat_input("Tanyakan sesuatu tentang rekomendasi...")

    if prompt:

        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user"):
            st.markdown(prompt)

        user_profile = f"""
        Mahasiswa: {student_name}
        Semester: {semester}
        IPS: {ipk}
        """

        with st.spinner("AI sedang berpikir..."):

            response = explain_recommendation(
                user_profile,
                st.session_state.courses,
                prompt
            )

        with st.chat_message("assistant"):
            st.markdown(response)

        st.session_state.messages.append({
            "role": "assistant",
            "content": response
        })