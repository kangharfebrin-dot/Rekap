"""
desktop_app/export.py
---------------------
Logika bisnis untuk mengekspor data ke file CSV.
"""

import csv
import os
from datetime import datetime
from database import get_db


def export_ke_csv(user_id: int, fullname: str, activity_type: str, month_filter: str = None, save_dir: str = '.'):
    """
    Mengekspor data ke file CSV di folder save_dir.
    Mengembalikan path file CSV yang berhasil dibuat, atau string kosong jika gagal.
    """
    conn = get_db()
    query = 'SELECT * FROM presensi WHERE user_id = ?'
    params = [user_id]

    if month_filter:
        query += ' AND date LIKE ?'
        params.append(f"{month_filter}%")
    if activity_type:
        query += ' AND activity_type = ?'
        params.append(activity_type)

    query += ' ORDER BY date ASC, time_in ASC'
    rows = conn.execute(query, params).fetchall()
    conn.close()

    filename_label = month_filter or datetime.now().strftime('%Y-%m')
    csv_filename = f"rekap_{fullname.replace(' ', '_')}_{filename_label}.csv"
    filepath = os.path.join(save_dir, csv_filename)

    try:
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['No', 'Tanggal', 'Judul Kegiatan', 'Jam Mulai', 'Jam Selesai', 'Metode/Status', 'Jenis', 'Nama Mata Kuliah', 'Catatan', 'Lokasi'])

            for i, r in enumerate(rows, start=1):
                writer.writerow([
                    i,
                    r['date'],
                    r['activity_title'],
                    r['time_in'],
                    r['time_out'],
                    r['status'],
                    r['activity_type'] if 'activity_type' in r.keys() else 'Magang',
                    r['course_name'] if 'course_name' in r.keys() else '',
                    r['notes'] or '',
                    r['location_in'] or ''
                ])
        return filepath
    except Exception as e:
        print("Error export CSV:", e)
        return ""
