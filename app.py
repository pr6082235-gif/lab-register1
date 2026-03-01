#!/usr/bin/env python3
# ============================================================
# app.py - Main Flask Application
# Smart Lab PC Allocation & Attendance System
# ============================================================

from flask import (Flask, render_template, request, redirect,
                   url_for, session, jsonify, send_file)
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from functools import wraps
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from db import get_db
from config import Config

app = Flask(__name__)
app.secret_key = Config.SECRET_KEY
app.permanent_session_lifetime = timedelta(minutes=Config.SESSION_TIMEOUT)


# ============================================================
# DECORATORS - Route Protection
# ============================================================

def student_required(f):
    """Decorator: Ensures student is logged in before accessing route."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'student_reg' not in session:
            return redirect(url_for('student_login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Decorator: Ensures admin is logged in before accessing route."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_logged_in' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated


# ============================================================
# UTILITY FUNCTIONS
# ============================================================

def calculate_duration(login_time, logout_time):
    """Calculates and formats time difference as Xh Ym Zs."""
    diff = logout_time - login_time
    total_seconds = int(diff.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours}h {minutes}m {seconds}s"


def get_pc_stats():
    """Returns dict with total, available, occupied PC counts."""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT status, COUNT(*) as count FROM pcs GROUP BY status")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    stats = {'total': 40, 'available': 0, 'occupied': 0}
    for row in rows:
        if row['status'] == 'Available':
            stats['available'] = row['count']
        elif row['status'] == 'Occupied':
            stats['occupied'] = row['count']
    return stats


# ============================================================
# STUDENT ROUTES
# ============================================================

@app.route('/')
def index():
    """Root: redirect to student login."""
    return redirect(url_for('student_login'))


@app.route('/login', methods=['GET', 'POST'])
def student_login():
    """
    Student Login Page.
    GET:  Show login form (PC number read from ?pc=PC-XX in URL)
    POST: Validate credentials, check PC/student availability, create session
    """
    # Read PC number from URL parameter
    pc_number = request.args.get('pc', '').strip().upper()
    error = None

    if request.method == 'POST':
        register_number = request.form.get('register_number', '').strip().upper()
        password = request.form.get('password', '').strip()
        pc_number = request.form.get('pc_number', '').strip().upper()

        # Basic validation
        if not register_number or not password or not pc_number:
            error = "All fields are required."
        else:
            conn = get_db()
            cursor = conn.cursor(dictionary=True)

            try:
                # ── 1. Check student exists and is not blocked ──
                cursor.execute(
                    "SELECT * FROM students WHERE register_number = %s",
                    (register_number,)
                )
                student = cursor.fetchone()

                if not student:
                    error = "Register number not found."
                elif student['is_blocked']:
                    error = "Your account has been blocked. Contact the lab admin."
                elif not check_password_hash(student['password'], password):
                    error = "Incorrect password."
                else:
                    # ── 2. Check if student already logged in somewhere ──
                    cursor.execute(
                        "SELECT * FROM logs WHERE register_number = %s AND logout_time IS NULL",
                        (register_number,)
                    )
                    active_log = cursor.fetchone()
                    if active_log:
                        error = f"You are already logged in at {active_log['pc_number']}. Please logout first."
                    else:
                        # ── 3. Check if PC is available ──
                        cursor.execute(
                            "SELECT * FROM pcs WHERE pc_number = %s",
                            (pc_number,)
                        )
                        pc = cursor.fetchone()

                        if not pc:
                            error = f"PC '{pc_number}' not found in system."
                        elif pc['status'] == 'Occupied':
                            error = f"{pc_number} is currently occupied by another student."
                        else:
                            # ── 4. All checks passed → Log in student ──
                            login_time = datetime.now()

                            # Insert log entry
                            cursor.execute(
                                """INSERT INTO logs (register_number, pc_number, login_time)
                                   VALUES (%s, %s, %s)""",
                                (register_number, pc_number, login_time)
                            )

                            # Mark PC as Occupied
                            cursor.execute(
                                """UPDATE pcs SET status = 'Occupied', current_student = %s
                                   WHERE pc_number = %s""",
                                (register_number, pc_number)
                            )

                            conn.commit()

                            # Set session
                            session.permanent = True
                            session['student_reg'] = register_number
                            session['student_name'] = student['name']
                            session['pc_number'] = pc_number
                            session['login_time'] = login_time.isoformat()

                            return redirect(url_for('student_dashboard'))

            except Exception as e:
                conn.rollback()
                error = f"System error: {str(e)}"
            finally:
                cursor.close()
                conn.close()

    return render_template('student_login.html',
                           pc_number=pc_number,
                           error=error)


@app.route('/dashboard')
@student_required
def student_dashboard():
    """Student dashboard shown after successful login."""
    login_time = datetime.fromisoformat(session['login_time'])
    return render_template('student_dashboard.html',
                           student_name=session['student_name'],
                           register_number=session['student_reg'],
                           pc_number=session['pc_number'],
                           login_time=login_time.strftime('%I:%M %p'),
                           login_date=login_time.strftime('%d %B %Y'))


@app.route('/logout', methods=['POST'])
@student_required
def student_logout():
    """
    Student Logout.
    Records logout time, calculates duration, frees the PC.
    """
    register_number = session['student_reg']
    pc_number = session['pc_number']
    logout_time = datetime.now()

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    try:
        # Get active log for this student
        cursor.execute(
            """SELECT * FROM logs WHERE register_number = %s
               AND logout_time IS NULL ORDER BY login_time DESC LIMIT 1""",
            (register_number,)
        )
        log = cursor.fetchone()

        if log:
            duration = calculate_duration(log['login_time'], logout_time)

            # Update log with logout info
            cursor.execute(
                """UPDATE logs SET logout_time = %s, total_duration = %s
                   WHERE id = %s""",
                (logout_time, duration, log['id'])
            )

        # Free the PC
        cursor.execute(
            """UPDATE pcs SET status = 'Available', current_student = NULL
               WHERE pc_number = %s""",
            (pc_number,)
        )

        conn.commit()

    except Exception as e:
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

    # Clear session
    session.clear()
    return redirect(url_for('student_login'))


# ============================================================
# ADMIN ROUTES
# ============================================================

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page."""
    error = None

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admins WHERE username = %s", (username,))
        admin = cursor.fetchone()
        cursor.close()
        conn.close()

        if admin and check_password_hash(admin['password'], password):
            session['admin_logged_in'] = True
            session['admin_username'] = username
            return redirect(url_for('admin_dashboard'))
        else:
            error = "Invalid username or password."

    return render_template('admin_login.html', error=error)


