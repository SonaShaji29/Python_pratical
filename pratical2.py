
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import sqlite3
import os

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Student Performance Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Student Performance Analysis Dashboard")

DB_NAME = "student_performnance.db"

# ==========================================
# 2. DATABASE CONNECTION
# ==========================================

def get_connection():
    return sqlite3.connect(DB_NAME)


# ==========================================
# 3. CREATE STUDENT TABLE
# ==========================================

def create_table():

    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INTEGER PRIMARY KEY AUTOINCREMENT,
            gender TEXT,
            age INTEGER,
            hours_studied REAL,
            attendance REAL,
            exam_score REAL,
            parental_involvement TEXT,
            access_to_resources TEXT,
            motivation_level TEXT,
            study_efficiency REAL,
            performance_category TEXT
        )
    """)

    conn.commit()
    conn.close()


create_table()


# ==========================================
# 4. LOAD DATASET
# ==========================================


def load_dataset():

    # Load the Excel dataset directly
    df = pd.read_excel("StudentPerformanceFactors.xlsx")

    # Handle missing values
    for col in df.columns:

        if df[col].isnull().any():

            if pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].median())

            else:
                mode_value = df[col].mode()

                if not mode_value.empty:
                    df[col] = df[col].fillna(mode_value[0])
                else:
                    df[col] = df[col].fillna("Unknown")

    # Create Study Efficiency
    df["Study_Efficiency"] = np.where(
        df["Hours_Studied"] > 0,
        df["Exam_Score"] / df["Hours_Studied"],
        0
    )

    # Create Performance Category
    df["Performance_Category"] = np.where(
        df["Exam_Score"] >= 80,
        "Excellent",
        np.where(
            df["Exam_Score"] >= 60,
            "Good",
            "Needs Improvement"
        )
    )

    return df


# ==========================================
# 5. INSERT INITIAL DATA INTO SQLITE
# ==========================================

def insert_initial_records():

    conn = get_connection()

    count = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    if count == 0:

        df = load_dataset()

        records = []

        for _, row in df.iterrows():

            age = row["Age"] if "Age" in df.columns else None

            if pd.isna(age):
                age = None

            records.append((
                str(row["Gender"]),
                int(age) if age is not None else None,
                float(row["Hours_Studied"]),
                float(row["Attendance"]),
                float(row["Exam_Score"]),
                str(row["Parental_Involvement"]),
                str(row["Access_to_Resources"]),
                str(row["Motivation_Level"]),
                float(row["Study_Efficiency"]),
                str(row["Performance_Category"])
            ))

        conn.executemany("""
            INSERT INTO students (
                gender,
                age,
                hours_studied,
                attendance,
                exam_score,
                parental_involvement,
                access_to_resources,
                motivation_level,
                study_efficiency,
                performance_category
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, records)

        conn.commit()

    conn.close()


insert_initial_records()


# ==========================================
# 6. READ STUDENT RECORDS
# ==========================================

def read_students():

    conn = get_connection()

    df = pd.read_sql_query(
        "SELECT * FROM students",
        conn
    )

    conn.close()

    return df


# ==========================================
# 7. SIDEBAR MENU
# ==========================================

st.sidebar.title("Student Management")

menu = st.sidebar.selectbox(
    "Select Operation",
    [
        "Dashboard",
        "Create Student",
        "Read Students",
        "Update Student",
        "Delete Student",
        "Search Student"
    ]
)


# ==========================================
# 8. DASHBOARD
# ==========================================

