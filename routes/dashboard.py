# routes/dashboard.py
from flask import Blueprint, request, jsonify, current_app
from services.recommender import recommendations_for_student
import pymysql

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")

def get_db():
    # use a per-request connection
    from db import get_connection as _get_connection
    return _get_connection()

@bp.route("/recommendations", methods=["GET"])
def get_recommendations():
    student_id = request.args.get("student_id", type=int)
    if not student_id:
        return jsonify({"error": "student_id required"}), 400
    db = get_db()
    try:
        recs = recommendations_for_student(student_id, top_n=12, db=db)
        return jsonify({"recommendations": recs}), 200
    finally:
        try:
            db.close()
        except Exception:
            pass

@bp.route("/top-rated", methods=["GET"])
def top_rated():
    """
    Return top rated materials (by rating), optional limit
    """
    limit = request.args.get("limit", default=10, type=int)
    db = get_db()
    try:
        with db.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("SELECT material_id, title, rating, downloads, tags FROM materials WHERE status='active' ORDER BY rating DESC LIMIT %s", (limit,))
            rows = cur.fetchall()
        return jsonify({"top_rated": rows}), 200
    except Exception as e:
        current_app.logger.exception("top_rated error")
        return jsonify({"error": str(e)}), 500
    finally:
        try:
            db.close()
        except Exception:
            pass

@bp.route("/top-downloads", methods=["GET"])
def top_downloads():
    limit = request.args.get("limit", default=10, type=int)
    db = get_db()
    try:
        with db.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("SELECT material_id, title, downloads, rating, tags FROM materials WHERE status='active' ORDER BY downloads DESC LIMIT %s", (limit,))
            rows = cur.fetchall()
        return jsonify({"top_downloads": rows}), 200
    except Exception as e:
        current_app.logger.exception("top_downloads error")
        return jsonify({"error": str(e)}), 500
    finally:
        try:
            db.close()
        except Exception:
            pass

@bp.route("/my-courses", methods=["GET"])
def my_courses_dashboard():
    student_id = request.args.get("student_id", type=int)
    if not student_id:
        return jsonify({"error": "student_id required"}), 400
    db = get_db()
    try:
        with db.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("""
                SELECT c.course_id, c.course_code, c.title,
                       COUNT(m.material_id) as materials_count
                FROM student_courses sc
                JOIN courses c ON sc.course_id = c.course_id
                LEFT JOIN materials m ON c.course_id = m.course_id AND m.status='active'
                WHERE sc.student_id = %s
                GROUP BY c.course_id, c.course_code, c.title
            """, (student_id,))
            rows = cur.fetchall()
        return jsonify({"my_courses": rows}), 200
    except Exception as e:
        current_app.logger.exception("my_courses_dashboard error")
        return jsonify({"error": str(e)}), 500
    finally:
        try:
            db.close()
        except Exception:
            pass
