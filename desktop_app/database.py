"""
desktop_app/database.py
-----------------------
Modul koneksi dan inisialisasi database SQLite untuk versi desktop.
Digunakan oleh semua modul lain di aplikasi desktop ini.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'attendance.db')


def get_db():
    """Membuat dan mengembalikan koneksi database SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Memastikan semua tabel tersedia di database. Dijalankan saat startup."""
    conn = get_db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        fullname TEXT NOT NULL,
        role TEXT NOT NULL,
        nip TEXT,
        email TEXT,
        phone TEXT,
        profile_pic TEXT DEFAULT 'default_avatar.svg',
        academic_status TEXT DEFAULT 'Magang',
        course_name TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS presensi (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        activity_title TEXT NOT NULL,
        time_in TEXT NOT NULL,
        time_out TEXT NOT NULL,
        status TEXT NOT NULL,
        notes TEXT,
        location_in TEXT,
        activity_type TEXT DEFAULT 'Magang',
        course_name TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS izin (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        type TEXT NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        reason TEXT NOT NULL,
        file_path TEXT,
        status TEXT DEFAULT 'Pending',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')

    conn.commit()
    conn.close()
