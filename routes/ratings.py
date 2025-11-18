# routes/ratings.py
from flask import Blueprint, request, jsonify
from db import get_connection

bp = Blueprint('ratings', __name__)

@bp.route('/rate', methods=['POST'])
def rate():
    data = request.get_json() or {}
    student_id = data.get('student_id')
    material_id = data.get('material_id')
    rating = data.get('rating')
    comment = data.get('comment', '')

    if not all([student_id, material_id, rating]):
        return jsonify({"error":"student_id, material_id, rating required"}), 400
    try:
        rating_int = int(rating)
        if rating_int < 1 or rating_int > 5:
            raise ValueError()
    except:
        return jsonify({"error":"rating must be 1-5"}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO material_ratings (material_id, student_id, rating, comment) VALUES (%s,%s,%s,%s)",
                        (material_id, student_id, rating_int, comment))
        return jsonify({"message":"Rating saved"}), 201
    finally:
        conn.close()

   #VS Code Additions End     
@bp.route('/get/<int:material_id>', methods=['GET'])
def get_ratings(material_id):    
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT mr.rating_id, mr.rating, mr.comment, s.full_name AS student_name
                FROM material_ratings mr
                JOIN students s ON mr.student_id = s.student_id
                WHERE mr.material_id=%s
            """, (material_id,))
            rows = cur.fetchall()
        return jsonify(rows), 200
    finally:
        conn.close()