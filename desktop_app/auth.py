"""
desktop_app/auth.py
-------------------
Modul logika autentikasi untuk versi desktop.
"""

from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db


def login_user(username: str, password: str):
    """
    Memverifikasi kredensial pengguna.
    Mengembalikan dict data user jika berhasil, atau (None, error_msg) jika gagal.
    """
    if not username or not password:
        return None, "Username dan password tidak boleh kosong!"

    conn = get_db()
    user = conn.execute(
        'SELECT * FROM users WHERE username = ?', (username,)
    ).fetchone()
    conn.close()

    if user and check_password_hash(user['password'], password):
        return dict(user), None
    return None, "Username atau Password salah!"


def register_user(username: str, password: str, fullname: str, role: str,
                  nip: str = '', email: str = '', phone: str = ''):
    """
    Mendaftarkan pengguna baru ke database.
    Mengembalikan (True, pesan_sukses) atau (False, pesan_error).
    """
    if not username or not password or not fullname:
        return False, "Username, Password, dan Nama Lengkap wajib diisi!"
    if len(password) < 6:
        return False, "Password harus minimal 6 karakter!"
    if role not in ['Staf Fakultas', 'Mahasiswa Magang']:
        return False, "Peran tidak valid!"

    conn = get_db()
    existing = conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
    if existing:
        conn.close()
        return False, "Username sudah terdaftar!"

    hashed = generate_password_hash(password)
    conn.execute('''
        INSERT INTO users (username, password, fullname, role, nip, email, phone, profile_pic, academic_status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'default_avatar.svg', 'Magang')
    ''', (username, hashed, fullname, role, nip, email, phone))
    conn.commit()
    conn.close()
    return True, "Registrasi berhasil!"


def reset_password_user(username: str, verifier: str, new_password: str):
    """
    Mereset password pengguna jika Username dan Email/NIP cocok.
    Mengembalikan (True, pesan_sukses) atau (False, pesan_error).
    """
    if not username or not verifier or not new_password:
        return False, "Semua bidang wajib diisi!"
    if len(new_password) < 6:
        return False, "Password baru harus minimal 6 karakter!"

    conn = get_db()
    user = conn.execute(
        'SELECT * FROM users WHERE username = ? AND (email = ? OR nip = ?)',
        (username, verifier, verifier)
    ).fetchone()

    if not user:
        conn.close()
        return False, "Username dan Email/NIP tidak cocok!"

    hashed = generate_password_hash(new_password)
    conn.execute('UPDATE users SET password = ? WHERE id = ?', (hashed, user['id']))
    conn.commit()
    conn.close()
    return True, "Password berhasil diperbarui! Silakan login kembali."
