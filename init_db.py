#!/usr/bin/env python3
# ============================================================
# init_db.py - Initialize Database with Hashed Passwords
# Run this ONCE after setting up the SQL schema:
#   python3 init_db.py
# ============================================================

from werkzeug.security import generate_password_hash
from db import get_db


def init_database():
    """Sets up default admin and test student with hashed passwords."""
    conn = get_db()
    cursor = conn.cursor()

    # --------------------------------------------------------
    # Hash and set admin password
    # Default: admin / Admin@123
    # --------------------------------------------------------
    admin_password = generate_password_hash('Admin@123')
    cursor.execute("""
        INSERT INTO admins (username, password) VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE password = %s
    """, ('admin', admin_password, admin_password))

    # --------------------------------------------------------
    # Hash and set test student password
    # Default: TEST001 / Test@123
    # --------------------------------------------------------
    student_password = generate_password_hash('Test@123')
    cursor.execute("""
        INSERT INTO students (name, register_number, department, year, password)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE password = %s
    """, ('Test Student', 'TEST001', 'CSE', 2, student_password, student_password))

    conn.commit()
    cursor.close()
    conn.close()

    print("✅ Database initialized successfully!")
    print("   Admin login  → username: admin    | password: Admin@123")
    print("   Student test → reg_no: TEST001    | password: Test@123")
    print("\n   Access the app at: http://localhost:5000")
    print("   Admin panel  at: http://localhost:5000/admin/login")


if __name__ == '__main__':
    init_database()
