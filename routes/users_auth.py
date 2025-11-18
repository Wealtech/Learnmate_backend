# routes/users_auth.py

from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_connection

bp = Blueprint("users_auth", __name__)

# -----------------------------------------------------
# 🔹 STUDENT SIGNUP
# -----------------------------------------------------
@bp.route("/student/signup", methods=["POST"])
def student_signup():
    data = request.get_json() or {}

    full_name = data.get("full_name")
    email = data.get("email")
    password = data.get("password")
    confirm = data.get("confirm_password")

    if not all([full_name, email, password, confirm]):
        return jsonify({"error": "Missing fields"}), 400
    
    if password != confirm:
        return jsonify({"error": "Passwords do not match"}), 400

    pw_hash = generate_password_hash(password)

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # create user record
            cur.execute("""
                INSERT INTO users (full_name, email, password_hash, role)
                VALUES (%s, %s, %s, 'student')
            """, (full_name, email, pw_hash))

            user_id = cur.lastrowid

            # create student profile
            cur.execute("""
                INSERT INTO students (user_id, full_name, university, field_of_study, academic_year)
                VALUES (%s, %s, NULL, NULL, 400)
            """, (user_id, full_name))

            conn.commit()

        return jsonify({
            "message": "Student registered successfully",
            "user_id": user_id
        }), 201

    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 400

    finally:
        conn.close()


# -----------------------------------------------------
# 🔹 LECTURER / ADMIN SIGNUP
# -----------------------------------------------------
@bp.route("/lecturer/signup", methods=["POST"])
def lecturer_signup():
    data = request.get_json() or {}

    full_name = data.get("full_name")
    email = data.get("email")
    password = data.get("password")
    confirm = data.get("confirm_password")

    if not all([full_name, email, password, confirm]):
        return jsonify({"error": "Missing fields"}), 400
    
    if password != confirm:
        return jsonify({"error": "Passwords do not match"}), 400

    pw_hash = generate_password_hash(password)

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # create user record
            cur.execute("""
                INSERT INTO users (full_name, email, password_hash, role)
                VALUES (%s, %s, %s, 'lecturer')
            """, (full_name, email, pw_hash))

            user_id = cur.lastrowid

            # create lecturer profile
            cur.execute("""
                INSERT INTO lecturers (user_id, full_name)
                VALUES (%s, %s)
            """, (user_id, full_name))

            conn.commit()

        return jsonify({
            "message": "Lecturer registered successfully",
            "user_id": user_id
        }), 201

    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 400

    finally:
        conn.close()


# -----------------------------------------------------
# 🔹 UNIVERSAL LOGIN FOR ALL ROLES
# -----------------------------------------------------
@bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email")
    password = data.get("password")

    if not all([email, password]):
        return jsonify({"error": "Missing credentials"}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT user_id, full_name, email, password_hash, role
                FROM users
                WHERE email = %s
            """, (email,))

            row = cur.fetchone()

            if not row:
                return jsonify({"error": "User not found"}), 404
            
            if not check_password_hash(row["password_hash"], password):
                return jsonify({"error": "Incorrect password"}), 401

            # build response based on role
            response = {
                "message": "Login successful",
                "user_id": row["user_id"],
                "full_name": row["full_name"],
                "email": row["email"],
                "role": row["role"]
            }

            # send profile extras
            if row["role"] == "student":
                cur.execute("SELECT onboarding_completed FROM students WHERE user_id=%s", (row["user_id"],))
                s = cur.fetchone()
                response["onboarding_completed"] = s["onboarding_completed"]

            return jsonify(response), 200

    finally:
        conn.close()
