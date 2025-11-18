# routes/materials.py
import os
from flask import Blueprint, request, jsonify, current_app, send_from_directory
from werkzeug.utils import secure_filename
from db import get_connection
from config import ALLOWED_EXT
import pymysql
from datetime import datetime

bp = Blueprint('materials', __name__)

def allowed_file(filename):
    ext = filename.rsplit('.',1)[-1].lower() if '.' in filename else ''
    return ext in ALLOWED_EXT

@bp.route('/upload', methods=['POST'])
def upload_material():
    """
    multipart/form-data expected:
    - course_id
    - title
    - description (optional)
    - tags (comma separated)
    - uploaded_by (lecturer_id)
    - files[] (one or many)
    """
    course_id = request.form.get('course_id')
    title = request.form.get('title')
    description = request.form.get('description')
    tags = request.form.get('tags', '')
    uploaded_by = request.form.get('uploaded_by')

    if not all([course_id, title, uploaded_by]):
        return jsonify({"error":"Missing required fields"}), 400

    files = request.files.getlist('files')
    if not files:
        return jsonify({"error":"Attach at least one file"}), 400

    upload_folder = current_app.config['UPLOAD_FOLDER']
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO materials (course_id, title, description, filename, tags, uploaded_by)
                VALUES (%s,%s,%s,%s,%s,%s)
            """, (course_id, title, description, files[0].filename, tags, uploaded_by))
            material_id = cur.lastrowid

            # save files and record in material_files
            for f in files:
                if f and allowed_file(f.filename):
                    filename = secure_filename(f.filename)
                    # optionally prefix with material id and timestamp to avoid collision
                    save_name = f"{material_id}_{filename}"
                    path = os.path.join(upload_folder, save_name)
                    f.save(path)
                    cur.execute("INSERT INTO material_files (material_id, filename) VALUES (%s,%s)",
                                (material_id, save_name))
            return jsonify({"message":"Material uploaded", "material_id": material_id}), 201
    finally:
        conn.close()

@bp.route('/download/<filename>', methods=['GET'])
def download(filename):
    upload_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(upload_folder, filename, as_attachment=True)

@bp.route('/list', methods=['GET'])
def list_materials():
    # optional filters: course_id, limit, offset
    course_id = request.args.get('course_id')
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            if course_id:
                cur.execute("SELECT * FROM materials WHERE course_id=%s AND status='active' ORDER BY upload_date DESC", (course_id,))
            else:
                cur.execute("SELECT * FROM materials WHERE status='active' ORDER BY upload_date DESC")
            rows = cur.fetchall()
        return jsonify(rows), 200
    finally:
        conn.close()


        #VS code additional routes for updating and deleting materials
@bp.route('/update/<int:material_id>', methods=['PUT'])
def update_material(material_id):   
    data = request.get_json() or {}
    title = data.get('title')
    description = data.get('description')
    tags = data.get('tags')

    if not any([title, description, tags]):
        return jsonify({"error":"At least one field (title, description, tags) must be provided"}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            fields = []
            values = []
            if title:
                fields.append("title=%s")
                values.append(title)
            if description:
                fields.append("description=%s")
                values.append(description)
            if tags:
                fields.append("tags=%s")
                values.append(tags)
            values.append(material_id)
            sql = f"UPDATE materials SET {', '.join(fields)} WHERE material_id=%s"
            cur.execute(sql, tuple(values))
        return jsonify({"message":"Material updated"}), 200
    finally:
        conn.close()
                
@bp.route('/delete/<int:material_id>', methods=['DELETE'])
def delete_material(material_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE materials SET status='deleted' WHERE material_id=%s", (material_id,))
        return jsonify({"message":"Material deleted"}), 200
    finally:
        conn.close()


        #NEW CODEBASE

def get_db():
    # return a fresh per-request connection
    return get_connection()


@bp.route("/<int:mid>/download", methods=["POST"])
def increment_download(mid):
    """
    Call this endpoint when a user downloads a file.
    It increments downloads and returns the material content/url.
    """
    db = get_db()
    try:
        with db.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("SELECT content, downloads FROM materials WHERE material_id=%s", (mid,))
            row = cur.fetchone()
            if not row:
                return jsonify({"error": "material not found"}), 404
            new_count = (row["downloads"] or 0) + 1
            cur.execute("UPDATE materials SET downloads=%s WHERE material_id=%s", (new_count, mid))
        db.commit()
        return jsonify({"content": row["content"], "downloads": new_count}), 200
    except Exception as e:
        db.rollback()
        current_app.logger.exception("increment_download error")
        return jsonify({"error": str(e)}), 500
    finally:
        try:
            db.close()
        except Exception:
            pass