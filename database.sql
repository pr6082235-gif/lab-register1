-- ============================================================
-- Smart Lab PC Allocation & Attendance System
-- Database Setup Script
-- Run this script in MySQL to create the database
-- ============================================================

CREATE DATABASE IF NOT EXISTS smart_lab;
USE smart_lab;

-- ============================================================
-- Students Table: Stores all registered student information
-- ============================================================
CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    register_number VARCHAR(20) NOT NULL UNIQUE,
    department VARCHAR(50) NOT NULL,
    year INT NOT NULL,
    password VARCHAR(255) NOT NULL,       -- Stores hashed password
    is_blocked TINYINT(1) DEFAULT 0,      -- 0 = Active, 1 = Blocked
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- PCs Table: Tracks all 40 PCs and their current status
-- ============================================================
CREATE TABLE IF NOT EXISTS pcs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pc_number VARCHAR(10) NOT NULL UNIQUE,
    status ENUM('Available', 'Occupied') DEFAULT 'Available',
    current_user VARCHAR(20) DEFAULT NULL  -- Register number of current user
);

-- ============================================================
-- Logs Table: Complete attendance and usage history
-- ============================================================
CREATE TABLE IF NOT EXISTS logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    register_number VARCHAR(20) NOT NULL,
    pc_number VARCHAR(10) NOT NULL,
    login_time DATETIME NOT NULL,
    logout_time DATETIME DEFAULT NULL,
    total_duration VARCHAR(20) DEFAULT NULL,  -- Stored as "Xh Ym Zs"
    INDEX idx_register (register_number),
    INDEX idx_date (login_time)
);

-- ============================================================
-- Admin Table: Admin credentials
-- ============================================================
CREATE TABLE IF NOT EXISTS admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL
);

-- ============================================================
-- Insert all 40 PCs (PC-01 to PC-40)
-- ============================================================
INSERT IGNORE INTO pcs (pc_number, status) VALUES
('PC-01', 'Available'), ('PC-02', 'Available'), ('PC-03', 'Available'),
('PC-04', 'Available'), ('PC-05', 'Available'), ('PC-06', 'Available'),
('PC-07', 'Available'), ('PC-08', 'Available'), ('PC-09', 'Available'),
('PC-10', 'Available'), ('PC-11', 'Available'), ('PC-12', 'Available'),
('PC-13', 'Available'), ('PC-14', 'Available'), ('PC-15', 'Available'),
('PC-16', 'Available'), ('PC-17', 'Available'), ('PC-18', 'Available'),
('PC-19', 'Available'), ('PC-20', 'Available'), ('PC-21', 'Available'),
('PC-22', 'Available'), ('PC-23', 'Available'), ('PC-24', 'Available'),
('PC-25', 'Available'), ('PC-26', 'Available'), ('PC-27', 'Available'),
('PC-28', 'Available'), ('PC-29', 'Available'), ('PC-30', 'Available'),
('PC-31', 'Available'), ('PC-32', 'Available'), ('PC-33', 'Available'),
('PC-34', 'Available'), ('PC-35', 'Available'), ('PC-36', 'Available'),
('PC-37', 'Available'), ('PC-38', 'Available'), ('PC-39', 'Available'),
('PC-40', 'Available');

-- ============================================================
-- Insert default admin (username: admin, password: admin123)
-- Password will be updated with hash when app first runs
-- ============================================================
INSERT IGNORE INTO admins (username, password) VALUES
('admin', 'CHANGE_ON_FIRST_RUN');

-- ============================================================
-- Sample student data for testing
-- ============================================================
-- Passwords will be hashed by the application
-- Default test password for all: Test@123
INSERT IGNORE INTO students (name, register_number, department, year, password) VALUES
('Test Student', 'TEST001', 'CSE', 2, 'CHANGE_ON_FIRST_RUN');

-- Run this after setting up: python3 init_db.py
