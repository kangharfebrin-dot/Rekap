"""
desktop_app/admin.py
--------------------
Logika bisnis khusus fungsi Admin / Pengelola di aplikasi Desktop.
"""

from database import get_db

def get_admin_stats():
    """Mengambil statistik keseluruhan untuk dashboard admin."""
    conn = get_db()
    total_users = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    pending_izin = conn.execute("SELECT COUNT(*) FROM izin WHERE status = 'Pending'").fetchone()[0]
    total_presensi = conn.execute('SELECT COUNT(*) FROM presensi').fetchone()[0]
    conn.close()
    return {
        'total_users': total_users,
        'pending_izin': pending_izin,
        'total_presensi': total_presensi
    }

from werkzeug.security import generate_password_hash

def get_all_users():
    """Mengambil daftar seluruh pengguna terdaftar (termasuk hash password)."""
    conn = get_db()
    rows = conn.execute('SELECT id, username, password, fullname, role, nip, email, phone FROM users ORDER BY id DESC').fetchall()
    conn.close()
    return [dict(r) for r in rows]

def admin_change_user_password(user_id: int, new_password: str):
    """Mereset/mengganti password pengguna oleh admin."""
    if not new_password or len(new_password.strip()) < 6:
        return False, "Password minimal 6 karakter!"
    
    hashed = generate_password_hash(new_password.strip())
    conn = get_db()
    conn.execute('UPDATE users SET password = ? WHERE id = ?', (hashed, user_id))
    conn.commit()
    conn.close()
    return True, "Password pengguna berhasil diperbarui!"

def delete_user_by_admin(user_id: int):
    """Menghapus akun pengguna beserta presensi & izin miliknya."""
    conn = get_db()
    conn.execute('DELETE FROM presensi WHERE user_id = ?', (user_id,))
    conn.execute('DELETE FROM izin WHERE user_id = ?', (user_id,))
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return True, "Pengguna berhasil dihapus!"

def get_all_izin():
    """Mengambil daftar seluruh pengajuan izin."""
    conn = get_db()
    rows = conn.execute('''
        SELECT i.*, u.fullname, u.username
        FROM izin i
        JOIN users u ON i.user_id = u.id
        ORDER BY i.id DESC
    ''').fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_izin_status(izin_id: int, status: str):
    """Mengubah status izin (Disetujui / Ditolak)."""
    conn = get_db()
    conn.execute('UPDATE izin SET status = ? WHERE id = ?', (status, izin_id))
    conn.commit()
    conn.close()
    return True, f"Status izin diubah menjadi {status}."

def get_all_presensi(month_filter: str = None):
    """Mengambil semua presensi dari seluruh pengguna (mode admin)."""
    conn = get_db()
    query = '''
        SELECT p.*, u.fullname, u.username, u.nip
        FROM presensi p
        JOIN users u ON p.user_id = u.id
    '''
    params = []
    if month_filter:
        query += ' WHERE p.date LIKE ?'
        params.append(f"{month_filter}%")
    query += ' ORDER BY p.date DESC, p.time_in DESC LIMIT 200'
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def export_all_to_csv(save_dir: str = '.', month_filter: str = None) -> str:
    """Ekspor semua data presensi seluruh pengguna ke file CSV."""
    import csv
    import os
    from datetime import datetime
    conn = get_db()
    query = '''
        SELECT p.*, u.fullname, u.nip
        FROM presensi p
        JOIN users u ON p.user_id = u.id
    '''
    params = []
    if month_filter:
        query += ' WHERE p.date LIKE ?'
        params.append(f"{month_filter}%")
    query += ' ORDER BY p.date ASC, p.time_in ASC'
    rows = conn.execute(query, params).fetchall()
    conn.close()

    label = month_filter or datetime.now().strftime('%Y-%m')
    filename = f"rekap_ADMIN_ALL_{label}.csv"
    filepath = os.path.join(save_dir, filename)
    try:
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['No', 'Nama', 'NIP/NIM', 'Tanggal', 'Judul Kegiatan', 'Jam Mulai', 'Jam Selesai', 'Metode', 'Jenis', 'Catatan', 'Lokasi'])
            for i, r in enumerate(rows, 1):
                writer.writerow([
                    i, r['fullname'], r['nip'] or '-', r['date'],
                    r['activity_title'], r['time_in'], r['time_out'], r['status'],
                    r.get('activity_type', 'Magang'), r.get('notes', ''), r.get('location_in', '')
                ])
        return filepath
    except Exception as e:
        print("Error admin export:", e)
        return ""

