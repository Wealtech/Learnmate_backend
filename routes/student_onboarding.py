# routes/student_onboarding.py
from flask import Blueprint, request, jsonify, current_app
from db import get_connection
import pymysql
from datetime import datetime

bp = Blueprint('onboarding', __name__)

@bp.route('/step1', methods=['POST'])
def step1():
    """
    Collect university, field_of_study, academic_year for a student.
    body: { "student_id":int, "university":str, "field_of_study":str, "academic_year":int }
    """
    data = request.get_json() or {}
    student_id = data.get('student_id')
    university = data.get('university')
    field = data.get('field_of_study')
    year = data.get('academic_year', 400)

    if not student_id:
        return jsonify({"error":"student_id required"}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE students
                SET university=%s, field_of_study=%s, academic_year=%s
                WHERE student_id=%s
            """, (university, field, year, student_id))
        return jsonify({"message":"Step1 saved"}), 200
    finally:
        conn.close()

def get_db():
        # Use a fresh per-request connection
        return get_connection()

@bp.route("/step2", methods=["POST"])
def onboarding_step2():
    """
    Expect JSON:
    {
      "student_id": 1,
      "selected_course_ids": [12, 34]
    }
    Saves student's selected courses (must choose at least 2).
    """
    data = request.get_json() or {}
    student_id = data.get("student_id")
    course_ids = data.get("selected_course_ids", [])

    if not student_id:
        return jsonify({"error": "student_id required"}), 400
    if not isinstance(course_ids, list) or len(course_ids) < 2:
        return jsonify({"error": "Select at least two courses"}), 400

    db = get_db()
    try:
        with db.cursor() as cur:
            # delete existing selections (replace semantics)
            cur.execute("DELETE FROM student_courses WHERE student_id = %s", (student_id,))
            # insert new selections
            insert_sql = "INSERT INTO student_courses (student_id, course_id, created_at) VALUES (%s, %s, %s)"
            now = datetime.utcnow()
            for cid in course_ids:
                cur.execute(insert_sql, (student_id, cid, now))
            # mark onboarding completed
            cur.execute("UPDATE students SET onboarding_completed = 1 WHERE student_id = %s", (student_id,))
        db.commit()
        return jsonify({"message": "Onboarding step 2 saved", "selected": course_ids}), 201
    except Exception as e:
        db.rollback()
        current_app.logger.exception("onboarding step2 error")
        return jsonify({"error": str(e)}), 500        
    finally:
        try:
            db.close()
        except Exception:
            pass

@bp.route('/complete', methods=['POST'])
def complete_onboarding():
    data = request.get_json() or {}
    student_id = data.get('student_id')
    if not student_id:
        return jsonify({"error":"student_id required"}), 400
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE students SET onboarding_completed=1 WHERE student_id=%s", (student_id,))
        return jsonify({"message":"Onboarding marked complete"}), 200
    finally:
        try:
            conn.close()
        except Exception:
            pass
