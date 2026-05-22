from flask import Flask, jsonify, request, send_from_directory
import sqlite3
import os
from database import get_db_connection, init_db

app = Flask(__name__, static_folder='static', static_url_path='')

# Initialize database
init_db()

@app.route('/')
def index():
    """Serves the frontend application homepage."""
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/api/students', methods=['GET'])
def get_students():
    """Fetches students with optional filtering, searching, and sorting."""
    search_query = request.args.get('search', '').strip()
    dept_filter = request.args.get('department', '').strip()
    sort_by = request.args.get('sort_by', 'name').strip()
    order = request.args.get('order', 'asc').strip()

    # Allowed sorting fields to prevent SQL injection
    allowed_sort_fields = ['name', 'roll_number', 'email', 'department', 'gender', 'gpa', 'dob', 'id']
    if sort_by not in allowed_sort_fields:
        sort_by = 'name'
        
    if order.lower() not in ['asc', 'desc']:
        order = 'asc'

    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM students WHERE 1=1"
    params = []

    if search_query:
        query += " AND (name LIKE ? OR roll_number LIKE ? OR email LIKE ? OR department LIKE ?)"
        search_param = f"%{search_query}%"
        params.extend([search_param, search_param, search_param, search_param])

    if dept_filter:
        query += " AND department = ?"
        params.append(dept_filter)

    query += f" ORDER BY {sort_by} {order}"

    try:
        cursor.execute(query, params)
        students = [dict(row) for row in cursor.fetchall()]
        return jsonify(students)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/students/<int:student_id>', methods=['GET'])
