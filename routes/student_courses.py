# routes/student_courses.py
from flask import Blueprint, request, jsonify, current_app
from db import get_connection
import pymysql

bp = Blueprint('student_courses', __name__)

@bp.route('/save', methods=['POST'])
def save_courses():
    """
    body: { "student_id": int, "course_ids": [1,2,3] }
    """
    data = request.get_json() or {}
    student_id = data.get('student_id')
    course_ids = data.get('course_ids', [])

    if not student_id or not course_ids:
        return jsonify({"error":"student_id and course_ids required"}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # clear existing and re-insert
            cur.execute("DELETE FROM student_courses WHERE student_id=%s", (student_id,))
            sql = "INSERT INTO student_courses (student_id, course_id) VALUES (%s,%s)"
            for cid in course_ids:
                cur.execute(sql, (student_id, cid))
        return jsonify({"message":"Courses saved"}), 200
    finally:
        conn.close()

@bp.route('/get/<int:student_id>', methods=['GET'])
def get_student_courses(student_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT sc.course_id, c.course_code, c.course_title
                FROM student_courses sc
                JOIN courses c ON sc.course_id = c.course_id
                WHERE sc.student_id=%s
            """, (student_id,))
            rows = cur.fetchall()
        return jsonify(rows), 200
    finally:
        try:
            conn.close()
        except Exception:
            pass


def get_db():
    # return a fresh per-request connection
    return get_connection()

# @bp.route("/courses", methods=["GET"])
# def get_student_courses():
#     # /student/courses?student_id=1
#     student_id = request.args.get("student_id", type=int)
#     if not student_id:
#         return jsonify({"error": "student_id required"}), 400

#     db = get_db()
#     try:
#         with db.cursor(pymysql.cursors.DictCursor) as cur:
#             cur.execute("""
#                 SELECT sc.course_id, c.course_code, c.title, c.description
#                 FROM student_courses sc
#                 JOIN courses c ON sc.course_id = c.course_id
#                 WHERE sc.student_id = %s
#                 """, (student_id,))
#             rows = cur.fetchall()
#         return jsonify({"courses": rows}), 200
#     except Exception as e:
#         current_app.logger.exception("get_student_courses error")
#         return jsonify({"error": str(e)}), 500
#     finally:
#         try:
#             db.close()
#         except Exception:
#             pass

@bp.route("/courses", methods=["PUT"])
def replace_student_courses():
    # body: { student_id: 1, selected_course_ids: [1,2,3] }
    data = request.get_json() or {}
    student_id = data.get("student_id")
    course_ids = data.get("selected_course_ids", [])
    if not student_id:
        return jsonify({"error": "student_id required"}), 400
    if not isinstance(course_ids, list):
        return jsonify({"error": "selected_course_ids must be a list"}), 400

    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("DELETE FROM student_courses WHERE student_id = %s", (student_id,))
            insert_sql = "INSERT INTO student_courses (student_id, course_id) VALUES (%s, %s)"
            for cid in course_ids:
                cur.execute(insert_sql, (student_id, cid))
        db.commit()
        return jsonify({"message": "Courses updated", "selected": course_ids}), 200
    except Exception as e:
        db.rollback()
        current_app.logger.exception("replace_student_courses error")
        return jsonify({"error": str(e)}), 500
    finally:
        try:
            db.close()
        except Exception:
            pass