if menu == "Dashboard":

    st.header("Overall Student Statistics")

    df = read_students()

    if not df.empty:

        # Interactive filters

        st.sidebar.subheader("Student Filters")

        gender = st.sidebar.multiselect(
            "Gender",
            options=sorted(df["gender"].dropna().unique()),
            default=sorted(df["gender"].dropna().unique())
        )

        parental = st.sidebar.multiselect(
            "Parental Involvement",
            options=sorted(df["parental_involvement"].dropna().unique()),
            default=sorted(df["parental_involvement"].dropna().unique())
        )

        resources = st.sidebar.multiselect(
            "Access to Resources",
            options=sorted(df["access_to_resources"].dropna().unique()),
            default=sorted(df["access_to_resources"].dropna().unique())
        )

        motivation = st.sidebar.multiselect(
            "Motivation Level",
            options=sorted(df["motivation_level"].dropna().unique()),
            default=sorted(df["motivation_level"].dropna().unique())
        )

        # Apply filters

        filtered_df = df[
            (df["gender"].isin(gender)) &
            (df["parental_involvement"].isin(parental)) &
            (df["access_to_resources"].isin(resources)) &
            (df["motivation_level"].isin(motivation))
        ]

        st.write("Total Filtered Students:", len(filtered_df))

        if not filtered_df.empty:

            # Student statistics

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Average Exam Score",
                round(filtered_df["exam_score"].mean(), 2)
            )

            col2.metric(
                "Average Attendance",
                round(filtered_df["attendance"].mean(), 2)
            )

            col3.metric(
                "Average Study Hours",
                round(filtered_df["hours_studied"].mean(), 2)
            )

            st.markdown("---")

            # BAR CHART

            st.subheader("Average Exam Score Based on Gender")

            gender_score = filtered_df.groupby(
                "gender"
            )["exam_score"].mean()

            fig1, ax1 = plt.subplots()

            ax1.bar(
                gender_score.index,
                gender_score.values
            )

            ax1.set_xlabel("Gender")
            ax1.set_ylabel("Average Exam Score")
            ax1.set_title("Average Exam Score by Gender")

            st.pyplot(fig1)
            plt.close(fig1)

            # PIE CHART

            st.subheader("Performance Category Distribution")

            category_count = filtered_df[
                "performance_category"
            ].value_counts()

            fig2, ax2 = plt.subplots()

            ax2.pie(
                category_count.values,
                labels=category_count.index,
                autopct="%1.1f%%",
                startangle=90
            )

            ax2.set_title("Student Performance Categories")

            st.pyplot(fig2)
            plt.close(fig2)

            # HISTOGRAM

            st.subheader(
                "Exam Score Distribution by Parental Involvement"
            )

            fig3, ax3 = plt.subplots()

            for level in sorted(
                filtered_df["parental_involvement"].dropna().unique()
            ):

                scores = filtered_df[
                    filtered_df["parental_involvement"] == level
                ]["exam_score"]

                ax3.hist(
                    scores,
                    bins=15,
                    alpha=0.5,
                    label=level
                )

            ax3.set_xlabel("Exam Score")
            ax3.set_ylabel("Number of Students")
            ax3.set_title("Exam Scores by Parental Involvement")
            ax3.legend()

            st.pyplot(fig3)
            plt.close(fig3)

            # DOWNLOAD CSV

            st.subheader("Download Filtered Student Records")

            csv = filtered_df.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="Download CSV",
                data=csv,
                file_name="filtered_student_records.csv",
                mime="text/csv"
            )

            # DISPLAY FILTERED DATA

            st.subheader("Filtered Student Records")

            st.dataframe(
                filtered_df,
                use_container_width=True
            )

        else:

            st.warning("No records match the selected filters.")

    else:

        st.warning("No student records available.")


# ==========================================
# 9. CREATE STUDENT
# ==========================================