def get_student(student_id):
    """Retrieves a single student by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM students WHERE id = ?", (student_id,))
        row = cursor.fetchone()
        if row:
            return jsonify(dict(row))
        return jsonify({'error': 'Student not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/students', methods=['POST'])
def add_student():
    """Creates a new student record after validating fields."""
    data = request.get_json() or {}
    
    # Required Fields Validation
    required_fields = ['name', 'roll_number', 'email', 'department', 'gender', 'gpa', 'dob']
    missing_fields = [field for field in required_fields if not data.get(field)]
    if missing_fields:
        return jsonify({'error': f'Missing required fields: {", ".join(missing_fields)}'}), 400

    name = data['name'].strip()
    roll_number = data['roll_number'].strip().upper()
    email = data['email'].strip().lower()
    phone = data.get('phone', '').strip()
    department = data['department'].strip()
    gender = data['gender'].strip()
    dob = data['dob'].strip()
    
    # GPA validation
    try:
        gpa = float(data['gpa'])
        if not (0.0 <= gpa <= 4.0):
            return jsonify({'error': 'GPA must be between 0.0 and 4.0'}), 400
    except ValueError:
        return jsonify({'error': 'GPA must be a numeric value'}), 400

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Check uniqueness of Roll Number
        cursor.execute("SELECT id FROM students WHERE roll_number = ?", (roll_number,))
        if cursor.fetchone():
            return jsonify({'error': f'Roll Number "{roll_number}" is already registered.'}), 400

        # Check uniqueness of Email
        cursor.execute("SELECT id FROM students WHERE email = ?", (email,))
        if cursor.fetchone():
            return jsonify({'error': f'Email "{email}" is already registered.'}), 400

        # Insert student record
        cursor.execute('''
            INSERT INTO students (name, roll_number, email, phone, department, gender, gpa, dob)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, roll_number, email, phone, department, gender, gpa, dob))
        conn.commit()
        
        new_id = cursor.lastrowid
        cursor.execute("SELECT * FROM students WHERE id = ?", (new_id,))
        new_student = dict(cursor.fetchone())
        return jsonify({'message': 'Student added successfully!', 'student': new_student}), 210
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/students/<int:student_id>', methods=['PUT'])
def update_student(student_id):
    """Updates an existing student record."""
    data = request.get_json() or {}
    
    required_fields = ['name', 'roll_number', 'email', 'department', 'gender', 'gpa', 'dob']
    missing_fields = [field for field in required_fields if not data.get(field)]
    if missing_fields:
        return jsonify({'error': f'Missing required fields: {", ".join(missing_fields)}'}), 400

    name = data['name'].strip()
    roll_number = data['roll_number'].strip().upper()
    email = data['email'].strip().lower()
    phone = data.get('phone', '').strip()
    department = data['department'].strip()
    gender = data['gender'].strip()
    dob = data['dob'].strip()

    try:
        gpa = float(data['gpa'])
        if not (0.0 <= gpa <= 4.0):
            return jsonify({'error': 'GPA must be between 0.0 and 4.0'}), 400
    except ValueError:
        return jsonify({'error': 'GPA must be a numeric value'}), 400

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Verify student exists
        cursor.execute("SELECT id FROM students WHERE id = ?", (student_id,))
        if not cursor.fetchone():
            return jsonify({'error': 'Student not found'}), 404

        # Check unique roll number excluding current student
        cursor.execute("SELECT id FROM students WHERE roll_number = ? AND id != ?", (roll_number, student_id))
        if cursor.fetchone():
            return jsonify({'error': f'Roll Number "{roll_number}" is already registered by another student.'}), 400

        # Check unique email excluding current student
        cursor.execute("SELECT id FROM students WHERE email = ? AND id != ?", (email, student_id))
        if cursor.fetchone():
            return jsonify({'error': f'Email "{email}" is already registered by another student.'}), 400

        # Update student record
        cursor.execute('''
            UPDATE students
            SET name = ?, roll_number = ?, email = ?, phone = ?, department = ?, gender = ?, gpa = ?, dob = ?
            WHERE id = ?
        ''', (name, roll_number, email, phone, department, gender, gpa, dob, student_id))
        conn.commit()

        cursor.execute("SELECT * FROM students WHERE id = ?", (student_id,))
        updated_student = dict(cursor.fetchone())
        return jsonify({'message': 'Student updated successfully!', 'student': updated_student})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/students/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    """Deletes a student record."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM students WHERE id = ?", (student_id,))
        if not cursor.fetchone():
            return jsonify({'error': 'Student not found'}), 404

        cursor.execute("DELETE FROM students WHERE id = ?", (student_id,))
        conn.commit()
        return jsonify({'message': 'Student deleted successfully!'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Computes summary statistics for dashboard metrics and visualizations."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Total Students
        cursor.execute("SELECT COUNT(*) FROM students")
        total_students = cursor.fetchone()[0]

        # Average GPA
        cursor.execute("SELECT AVG(gpa) FROM students")
        avg_gpa = cursor.fetchone()[0] or 0.0
        avg_gpa = round(avg_gpa, 2)

        # Department Distribution
        cursor.execute("SELECT department, COUNT(*) as count FROM students GROUP BY department")
        dept_dist = {row['department']: row['count'] for row in cursor.fetchall()}

        # Gender Distribution
        cursor.execute("SELECT gender, COUNT(*) as count FROM students GROUP BY gender")
        gender_dist = {row['gender']: row['count'] for row in cursor.fetchall()}

        # GPA brackets (e.g. < 3.0, 3.0-3.5, 3.5-4.0)
        cursor.execute('''
            SELECT 
                SUM(CASE WHEN gpa < 3.0 THEN 1 ELSE 0 END) as gpa_low,
                SUM(CASE WHEN gpa >= 3.0 AND gpa < 3.5 THEN 1 ELSE 0 END) as gpa_mid,
                SUM(CASE WHEN gpa >= 3.5 THEN 1 ELSE 0 END) as gpa_high
            FROM students
        ''')
        gpa_row = cursor.fetchone()
        gpa_dist = {
            'Under 3.0': gpa_row['gpa_low'] or 0,
            '3.0 - 3.5': gpa_row['gpa_mid'] or 0,
            '3.5 - 4.0': gpa_row['gpa_high'] or 0
        }

        return jsonify({
            'total_students': total_students,
            'avg_gpa': avg_gpa,
            'department_distribution': dept_dist,
            'gender_distribution': gender_dist,
            'gpa_distribution': gpa_dist
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
