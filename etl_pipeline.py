import os
import random
import re
import mysql.connector
import pandas as pd

# Adjust how many top courses to import (e.g., 100-300 keeps queries and charts fast)
LIMIT_COURSES = 200
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "elearning_db"),
}


def detect_category(title: str) -> str:
    text = (title or "").lower()
    if any(k in text for k in
           ["python", "data science", "machine learning", "pandas", "sql", "deep learning"]) or re.search(r"\bai\b",
                                                                                                          text):
        return "Data Science"
    if any(k in text for k in ["web", "react", "angular", "node", "javascript", "html", "css", "full stack"]):
        return "Web Development"
    if any(k in text for k in ["aws", "azure", "cloud", "docker", "kubernetes", "devops", "linux"]):
        return "Cloud Computing"
    return "Programming & IT"


def estimate_price(rating: float, num_reviews: int) -> float:
    base = 49.99
    if num_reviews >= 50000:
        base = 94.99
    elif num_reviews >= 10000:
        base = 79.99
    elif num_reviews >= 1000:
        base = 64.99
    if rating >= 4.7:
        base += 10.00
    return round(min(max(base, 9.99), 199.99), 2)


def main():
    courses_path = os.path.join(BASE_DIR, "courses.csv")
    instructors_path = os.path.join(BASE_DIR, "instructors.csv")

    courses_df = pd.read_csv(courses_path)
    instructors_df = pd.read_csv(instructors_path)

    # Sort by popularity and keep top N courses
    courses_df = courses_df.dropna(subset=["id", "title", "instructors_id"])
    courses_df = courses_df.sort_values(by="num_reviews", ascending=False).head(LIMIT_COURSES).copy()

    # Keep only instructors referenced by the selected courses
    needed_inst_ids = set(courses_df["instructors_id"].astype(int).unique())
    inst_sub = instructors_df[instructors_df["id"].isin(needed_inst_ids)].copy()

    courses_df["category_name"] = courses_df["title"].apply(detect_category)
    courses_df["price"] = [
        estimate_price(float(r), int(n))
        for r, n in zip(courses_df["rating"].fillna(4.0), courses_df["num_reviews"].fillna(0))
    ]

    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    try:
        # 1. Categories
        categories = sorted(courses_df["category_name"].unique())
        cursor.executemany(
            "INSERT IGNORE INTO categories (category_name) VALUES (%s)",
            [(c,) for c in categories],
        )
        conn.commit()

        cursor.execute("SELECT category_id, category_name FROM categories")
        cat_map = {name: cid for cid, name in cursor.fetchall()}

        # 2. Instructors (using display_name or title from instructors.csv)
        inst_rows = []
        for _, row in inst_sub.iterrows():
            inst_id = int(row["id"])
            name = (
                str(row["display_name"]).strip()
                if pd.notna(row.get("display_name")) and str(row["display_name"]).strip()
                else str(row.get("title", f"Instructor {inst_id}")).strip()
            )
            inst_rows.append((inst_id, name))

        cursor.executemany(
            "INSERT IGNORE INTO instructors (instructor_id, instructor_name) VALUES (%s, %s)",
            inst_rows,
        )
        conn.commit()

        # 3. Courses
        course_rows = []
        for _, row in courses_df.iterrows():
            cid = int(row["id"])
            title = re.sub(r"\s+", " ", str(row["title"]).strip())[:200]
            cat_id = cat_map[row["category_name"]]
            inst_id = int(row["instructors_id"])
            price = float(row["price"])
            rating = round(float(row["rating"]) if pd.notna(row["rating"]) else 0.0, 2)
            rating = min(max(rating, 0.0), 5.0)
            course_rows.append((cid, title, cat_id, inst_id, price, rating))

        cursor.executemany(
            """
            INSERT IGNORE INTO courses (course_id, title, category_id, instructor_id, price, rating)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            course_rows,
        )
        conn.commit()

        # 4. Sample students (matching first_name and last_name columns)
        sample_students = [
            (101, "Alice", "Chen", "alice.chen.etl@example.com"),
            (102, "Min", "Khant", "min.khant.etl@example.com"),
            (103, "Thanh", "Long", "thanh.long.etl@example.com"),
            (104, "Mei", "Ling", "mei.ling.etl@example.com"),
            (105, "Kenji", "Sato", "kenji.sato.etl@example.com"),
            (106, "Ananya", "Roy", "ananya.roy.etl@example.com"),
        ]
        cursor.executemany(
            "INSERT IGNORE INTO students (student_id, first_name, last_name, email) VALUES (%s, %s, %s, %s)",
            sample_students,
        )
        conn.commit()

        # 5. Sample enrollments (matching completion_status column)
        random.seed(42)
        statuses = ["Completed", "In Progress"]
        enrollment_rows = []
        for c_id, _, _, _, _, _ in course_rows[:80]:
            chosen_students = random.sample([s[0] for s in sample_students], k=random.randint(1, 2))
            for s_id in chosen_students:
                enrollment_rows.append((s_id, c_id, random.choice(statuses)))

        cursor.executemany(
            "INSERT IGNORE INTO enrollments (student_id, course_id, completion_status) VALUES (%s, %s, %s)",
            enrollment_rows,
        )
        conn.commit()

        print(f"ETL complete: inserted/checked {len(course_rows)} courses, {len(inst_rows)} instructors, and {len(enrollment_rows)} enrollments.")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()