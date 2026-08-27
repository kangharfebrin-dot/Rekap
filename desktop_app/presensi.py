"""
desktop_app/presensi.py
-----------------------
Logika bisnis untuk fitur presensi (mencatat kegiatan).
"""

from database import get_db


def check_status_hari_ini(user_id: int, today_str: str):
    """
    Mengecek apakah user sudah melakukan presensi hari ini.
    Mengembalikan dict data kegiatan terakhir, atau None.
    """
    conn = get_db()
    row = conn.execute(
        'SELECT * FROM presensi WHERE user_id = ? AND date = ? ORDER BY id DESC',
        (user_id, today_str)
    ).fetchone()
    conn.close()

    if row:
        return dict(row)
    return None


def catat_kegiatan(user_id: int, date: str, activity_title: str, time_in: str, time_out: str,
                   status: str, notes: str, location_in: str, activity_type: str, course_name: str = ''):
    """
    Menyimpan catatan kegiatan baru ke database.
    Mengembalikan (True, pesan_sukses) atau (False, pesan_error).
    """
    if not date or not activity_title or not time_in or not time_out:
        return False, "Tanggal, Judul Kegiatan, Jam Mulai, dan Jam Selesai wajib diisi!"

    conn = get_db()
    conn.execute('''
        INSERT INTO presensi (user_id, date, activity_title, time_in, time_out, status, notes, location_in, activity_type, course_name)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, date, activity_title, time_in, time_out, status, notes, location_in, activity_type, course_name))
    conn.commit()
    conn.close()

    return True, f"Kegiatan {activity_type} berhasil dicatat!"
