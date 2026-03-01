# Smart Lab PC Allocation & Attendance System
## Complete Setup & User Guide

---

## 📁 Folder Structure

```
smart_lab/
├── app.py                  ← Main Flask application
├── config.py               ← Database & app configuration
├── db.py                   ← MySQL connection helper
├── init_db.py              ← One-time DB initialization script
├── requirements.txt        ← Python dependencies
├── database.sql            ← SQL schema (run first)
├── README.md               ← This file
│
├── templates/
│   ├── base.html           ← Base layout
│   ├── student_login.html  ← Student login page
│   ├── student_dashboard.html ← Active session page
│   ├── admin_login.html    ← Admin login
│   ├── admin_sidebar.html  ← Sidebar partial
│   ├── admin_dashboard.html ← PC grid + live stats
│   ├── admin_attendance.html ← Attendance history
│   ├── admin_students.html ← Student management
│   └── error.html          ← 404/500 error pages
│
└── static/
    ├── css/style.css       ← All styles
    └── js/main.js          ← Common JavaScript
```

---

## ⚙️ Step-by-Step Setup

### 1. Install Prerequisites

**On Ubuntu/Linux:**
```bash
sudo apt update
sudo apt install python3 python3-pip mysql-server -y
sudo systemctl start mysql
```

**On Windows:**
- Download Python 3.10+ from python.org
- Download MySQL Community Server from dev.mysql.com

---

### 2. Clone / Copy Project Files

```bash
# Place all files in a directory, e.g.:
/home/user/smart_lab/
```

---

### 3. Install Python Dependencies

```bash
cd smart_lab
pip3 install -r requirements.txt
```

---

### 4. Setup MySQL Database

**Login to MySQL:**
```bash
mysql -u root -p
```

**Run the SQL script:**
```sql
SOURCE /path/to/smart_lab/database.sql;
-- OR paste contents manually
```

Or from terminal:
```bash
mysql -u root -p < database.sql
```

---

### 5. Configure Database Credentials

Edit `config.py`:
```python
DB_HOST     = 'localhost'
DB_PORT     = 3306
DB_USER     = 'root'          # Your MySQL username
DB_PASSWORD = 'yourpassword'  # Your MySQL password
DB_NAME     = 'smart_lab'
```

Also change the secret key:
```python
SECRET_KEY = 'your-very-long-random-secret-key-here'
```

---

### 6. Initialize Admin & Test Accounts

```bash
python3 init_db.py
```

This creates:
| Role    | Username/RegNo | Password  |
|---------|---------------|-----------|
| Admin   | admin         | Admin@123 |
| Student | TEST001       | Test@123  |

---

### 7. Run the Application

```bash
python3 app.py
```

The server starts at: **http://0.0.0.0:5000**

From any PC on the LAN, access: **http://[SERVER-IP]:5000**

---

## 🖥️ LAN Setup for 40 PCs

### Finding the Server IP

```bash
# Linux
ip addr show | grep inet

# Windows
ipconfig
```

Example server IP: `192.168.1.100`

### Setting Up Each Student PC

On each PC, create a browser shortcut with the URL:
```
http://192.168.1.100:5000/login?pc=PC-01
```

Replace `PC-01` with the appropriate PC number (PC-01 to PC-40).

**Shortcut ideas:**
- Set as homepage in browser
- Create desktop shortcut
- Use Windows startup script to open browser with the URL

### Making the Script Auto-Open on Windows

Create a `.bat` file on each PC:
```batch
@echo off
start chrome "http://192.168.1.100:5000/login?pc=PC-01"
```
Replace `PC-01` with the correct number and set it to run at startup.

---

## 🔗 URL Reference

| URL | Description |
|-----|-------------|
| `/login?pc=PC-01` | Student login for PC-01 |
| `/dashboard` | Student active session |
| `/logout` | Student logout (POST) |
| `/admin/login` | Admin login |
| `/admin/dashboard` | Admin main dashboard |
| `/admin/attendance` | Attendance history |
| `/admin/students` | Student management |
| `/admin/export` | Download Excel report |

---

## 👤 Admin Features

### Dashboard
- Live grid of all 40 PCs (green = available, red = occupied)
- Real-time active session counter
- Live duration timers for all active sessions
- Auto-refreshes every 30 seconds

### Attendance
- View complete history of all lab sessions
- Filter by date range
- Export to Excel (styled, formatted)

### Student Management
- Add new students
- Edit student info or reset password
- Block/Unblock students
- Delete students

---

## 🔒 Security Features

- Passwords stored as bcrypt hashes (Werkzeug)
- Prevents duplicate login (one session per student)
- Prevents double booking of PCs
- Blocked students cannot login
- Session-based authentication
- Admin and student sessions are separate

---

## 🔧 Troubleshooting

**Cannot connect to MySQL:**
```bash
sudo systemctl start mysql
# Check credentials in config.py
```

**Port 5000 already in use:**
```bash
# Find and kill the process
lsof -i :5000
kill -9 [PID]
```

**Run on port 80 (no port in URL):**
```python
# In app.py, change:
app.run(host='0.0.0.0', port=80, debug=False)
# Note: May need sudo on Linux for port 80
```

**Student PC can't reach server:**
```bash
# Check firewall on server
sudo ufw allow 5000
# Or for Windows Firewall — allow port 5000 inbound
```

---

## 📊 Database Structure

```sql
students   → id, name, register_number, department, year, password, is_blocked
pcs        → id, pc_number, status, current_user
logs       → id, register_number, pc_number, login_time, logout_time, total_duration
admins     → id, username, password
```

---

## 🚀 Production Deployment Tips

1. Set `debug=False` in `app.py` (already done)
2. Use a WSGI server like Gunicorn:
   ```bash
   pip3 install gunicorn
   gunicorn -w 2 -b 0.0.0.0:5000 app:app
   ```
3. Set up as a systemd service for auto-start
4. Use a strong SECRET_KEY in config.py
5. Restrict MySQL user permissions to only the smart_lab database

---

## 📞 Support

For issues, check:
1. MySQL service is running
2. `config.py` credentials are correct
3. `database.sql` was executed successfully
4. `init_db.py` was run after SQL setup
5. All `requirements.txt` packages are installed