@app.route('/admin/logout')
def admin_logout():
    """Admin logout - clears admin session."""
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    return redirect(url_for('admin_login'))


@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """
    Admin Dashboard.
    Shows PC grid, live occupancy, and current active students.
    """
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    # Get all PCs with their status
    cursor.execute("SELECT * FROM pcs ORDER BY pc_number")
    pcs = cursor.fetchall()

    # Get currently active sessions (students logged in)
    cursor.execute("""
        SELECT l.register_number, l.pc_number, l.login_time,
               s.name, s.department, s.year
        FROM logs l
        JOIN students s ON l.register_number = s.register_number
        WHERE l.logout_time IS NULL
        ORDER BY l.login_time
    """)
    active_sessions = cursor.fetchall()

    cursor.close()
    conn.close()

    stats = get_pc_stats()

    return render_template('admin_dashboard.html',
                           pcs=pcs,
                           active_sessions=active_sessions,
                           stats=stats)


@app.route('/admin/attendance')
@admin_required
def admin_attendance():
    """
    Attendance History Page.
    Supports filtering by date range.
    """
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    # Get filter parameters
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')

    query = """
        SELECT l.id, l.register_number, s.name, s.department, s.year,
               l.pc_number, l.login_time, l.logout_time, l.total_duration
        FROM logs l
        LEFT JOIN students s ON l.register_number = s.register_number
    """
    params = []

    if date_from and date_to:
        query += " WHERE DATE(l.login_time) BETWEEN %s AND %s"
        params = [date_from, date_to]
    elif date_from:
        query += " WHERE DATE(l.login_time) >= %s"
        params = [date_from]
    elif date_to:
        query += " WHERE DATE(l.login_time) <= %s"
        params = [date_to]

    query += " ORDER BY l.login_time DESC"

    cursor.execute(query, params)
    logs = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('admin_attendance.html',
                           logs=logs,
                           date_from=date_from,
                           date_to=date_to)


@app.route('/admin/students')
@admin_required
def admin_students():
    """Student management page - list all students."""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM students ORDER BY register_number")
    students = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_students.html', students=students)


@app.route('/admin/students/add', methods=['POST'])
@admin_required
def admin_add_student():
    """Add a new student to the system."""
    name = request.form.get('name', '').strip()
    register_number = request.form.get('register_number', '').strip().upper()
    department = request.form.get('department', '').strip()
    year = request.form.get('year', '').strip()
    password = request.form.get('password', '').strip()

    if not all([name, register_number, department, year, password]):
        return redirect(url_for('admin_students') + '?error=All fields required')

    hashed_password = generate_password_hash(password)
    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """INSERT INTO students (name, register_number, department, year, password)
               VALUES (%s, %s, %s, %s, %s)""",
            (name, register_number, department, int(year), hashed_password)
        )
        conn.commit()
        return redirect(url_for('admin_students') + '?success=Student added')
    except mysql.connector.IntegrityError:
        conn.rollback()
        return redirect(url_for('admin_students') + '?error=Register number already exists')
    finally:
        cursor.close()
        conn.close()


