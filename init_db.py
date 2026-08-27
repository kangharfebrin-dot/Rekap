import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = 'attendance.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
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
    )
    ''')
    
    # Create Presensi Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS presensi (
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
    )
    ''')
    
    # Create Izin Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS izin (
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
    )
    ''')
    
    # Create Templates Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS templates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        filename TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Check if admin user exists, if not seed it
    cursor.execute("SELECT id FROM users WHERE username = 'admin'")
    admin_exists = cursor.fetchone()
    
    if not admin_exists:
        hashed_password = generate_password_hash('admin123')
        cursor.execute('''
        INSERT INTO users (username, password, fullname, role, nip, email, phone, profile_pic)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('admin', hashed_password, 'Admin', 'Staf Fakultas', '198706122015041001', 'admin@fakultas.univ.ac.id', '081234567890', 'admin_avatar.svg'))
        print("Admin user seeded successfully!")
        
    # Check if templates table has data, if not seed it
    cursor.execute("SELECT COUNT(*) FROM templates")
    template_count = cursor.fetchone()[0]
    
    if template_count == 0:
        templates_data = [
            ('Template Surat Sakit.docx', 'Digunakan untuk mengajukan izin sakit dengan surat keterangan dokter.', 'template_surat_sakit.docx'),
            ('Template Surat Izin Keperluan Pribadi.docx', 'Digunakan untuk mengajukan izin keperluan keluarga atau mendesak.', 'template_izin_pribadi.docx'),
            ('Template Surat Perjalanan Dinas.docx', 'Digunakan untuk perjalanan dinas atau tugas luar fakultas.', 'template_surat_tugas.docx')
        ]
        cursor.executemany('''
        INSERT INTO templates (name, description, filename)
        VALUES (?, ?, ?)
        ''', templates_data)
        print("Templates metadata seeded successfully!")
        
    # Check and add new columns if they do not exist (migration)
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'academic_status' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN academic_status TEXT DEFAULT 'Magang'")
        print("Added academic_status column to users table.")
    if 'course_name' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN course_name TEXT")
        print("Added course_name column to users table.")
        
    cursor.execute("PRAGMA table_info(presensi)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'activity_type' not in columns:
        cursor.execute("ALTER TABLE presensi ADD COLUMN activity_type TEXT DEFAULT 'Magang'")
        print("Added activity_type column to presensi table.")
    if 'course_name' not in columns:
        cursor.execute("ALTER TABLE presensi ADD COLUMN course_name TEXT")
        print("Added course_name column to presensi table.")
        
    conn.commit()
    conn.close()
    
    # Create folders for uploads and templates if not exists
    os.makedirs('static/uploads/avatars', exist_ok=True)
    os.makedirs('static/uploads/documents', exist_ok=True)
    os.makedirs('static/templates', exist_ok=True)
    
    # Create dummy template files so download doesn't fail
    dummy_files = ['template_surat_sakit.docx', 'template_izin_pribadi.docx', 'template_surat_tugas.docx']
    for file in dummy_files:
        path = os.path.join('static/templates', file)
        if not os.path.exists(path):
            with open(path, 'w') as f:
                f.write(f"Ini adalah isi file dummy untuk {file}. Silakan ganti dengan template dokumen asli Anda.")
            print(f"Created dummy template file: {file}")

if __name__ == '__main__':
    init_db()
