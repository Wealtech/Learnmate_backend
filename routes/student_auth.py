# routes/student_auth.py
from flask import Blueprint, request, jsonify, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_connection

bp = Blueprint('student_auth', __name__)

@bp.route('/signup', methods=['POST'])
def signup():
    data = request.get_json() or {}
    full_name = data.get('full_name')
    email = data.get('email')
    password = data.get('password')
    confirm = data.get('confirm_password')

    if not all([full_name, email, password, confirm]):
        return jsonify({"error":"Missing fields"}), 400
    if password != confirm:
        return jsonify({"error":"Passwords do not match"}), 400

    pw_hash = generate_password_hash(password)
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            sql = "INSERT INTO students (full_name,email,password_hash) VALUES (%s,%s,%s)"
            cur.execute(sql, (full_name, email, pw_hash))
        return jsonify({"message":"Student registered"}), 201
    except Exception as e:
        # unique email violation will error out
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()

@bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = data.get('email')
    password = data.get('password')
    if not all([email, password]):
        return jsonify({"error":"Missing fields"}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT student_id, password_hash, full_name FROM students WHERE email=%s", (email,))
            row = cur.fetchone()
            if row and check_password_hash(row['password_hash'], password):
                # Return minimal info for frontend; ideally return JWT
                return jsonify({
                    "message":"Student logged in",
                    "student_id": row['student_id'],
                    "full_name": row['full_name'],
                    "email": email
                }), 200
            return jsonify({"error":"Invalid credentials"}), 401
    finally:
        conn.close()
