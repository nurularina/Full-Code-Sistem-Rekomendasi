import streamlit as st
import pandas as pd

from recommender.db import get_connection
from recommender.engine import recommend_courses, calculate_sks_limit
from recommender.llm.explanation import explain_recommendation


# ===============================
# PAGE CONFIG
# ===============================

st.set_page_config(
    page_title="AI Academic Advisor",
    layout="wide"
)

st.title("🎓 AI Academic Advisor")
st.caption("Hybrid Knowledge Graph Course Recommender System")


# ===============================
# SIDEBAR (USER PROFILE)
# ===============================

with st.sidebar:

    st.header("👤 Student Profile")

    student_name = st.text_input("Name")

    semester = st.number_input(
        "Current Semester",
        min_value=1,
        max_value=14
    )

    ipk = st.number_input(
        "Last GPA",
        min_value=0.0,
        max_value=4.0,
        step=0.01
    )

    generate = st.button("🚀 Generate Recommendation")


# ===============================
# SESSION STATE
# ===============================

if "courses" not in st.session_state:
    st.session_state.courses = None

if "messages" not in st.session_state:
    st.session_state.messages = []


# ===============================
# RECOMMENDATION ENGINE
# ===============================

if generate:

    conn = get_connection()

    quota = calculate_sks_limit(ipk)

    results = recommend_courses(conn, student_name, semester, ipk)

    course_data = []

    st.session_state.courses = results

    st.success("Recommendation generated")


# ===============================
# MAIN LAYOUT
# ===============================

col1, col2 = st.columns([2,1])


# ===============================
# COURSE RECOMMENDATION PANEL
# ===============================

with col1:

    st.subheader("📚 Recommended Courses")

    if st.session_state.courses:

        for rec in st.session_state.courses:

            with st.container():

                st.markdown(f"""
                ### {rec['kode']} — {rec['nama']}
                SKS: **{rec['sks']}**
                """)

                if rec["type"] == "HYBRID":

                    score = rec["final_score"]

                    st.progress(score)

                    detail = rec["detail_score"]

                    df = pd.DataFrame({
                        "Score": detail
                    })

                    st.bar_chart(df)

                st.divider()


# ===============================
# CHATBOT PANEL
# ===============================

with col2:

    st.subheader("💬 AI Advisor")

    for msg in st.session_state.messages:

        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if st.session_state.courses:

        prompt = st.chat_input("Ask about the recommendation...")

        if prompt:

            st.session_state.messages.append({
                "role": "user",
                "content": prompt
            })

            with st.chat_message("user"):
                st.markdown(prompt)

            profile = f"""
            Student: {student_name}
            Semester: {semester}
            GPA: {ipk}
            """

            with st.spinner("AI thinking..."):

                response = explain_recommendation(
                    profile + "\nQuestion: " + prompt,
                    st.session_state.courses
                )

            with st.chat_message("assistant"):
                st.markdown(response)

            st.session_state.messages.append({
                "role": "assistant",
                "content": response
            })