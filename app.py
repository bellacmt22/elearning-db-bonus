from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
import os

app = Flask(__name__)
app.secret_key = "elearning_bonus"

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": "elearning_db",
}


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


@app.route("/", methods=["GET"])
def index():
    selected_category = request.args.get("category", "")
    min_rating_only = request.args.get("top_rated", "") == "1"

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # 1. Task 4 VIEW
    cursor.execute("SELECT * FROM category_course_summary ORDER BY category_id;")
    category_summary = cursor.fetchall()

    # 2. Task 4 Stored Procedure OR Top-Rated / Full Catalog
    if selected_category:
        cursor.callproc("GetCoursesByCategory", [selected_category])
        courses = []
        for result in cursor.stored_results():
            courses = result.fetchall()
        # Attach instructor name for display if not returned by procedure
        cursor.execute("""
            SELECT c.course_id, c.title, cat.category_name, inst.instructor_name, c.price, c.rating
            FROM courses c
            JOIN categories cat ON c.category_id = cat.category_id
            JOIN instructors inst ON c.instructor_id = inst.instructor_id
            WHERE cat.category_name = %s
            ORDER BY c.rating DESC;
        """, (selected_category,))
        courses = cursor.fetchall()
    elif min_rating_only:
        cursor.execute("""
            SELECT c.course_id, c.title, cat.category_name, inst.instructor_name, c.price, c.rating
            FROM courses c
            JOIN categories cat ON c.category_id = cat.category_id
            JOIN instructors inst ON c.instructor_id = inst.instructor_id
            WHERE c.rating >= 4.5
            ORDER BY c.rating DESC, c.course_id ASC;
        """)
        courses = cursor.fetchall()
    else:
        cursor.execute("""
            SELECT c.course_id, c.title, cat.category_name, inst.instructor_name, c.price, c.rating
            FROM courses c
            JOIN categories cat ON c.category_id = cat.category_id
            JOIN instructors inst ON c.instructor_id = inst.instructor_id
            ORDER BY c.course_id ASC;
        """)
        courses = cursor.fetchall()

    # 3. Dropdown data
    cursor.execute("SELECT category_name FROM categories ORDER BY category_name;")
    categories = [row["category_name"] for row in cursor.fetchall()]

    cursor.execute("SELECT student_id, first_name, last_name FROM students ORDER BY student_id;")
    students = cursor.fetchall()

    cursor.execute("SELECT course_id, title FROM courses ORDER BY course_id;")
    all_courses = cursor.fetchall()

    # 4. Enrollments list
    cursor.execute("""
        SELECT e.enrollment_id,
               CONCAT(s.first_name, ' ', s.last_name) AS student_name,
               c.title AS course_title,
               e.completion_status,
               e.enrolled_at
        FROM enrollments e
        JOIN students s ON e.student_id = s.student_id
        JOIN courses c ON e.course_id = c.course_id
        ORDER BY e.enrollment_id DESC;
    """)
    enrollments = cursor.fetchall()

    # 5. Live table counts for schema overview
    counts = {}
    for tbl in ["categories", "instructors", "courses", "students", "enrollments"]:
        cursor.execute(f"SELECT COUNT(*) AS cnt FROM {tbl};")
        counts[tbl] = cursor.fetchone()["cnt"]

    # 6. Chart queries (run BEFORE closing cursor/conn)
    cursor.execute("SELECT category_name, total_courses FROM category_course_summary")
    cat_chart_data = cursor.fetchall()

    cursor.execute("""
        SELECT completion_status, COUNT(*) AS count
        FROM enrollments
        GROUP BY completion_status
    """)
    enroll_chart_data = cursor.fetchall()

    cursor.execute("""
        SELECT i.instructor_name, COUNT(c.course_id) AS course_count
        FROM instructors i
        JOIN courses c ON i.instructor_id = c.instructor_id
        GROUP BY i.instructor_id, i.instructor_name
        ORDER BY course_count DESC
        LIMIT 5
    """)
    inst_chart_data = cursor.fetchall()

    # 4. Enrollment completion breakdown by category (Chart 4)
    cursor.execute("""
            SELECT cat.category_name,
                   COALESCE(SUM(CASE WHEN e.completion_status = 'Completed' THEN 1 ELSE 0 END), 0) AS completed_count,
                   COALESCE(SUM(CASE WHEN e.completion_status = 'In Progress' THEN 1 ELSE 0 END), 0) AS in_progress_count
            FROM categories cat
            LEFT JOIN courses c ON cat.category_id = c.category_id
            LEFT JOIN enrollments e ON c.course_id = e.course_id
            GROUP BY cat.category_id, cat.category_name
            ORDER BY cat.category_id;
        """)
    cat_completion_rows = cursor.fetchall()
    cat_completion_data = [
        {
            "category_name": row["category_name"],
            "completed_count": int(row["completed_count"] or 0),
            "in_progress_count": int(row["in_progress_count"] or 0),
        }
        for row in cat_completion_rows
    ]

    cursor.close()
    conn.close()

    return render_template(
        "index.html",
        category_summary=category_summary,
        courses=courses,
        categories=categories,
        selected_category=selected_category,
        min_rating_only=min_rating_only,
        students=students,
        all_courses=all_courses,
        enrollments=enrollments,
        counts=counts,
        cat_chart_data=cat_chart_data,
        enroll_chart_data=enroll_chart_data,
        inst_chart_data=inst_chart_data,
        cat_completion_data=cat_completion_data,
    )


@app.route("/enroll", methods=["POST"])
def enroll():
    student_id = request.form.get("student_id")
    course_id = request.form.get("course_id")
    status = request.form.get("completion_status", "In Progress")

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Prevent duplicate enrollment for the same student + course
        cursor.execute(
            "SELECT enrollment_id FROM enrollments WHERE student_id = %s AND course_id = %s;",
            (student_id, course_id),
        )
        if cursor.fetchone():
            flash("This student is already enrolled in that course.")
            cursor.close()
            conn.close()
            return redirect(url_for("index"))

        cursor.execute(
            "INSERT INTO enrollments (student_id, course_id, completion_status) VALUES (%s, %s, %s);",
            (student_id, course_id, status),
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash("New enrollment recorded in MySQL.")
    except mysql.connector.Error as err:
        flash(f"MySQL constraint/error: {err.msg}")

    return redirect(url_for("index"))


@app.route("/toggle-status/<int:enrollment_id>", methods=["POST"])
def toggle_status(enrollment_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT completion_status FROM enrollments WHERE enrollment_id = %s;", (enrollment_id,))
        row = cursor.fetchone()
        if row:
            new_status = "Completed" if row["completion_status"] != "Completed" else "In Progress"
            cursor.execute(
                "UPDATE enrollments SET completion_status = %s WHERE enrollment_id = %s;",
                (new_status, enrollment_id),
            )
            conn.commit()
            flash(f"Enrollment #{enrollment_id} updated to '{new_status}'.")
        cursor.close()
        conn.close()
    except mysql.connector.Error as err:
        flash(f"Update failed: {err.msg}")

    return redirect(url_for("index"))


@app.route("/delete-enrollment/<int:enrollment_id>", methods=["POST"])
def delete_enrollment(enrollment_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM enrollments WHERE enrollment_id = %s;", (enrollment_id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash(f"Enrollment #{enrollment_id} deleted.")
    except mysql.connector.Error as err:
        flash(f"Delete failed: {err.msg}")

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)