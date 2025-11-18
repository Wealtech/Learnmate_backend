# app.py
from flask import Flask, jsonify
from config import UPLOAD_FOLDER
import os

def create_app():
    app = Flask(__name__)
    app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # register blueprints
    # from routes.student_auth import bp as student_auth_bp
    # from routes.lecturer_auth import bp as lecturer_auth_bp
    from routes.student_onboarding import bp as onboarding_bp
    from routes.student_courses import bp as student_courses_bp
    from routes.materials import bp as materials_bp
    from routes.ratings import bp as ratings_bp
    from routes.dashboard import bp as dashboard_bp
    from routes.users_auth import bp as users_auth_bp


    app.register_blueprint(users_auth_bp, url_prefix='/api/auth')
    # app.register_blueprint(student_auth_bp, url_prefix='/api/student')
    # app.register_blueprint(lecturer_auth_bp, url_prefix='/api/lecturer')
    app.register_blueprint(onboarding_bp, url_prefix='/api/onboarding')
    app.register_blueprint(student_courses_bp, url_prefix='/api/student-courses')
    app.register_blueprint(materials_bp, url_prefix='/api/materials')
    app.register_blueprint(ratings_bp, url_prefix='/api/ratings')
    # dashboard blueprint already declares url_prefix='/dashboard' inside its module
    # register it under '/api' so routes become '/api/dashboard/...'
    app.register_blueprint(dashboard_bp, url_prefix='/api')

    # routes use per-request DB connections via `db.get_connection()`

    @app.route('/')
    def index():
        return jsonify({"message": "LearnMate API running"}), 200

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)





























# from flask import Flask, jsonify, request
# import pymysql

# app = Flask(__name__)

# # Database connection settings
# app.config['MYSQL_HOST'] = 'localhost'
# app.config['MYSQL_USER'] = 'root'
# app.config['MYSQL_PASSWORD'] = ''
# app.config['MYSQL_DB'] = 'flask_app_db'

# def get_db_connection():
#     return pymysql.connect(
#         host=app.config['MYSQL_HOST'],
#         user=app.config['MYSQL_USER'],
#         password=app.config['MYSQL_PASSWORD'],
#         database=app.config['MYSQL_DB'],
#         cursorclass=pymysql.cursors.DictCursor
#     )
# @app.route('/student/signup', methods=['POST'])
# def student_signup():
#     data = request.get_json()
#     email = data.get('email')
#     password = data.get('password')
#     confirm_password = data.get('confirm_password')

#     if password != confirm_password:
#         return jsonify({'error': 'Passwords do not match'}), 400

#     connection = get_db_connection()
#     cursor = connection.cursor()

#     cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
#     if cursor.fetchone():
#         cursor.close()
#         connection.close()
#         return jsonify({'error': 'Email already registered'}), 400

#     cursor.execute("""
#         INSERT INTO users (email, password, university, department, academic_year, role)
#         VALUES (%s, %s, 'University of Nigeria, Nsukka', 'Computer Science', 400, 'student')
#     """, (email, password))

#     connection.commit()
#     cursor.close()
#     connection.close()
#     return jsonify({'message': 'Student registered successfully. Proceed to onboarding.'}), 201

# # Admin and Lecturer Signup
# @app.route('/admin/signup', methods=['POST'])
# def admin_signup():
#     data = request.get_json()
#     email = data.get('email')
#     password = data.get('password')
#     confirm_password = data.get('confirm_password')
#     role = data.get('role', 'lecturer')  # can be 'admin' or 'lecturer'

#     if password != confirm_password:
#         return jsonify({'error': 'Passwords do not match'}), 400

#     connection = get_db_connection()
#     cursor = connection.cursor()

#     cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
#     if cursor.fetchone():
#         cursor.close()
#         connection.close()
#         return jsonify({'error': 'Email already exists'}), 400

#     cursor.execute("""
#         INSERT INTO users (email, password, role)
#         VALUES (%s, %s, %s)
#     """, (email, password, role))

#     connection.commit()
#     cursor.close()
#     connection.close()

#     return jsonify({'message': f'{role.title()} registered successfully!'}), 201

# #Upload file 
# import os
# from flask import request, jsonify
# from werkzeug.utils import secure_filename

# UPLOAD_FOLDER = 'uploads'
# ALLOWED_EXTENSIONS = {'pdf', 'docx', 'pptx', 'txt'}
# app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


# # Utility function to check allowed file types
# def allowed_file(filename):
#     return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# @app.route('/upload', methods=['POST'])
# def upload_material():
#     if 'file' not in request.files:
#         return jsonify({'error': 'No file part'}), 400

#     file = request.files['file']
#     material_title = request.form.get('material_title')
#     description = request.form.get('description')
#     course_id = request.form.get('course_id')
#     uploaded_by = request.form.get('uploaded_by')  # Lecturer/Admin name or email
#     format = file.filename.split('.')[-1].upper()

#     if file.filename == '':
#         return jsonify({'error': 'No selected file'}), 400

#     if file and allowed_file(file.filename):
#         filename = secure_filename(file.filename)
#         file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
#         file.save(file_path)

#         # Insert metadata into DB
#         connection = get_db_connection()
#         cursor = connection.cursor()
#         cursor.execute("""
#             INSERT INTO materials (course_id, material_title, description, file_path, format, uploaded_by)
#             VALUES (%s, %s, %s, %s, %s, %s)
#         """, (course_id, material_title, description, file_path, format, uploaded_by))
#         connection.commit()
#         cursor.close()
#         connection.close()

#         return jsonify({'message': 'Material uploaded successfully!'}), 201

#     return jsonify({'error': 'Invalid file format'}), 400



# if __name__ == '__main__':
#     app.run(debug=True)
