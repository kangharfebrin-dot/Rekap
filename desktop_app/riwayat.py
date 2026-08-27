"""
desktop_app/riwayat.py
----------------------
Logika bisnis untuk mengambil data riwayat presensi, izin, dan statistik.
"""

from database import get_db


def get_statistik(user_id: int, month_str: str):
    """
    Mengambil data statistik presensi untuk bulan tertentu.
    month_str = format 'YYYY-MM'
    """
    conn = get_db()

    present = conn.execute('''
        SELECT COUNT(DISTINCT date) FROM presensi WHERE user_id = ? AND date LIKE ?
    ''', (user_id, f"{month_str}%")).fetchone()[0]

    wfh = conn.execute('''
        SELECT COUNT(DISTINCT date) FROM presensi
        WHERE user_id = ? AND status IN ('WFH', 'Daring') AND date LIKE ?
    ''', (user_id, f"{month_str}%")).fetchone()[0]

    wfo = conn.execute('''
        SELECT COUNT(DISTINCT date) FROM presensi
        WHERE user_id = ? AND status IN ('WFO', 'Tatap Muka') AND date LIKE ?
    ''', (user_id, f"{month_str}%")).fetchone()[0]

    izin = conn.execute('''
        SELECT COUNT(*) FROM izin
        WHERE user_id = ? AND status = 'Disetujui' AND start_date LIKE ?
    ''', (user_id, f"{month_str}%")).fetchone()[0]

    conn.close()
    return {
        'present_days': present,
        'wfh_days': wfh,
        'wfo_days': wfo,
        'izin_days': izin
    }


def get_riwayat_semua(user_id: int, month_filter: str = None):
    """
    Mengambil daftar presensi dan izin. Jika month_filter None, default ambil 100 terakhir.
    """
    conn = get_db()
    if month_filter:
        p_rows = conn.execute(
            'SELECT * FROM presensi WHERE user_id = ? AND date LIKE ? ORDER BY date DESC, time_in DESC LIMIT 100',
            (user_id, f"{month_filter}%")
        ).fetchall()
        i_rows = conn.execute(
            'SELECT * FROM izin WHERE user_id = ? AND start_date LIKE ? ORDER BY start_date DESC LIMIT 50',
            (user_id, f"{month_filter}%")
        ).fetchall()
    else:
        p_rows = conn.execute(
            'SELECT * FROM presensi WHERE user_id = ? ORDER BY date DESC, time_in DESC LIMIT 100',
            (user_id,)
        ).fetchall()
        i_rows = conn.execute(
            'SELECT * FROM izin WHERE user_id = ? ORDER BY start_date DESC LIMIT 50',
            (user_id,)
        ).fetchall()
    conn.close()
    
    return [dict(r) for r in p_rows], [dict(r) for r in i_rows]