elif menu == "Create Student":

    st.header("Add New Student")

    with st.form("create_form"):

        gender = st.selectbox(
            "Gender",
            ["Male", "Female", "Other"]
        )

        age = st.number_input(
            "Age",
            min_value=1,
            max_value=100,
            value=18
        )

        hours = st.number_input(
            "Hours Studied",
            min_value=0.0,
            max_value=100.0,
            value=5.0
        )

        attendance = st.number_input(
            "Attendance",
            min_value=0.0,
            max_value=100.0,
            value=80.0
        )

        score = st.number_input(
            "Exam Score",
            min_value=0.0,
            max_value=100.0,
            value=70.0
        )

        parental = st.selectbox(
            "Parental Involvement",
            ["Low", "Medium", "High"]
        )

        resources = st.selectbox(
            "Access to Resources",
            ["Low", "Medium", "High"]
        )

        motivation = st.selectbox(
            "Motivation Level",
            ["Low", "Medium", "High"]
        )

        submit = st.form_submit_button("Add Student")

        if submit:

            efficiency = (
                score / hours if hours > 0 else 0
            )

            category = (
                "Excellent" if score >= 80
                else "Good" if score >= 60
                else "Needs Improvement"
            )

            conn = get_connection()

            conn.execute("""
                INSERT INTO students (
                    gender,
                    age,
                    hours_studied,
                    attendance,
                    exam_score,
                    parental_involvement,
                    access_to_resources,
                    motivation_level,
                    study_efficiency,
                    performance_category
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                gender,
                age,
                hours,
                attendance,
                score,
                parental,
                resources,
                motivation,
                efficiency,
                category
            ))

            conn.commit()
            conn.close()

            st.success("Student added successfully!")

            st.rerun()


# ==========================================
# 10. READ STUDENTS
# ==========================================

elif menu == "Read Students":

    st.header("All Student Records")

    df = read_students()

    st.dataframe(
        df,
        use_container_width=True
    )

    st.write("Total Students:", len(df))


# ==========================================
# 11. UPDATE STUDENT
# ==========================================

elif menu == "Update Student":

    st.header("Update Student Details")

    df = read_students()

    if not df.empty:

        student_ids = df["student_id"].tolist()

        student_id = st.selectbox(
            "Select Student ID",
            student_ids
        )

        record = df[
            df["student_id"] == student_id
        ].iloc[0]

        with st.form("update_form"):

            gender = st.selectbox(
                "Gender",
                ["Male", "Female", "Other"],
                index=(
                    ["Male", "Female", "Other"].index(record["gender"])
                    if record["gender"] in ["Male", "Female", "Other"]
                    else 0
                )
            )

            age = st.number_input(
                "Age",
                min_value=1,
                max_value=100,
                value=int(record["age"]) if pd.notna(record["age"]) else 18
            )

            hours = st.number_input(
                "Hours Studied",
                min_value=0.0,
                value=float(record["hours_studied"])
            )

            attendance = st.number_input(
                "Attendance",
                min_value=0.0,
                max_value=100.0,
                value=float(record["attendance"])
            )

            score = st.number_input(
                "Exam Score",
                min_value=0.0,
                max_value=100.0,
                value=float(record["exam_score"])
            )

            levels = ["Low", "Medium", "High"]

            parental = st.selectbox(
                "Parental Involvement",
                levels,
                index=levels.index(record["parental_involvement"])
                if record["parental_involvement"] in levels else 0
            )

            resources = st.selectbox(
                "Access to Resources",
                levels,
                index=levels.index(record["access_to_resources"])
                if record["access_to_resources"] in levels else 0
            )

            motivation = st.selectbox(
                "Motivation Level",
                levels,
                index=levels.index(record["motivation_level"])
                if record["motivation_level"] in levels else 0
            )

            update = st.form_submit_button("Update Student")

            if update:

                efficiency = (
                    score / hours if hours > 0 else 0
                )

                category = (
                    "Excellent" if score >= 80
                    else "Good" if score >= 60
                    else "Needs Improvement"
                )

                conn = get_connection()

                conn.execute("""
                    UPDATE students
                    SET gender=?,
                        age=?,
                        hours_studied=?,
                        attendance=?,
                        exam_score=?,
                        parental_involvement=?,
                        access_to_resources=?,
                        motivation_level=?,
                        study_efficiency=?,
                        performance_category=?
                    WHERE student_id=?
                """, (
                    gender,
                    age,
                    hours,
                    attendance,
                    score,
                    parental,
                    resources,
                    motivation,
                    efficiency,
                    category,
                    student_id
                ))

                conn.commit()
                conn.close()

                st.success("Student record updated successfully!")

                st.rerun()

    else:

        st.warning("No student records available.")


# ==========================================
# 12. DELETE STUDENT
# ==========================================

elif menu == "Delete Student":

    st.header("Delete Student Record")

    df = read_students()

    if not df.empty:

        student_id = st.selectbox(
            "Select Student ID to Delete",
            df["student_id"].tolist()
        )

        st.dataframe(
            df[df["student_id"] == student_id],
            use_container_width=True
        )

        confirm = st.checkbox(
            "I confirm that I want to delete this record"
        )

        if st.button("Delete Student"):

            if confirm:

                conn = get_connection()

                conn.execute(
                    "DELETE FROM students WHERE student_id=?",
                    (student_id,)
                )

                conn.commit()
                conn.close()

                st.success("Student deleted successfully!")

                st.rerun()

            else:

                st.warning("Please confirm before deleting.")

    else:

        st.warning("No student records available.")


# ==========================================
# 13. SEARCH STUDENT
# ==========================================

elif menu == "Search Student":

    st.header("Search Student by ID")

    student_id = st.number_input(
        "Enter Student ID",
        min_value=1,
        step=1
    )

    if st.button("Search Student"):

        conn = get_connection()

        result = pd.read_sql_query(
            "SELECT * FROM students WHERE student_id=?",
            conn,
            params=(student_id,)
        )

        conn.close()

        if not result.empty:

            st.success("Student record found!")

            st.dataframe(
                result,
                use_container_width=True
            )

        else:

            st.error("Student ID not found!")


# ==========================================
# 14. FOOTER
# ==========================================

st.markdown("---")

st.write(
    "Student Performance Dashboard using "
    "Python, Pandas, NumPy, Matplotlib, Streamlit and SQLite."
)
