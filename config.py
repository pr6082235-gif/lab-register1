# ============================================================
# config.py - Application Configuration
# Edit DB credentials before running
# ============================================================

class Config:
    # Flask secret key for session management
    # CHANGE THIS to a long random string in production!
    SECRET_KEY = 'smartlab_secret_key_change_in_production_2024'

    # --------------------------------------------------------
    # MySQL Database Configuration
    # Update these with your MySQL credentials
    # --------------------------------------------------------
    DB_HOST = 'localhost'
    DB_PORT = 3306
    DB_USER = 'root'          # Your MySQL username
    DB_PASSWORD = 'yourpassword'  # Your MySQL password
    DB_NAME = 'smart_lab'

    # Session lifetime in minutes
    SESSION_TIMEOUT = 480  # 8 hours (full lab day)

    # Lab configuration
    TOTAL_PCS = 40
