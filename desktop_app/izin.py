"""
desktop_app/izin.py
-------------------
Logika bisnis untuk fitur pengajuan izin.
"""

from database import get_db

def ajukan_izin(user_id: int, type_izin: str, start_date: str, end_date: str, reason: str, file_path: str = None):
    """
    Menyimpan permohonan izin baru ke database.
    """
    if not type_izin or not start_date or not end_date or not reason:
        return False, "Data tidak lengkap!"

    conn = get_db()
    conn.execute('''
        INSERT INTO izin (user_id, type, start_date, end_date, reason, file_path, status)
        VALUES (?, ?, ?, ?, ?, ?, 'Pending')
    ''', (user_id, type_izin, start_date, end_date, reason, file_path))
    conn.commit()
    conn.close()

    return True, "Pengajuan izin berhasil dikirim!"