@app.route('/admin/students/edit/<int:student_id>', methods=['POST'])
@admin_required
def admin_edit_student(student_id):
    """Edit existing student information."""
    name = request.form.get('name', '').strip()
    department = request.form.get('department', '').strip()
    year = request.form.get('year', '').strip()
    new_password = request.form.get('password', '').strip()

    conn = get_db()
    cursor = conn.cursor()

    try:
        if new_password:
            # Update with new password
            hashed = generate_password_hash(new_password)
            cursor.execute(
                """UPDATE students SET name=%s, department=%s, year=%s, password=%s
                   WHERE id=%s""",
                (name, department, int(year), hashed, student_id)
            )
        else:
            # Update without changing password
            cursor.execute(
                """UPDATE students SET name=%s, department=%s, year=%s WHERE id=%s""",
                (name, department, int(year), student_id)
            )
        conn.commit()
        return redirect(url_for('admin_students') + '?success=Student updated')
    except Exception as e:
        conn.rollback()
        return redirect(url_for('admin_students') + f'?error={str(e)}')
    finally:
        cursor.close()
        conn.close()


@app.route('/admin/students/delete/<int:student_id>', methods=['POST'])
@admin_required
def admin_delete_student(student_id):
    """Delete a student from the system."""
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM students WHERE id = %s", (student_id,))
        conn.commit()
        return redirect(url_for('admin_students') + '?success=Student deleted')
    except Exception as e:
        conn.rollback()
        return redirect(url_for('admin_students') + f'?error={str(e)}')
    finally:
        cursor.close()
        conn.close()


@app.route('/admin/students/block/<int:student_id>', methods=['POST'])
@admin_required
def admin_toggle_block(student_id):
    """Toggle block/unblock status for a student."""
    conn = get_db()
    cursor = conn.cursor()
    try:
        # Toggle the is_blocked flag
        cursor.execute(
            "UPDATE students SET is_blocked = NOT is_blocked WHERE id = %s",
            (student_id,)
        )
        conn.commit()
        return redirect(url_for('admin_students') + '?success=Student status updated')
    except Exception as e:
        conn.rollback()
        return redirect(url_for('admin_students') + f'?error={str(e)}')
    finally:
        cursor.close()
        conn.close()


@app.route('/admin/export')
@admin_required
def admin_export():
    """
    Export attendance logs to Excel (.xlsx).
    Supports same date filters as attendance page.
    """
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')

    query = """
        SELECT l.id, l.register_number, s.name, s.department, s.year,
               l.pc_number, l.login_time, l.logout_time, l.total_duration
        FROM logs l
        LEFT JOIN students s ON l.register_number = s.register_number
    """
    params = []

    if date_from and date_to:
        query += " WHERE DATE(l.login_time) BETWEEN %s AND %s"
        params = [date_from, date_to]

    query += " ORDER BY l.login_time DESC"
    cursor.execute(query, params)
    logs = cursor.fetchall()
    cursor.close()
    conn.close()

    # ── Create Excel Workbook ──
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Attendance Report"

    # Header style
    header_fill = PatternFill(start_color='1a73e8', end_color='1a73e8', fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF', size=11)

    headers = ['#', 'Register No', 'Name', 'Department', 'Year',
               'PC Number', 'Login Time', 'Logout Time', 'Duration']

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    # Data rows
    for row_num, log in enumerate(logs, 2):
        ws.cell(row=row_num, column=1, value=log['id'])
        ws.cell(row=row_num, column=2, value=log['register_number'])
        ws.cell(row=row_num, column=3, value=log.get('name', 'N/A'))
        ws.cell(row=row_num, column=4, value=log.get('department', 'N/A'))
        ws.cell(row=row_num, column=5, value=log.get('year', 'N/A'))
        ws.cell(row=row_num, column=6, value=log['pc_number'])
        ws.cell(row=row_num, column=7,
                value=log['login_time'].strftime('%Y-%m-%d %H:%M:%S') if log['login_time'] else '')
        ws.cell(row=row_num, column=8,
                value=log['logout_time'].strftime('%Y-%m-%d %H:%M:%S') if log['logout_time'] else 'Active')
        ws.cell(row=row_num, column=9, value=log['total_duration'] or 'Active')

    # Auto-size columns
    for col in ws.columns:
        max_len = max((len(str(cell.value)) for cell in col if cell.value), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 30)

    # Save to buffer
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    filename = f"lab_attendance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return send_file(buffer,
                     as_attachment=True,
                     download_name=filename,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


@app.route('/api/pc_status')
@admin_required
def api_pc_status():
    """API endpoint: Returns live PC status as JSON (for auto-refresh)."""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT pc_number, status, current_student FROM pcs ORDER BY pc_number")
    pcs = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(pcs)


# ============================================================
# ERROR HANDLERS
# ============================================================

@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', code=404,
                           message="Page not found"), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('error.html', code=500,
                           message="Internal server error"), 500


# ============================================================
# RUN APPLICATION
# ============================================================
import os

port = int(os.environ.get("PORT", 5000))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=port)
