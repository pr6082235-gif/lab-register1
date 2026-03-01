# ============================================================
# db.py - Database Connection Helper
# Provides a reusable MySQL connection function
# ============================================================

import mysql.connector
from config import Config


def get_db():
    """
    Returns a new MySQL database connection.
    Call this at the start of each route that needs DB access.
    Always close the connection after use.
    """
    conn = mysql.connector.connect(
    host=Config.DB_HOST,
    port=Config.DB_PORT,
    user=Config.DB_USER,
    password="pandi2006",
    database="lab_management",
    autocommit=False
)
    return conn
