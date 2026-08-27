import os
import csv
import io
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory, send_file, make_response
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from init_db import init_db

# Ensure Database & initial seed data are initialized automatically on startup
init_db()

app = Flask(__name__)
app.secret_key = 'attendance_pwa_rekap_key_secure'

DB_PATH = 'attendance.db'
UPLOAD_AVATAR_DIR = 'static/uploads/avatars'
UPLOAD_DOC_DIR = 'static/uploads/documents'
ALLOWED_EXTENSIONS_IMG = {'png', 'jpg', 'jpeg', 'gif', 'svg'}
ALLOWED_EXTENSIONS_DOC = {'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'}

os.makedirs(UPLOAD_AVATAR_DIR, exist_ok=True)
os.makedirs(UPLOAD_DOC_DIR, exist_ok=True)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

# ----------------- WEB ROUTES -----------------

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['fullname'] = user['fullname']
            return redirect(url_for('index'))
        else:
            error = 'Username atau Password salah!'
            
    return render_template('login.html', error=error)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('index'))
        
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        fullname = request.form.get('fullname')
        role = request.form.get('role', 'Staf Fakultas')
        nip = request.form.get('nip')
        email = request.form.get('email')
        phone = request.form.get('phone')
        
        if not username or not password or not fullname:
            error = 'Username, Password, dan Nama Lengkap wajib diisi!'
        elif len(password) < 6:
            error = 'Password harus minimal 6 karakter!'
        elif role not in ['Staf Fakultas', 'Mahasiswa Magang']:
            error = 'Peran pengguna tidak valid!'
        else:
            conn = get_db()
            existing = conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
            if existing:
                error = 'Username sudah terdaftar! Pilih username lain.'
                conn.close()
            else:
                hashed = generate_password_hash(password)
                conn.execute('''
                    INSERT INTO users (username, password, fullname, role, nip, email, phone, profile_pic, academic_status, course_name)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'default_avatar.svg', 'Magang', NULL)
                ''', (username, hashed, fullname, role, nip, email, phone))
                conn.commit()
                conn.close()
                return render_template('login.html', success='Registrasi berhasil! Silakan masuk menggunakan akun baru Anda.')
                
    return render_template('register.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    if 'user_id' in session:
        return redirect(url_for('index'))
        
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        verifier = request.form.get('verifier')  # Email or NIP
        new_password = request.form.get('new_password')
        
        if not username or not verifier or not new_password:
            error = 'Semua bidang wajib diisi!'
        elif len(new_password) < 6:
            error = 'Password baru harus minimal 6 karakter!'
        else:
            conn = get_db()
            user = conn.execute(
                'SELECT * FROM users WHERE username = ? AND (email = ? OR nip = ?)',
                (username, verifier, verifier)
            ).fetchone()
            
            if not user:
                conn.close()
                error = 'Username dan Email/NIP tidak cocok!'
            else:
                hashed = generate_password_hash(new_password)
                conn.execute('UPDATE users SET password = ? WHERE id = ?', (hashed, user['id']))
                conn.commit()
                conn.close()
                return render_template('login.html', success='Password berhasil diperbarui! Silakan login dengan password baru.')
                
    return render_template('reset_password.html', error=error)

# ----------------- API ENDPOINTS -----------------

@app.route('/api/user_info', methods=['GET'])
def user_info():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db()
    user = conn.execute('SELECT fullname, role, nip, email, phone, profile_pic, academic_status, course_name FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    
    if user:
        return jsonify({
            'fullname': user['fullname'],
            'role': user['role'],
            'nip': user['nip'] or '',
            'email': user['email'] or '',
            'phone': user['phone'] or '',
            'profile_pic': user['profile_pic'] or 'default_avatar.svg',
            'academic_status': user['academic_status'] or 'Magang',
            'course_name': user['course_name'] or ''
        })
    return jsonify({'error': 'User not found'}), 404

@app.route('/api/presensi/status', methods=['GET'])
def presensi_status():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    today = datetime.now().strftime('%Y-%m-%d')
    conn = get_db()
    rows = conn.execute('SELECT * FROM presensi WHERE user_id = ? AND date = ? ORDER BY id DESC', (session['user_id'], today)).fetchall()
    conn.close()
    
    if rows:
        last_row = rows[0]
        return jsonify({
            'has_checked_in': True,
            'activities_count': len(rows),
            'last_activity': {
                'activity_title': last_row['activity_title'],
                'time_in': last_row['time_in'],
                'time_out': last_row['time_out'],
                'status': last_row['status'],
                'notes': last_row['notes']
            }
        })
    else:
        return jsonify({
            'has_checked_in': False,
            'activities_count': 0
        })

@app.route('/api/presensi/checkin', methods=['POST'])
def presensi_checkin():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json() or {}
    date = data.get('date')
    activity_title = data.get('activity_title')
    time_in = data.get('time_in')
    time_out = data.get('time_out')
    status = data.get('status', 'WFO')
    notes = data.get('notes', '')
    lat = data.get('latitude', '')
    lon = data.get('longitude', '')
    activity_type = data.get('activity_type', 'Magang')  # 'Magang' atau 'Kuliah'
    course_name = data.get('course_name', '')
    location = f"{lat},{lon}" if lat and lon else "Lokasi tidak terdeteksi"
    
    if not date or not activity_title or not time_in or not time_out:
        return jsonify({'error': 'Tanggal, Judul Kegiatan, Jam Mulai, dan Jam Selesai wajib diisi!'}), 400
        
    conn = get_db()
    
    conn.execute('''
        INSERT INTO presensi (user_id, date, activity_title, time_in, time_out, status, notes, location_in, activity_type, course_name)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (session['user_id'], date, activity_title, time_in, time_out, status, notes, location, activity_type, course_name))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': f'Kegiatan {activity_type} berhasil dicatat!'})

@app.route('/api/presensi/activities', methods=['GET'])
def get_activities():
    """Ambil semua kegiatan user, bisa difilter by activity_type"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    activity_type = request.args.get('type')  # 'Magang' atau 'Kuliah', opsional
    
    conn = get_db()
    
    if activity_type:
        rows = conn.execute(
            'SELECT * FROM presensi WHERE user_id = ? AND activity_type = ? ORDER BY date DESC, time_in DESC',
            (session['user_id'], activity_type)
        ).fetchall()
    else:
        rows = conn.execute(
            'SELECT * FROM presensi WHERE user_id = ? ORDER BY date DESC, time_in DESC',
            (session['user_id'],)
        ).fetchall()
    conn.close()
    
    result = []
    for r in rows:
        result.append({
            'id': r['id'],
            'date': r['date'],
            'activity_title': r['activity_title'],
            'time_in': r['time_in'],
            'time_out': r['time_out'],
            'status': r['status'],
            'notes': r['notes'] or '',
            'location_in': r['location_in'] or '',
            'activity_type': r['activity_type'] if 'activity_type' in r.keys() else 'Magang',
            'course_name': r['course_name'] if 'course_name' in r.keys() else ''
        })
    return jsonify(result)

@app.route('/api/presensi/<int:record_id>', methods=['PUT', 'DELETE'])
def manage_activity(record_id):
    """Edit atau hapus catatan kegiatan"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db()
    # Pastikan record milik user yang login
    row = conn.execute('SELECT * FROM presensi WHERE id = ? AND user_id = ?', (record_id, session['user_id'])).fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Catatan tidak ditemukan!'}), 404
    
    if request.method == 'DELETE':
        conn.execute('DELETE FROM presensi WHERE id = ?', (record_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Catatan berhasil dihapus!'})
    
    # PUT - Update
    data = request.get_json() or {}
    date = data.get('date', row['date'])
    activity_title = data.get('activity_title', row['activity_title'])
    time_in = data.get('time_in', row['time_in'])
    time_out = data.get('time_out', row['time_out'])
    status = data.get('status', row['status'])
    notes = data.get('notes', row['notes'] or '')
    course_name = data.get('course_name', '')
    
    if not activity_title or not time_in or not time_out:
        conn.close()
        return jsonify({'error': 'Judul, Jam Mulai, dan Jam Selesai wajib diisi!'}), 400
    
    conn.execute('''
        UPDATE presensi SET date=?, activity_title=?, time_in=?, time_out=?, status=?, notes=?, course_name=?
        WHERE id=?
    ''', (date, activity_title, time_in, time_out, status, notes, course_name, record_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Catatan berhasil diperbarui!'})

@app.route('/api/izin', methods=['GET', 'POST'])
def handle_izin():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    if request.method == 'GET':
        conn = get_db()
        rows = conn.execute('SELECT * FROM izin WHERE user_id = ? ORDER BY id DESC', (session['user_id'],)).fetchall()
        conn.close()
        
        result = []
        for r in rows:
            result.append({
                'id': r['id'],
                'type': r['type'],
                'start_date': r['start_date'],
                'end_date': r['end_date'],
                'reason': r['reason'],
                'file_path': r['file_path'] or '',
                'status': r['status'],
                'created_at': r['created_at']
            })
        return jsonify(result)
        
    # POST - Submit permission
    type_izin = request.form.get('type')
    start_date = request.form.get('start_date')
    end_date = request.form.get('end_date')
    reason = request.form.get('reason')
    
    if not type_izin or not start_date or not end_date or not reason:
        return jsonify({'error': 'Data tidak lengkap!'}), 400
        
    file_path = None
    if 'file' in request.files:
        file = request.files['file']
        if file and file.filename != '':
            if not allowed_file(file.filename, ALLOWED_EXTENSIONS_DOC):
                return jsonify({'error': 'Format file tidak diizinkan! Gunakan PDF, DOC, DOCX, JPG, atau PNG.'}), 400
            filename = secure_filename(f"{session['user_id']}_{int(datetime.now().timestamp())}_{file.filename}")
            file.save(os.path.join(UPLOAD_DOC_DIR, filename))
            file_path = f"/static/uploads/documents/{filename}"
            
    conn = get_db()
    conn.execute('''
        INSERT INTO izin (user_id, type, start_date, end_date, reason, file_path, status)
        VALUES (?, ?, ?, ?, ?, ?, 'Pending')
    ''', (session['user_id'], type_izin, start_date, end_date, reason, file_path))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Pengajuan izin berhasil dikirim!'})

@app.route('/api/riwayat', methods=['GET'])
def get_riwayat():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    month_filter = request.args.get('month')  # Format: YYYY-MM
    
    conn = get_db()
    if month_filter:
        presensi_rows = conn.execute(
            'SELECT * FROM presensi WHERE user_id = ? AND date LIKE ? ORDER BY date DESC, time_in DESC LIMIT 100',
            (session['user_id'], f"{month_filter}%")
        ).fetchall()
        izin_rows = conn.execute(
            'SELECT * FROM izin WHERE user_id = ? AND start_date LIKE ? ORDER BY start_date DESC LIMIT 50',
            (session['user_id'], f"{month_filter}%")
        ).fetchall()
    else:
        # Default: current month
        today_month = datetime.now().strftime('%Y-%m')
        presensi_rows = conn.execute(
            'SELECT * FROM presensi WHERE user_id = ? AND date LIKE ? ORDER BY date DESC, time_in DESC LIMIT 100',
            (session['user_id'], f"{today_month}%")
        ).fetchall()
        izin_rows = conn.execute(
            'SELECT * FROM izin WHERE user_id = ? AND start_date LIKE ? ORDER BY start_date DESC LIMIT 50',
            (session['user_id'], f"{today_month}%")
        ).fetchall()
    conn.close()
    
    presensi_list = []
    for r in presensi_rows:
        presensi_list.append({
            'type': 'Presensi',
            'date': r['date'],
            'activity_title': r['activity_title'],
            'time_in': r['time_in'],
            'time_out': r['time_out'],
            'status': r['status'],
            'notes': r['notes'] or '-'
        })
        
    izin_list = []
    for r in izin_rows:
        izin_list.append({
            'type': 'Izin',
            'date_range': f"{r['start_date']} s/d {r['end_date']}",
            'start_date': r['start_date'],
            'status_izin': r['type'],
            'reason': r['reason'],
            'status': r['status'],
            'file_path': r['file_path'] or ''
        })
        
    return jsonify({
        'presensi': presensi_list,
        'izin': izin_list
    })

@app.route('/api/export', methods=['GET'])
def export_data():
    """Ekspor data presensi ke format CSV."""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    month_filter = request.args.get('month')  # YYYY-MM, opsional
    activity_type = request.args.get('type')  # Magang / Kuliah, opsional

    conn = get_db()
    query = 'SELECT * FROM presensi WHERE user_id = ?'
    params = [session['user_id']]

    if month_filter:
        query += ' AND date LIKE ?'
        params.append(f"{month_filter}%")
    if activity_type:
        query += ' AND activity_type = ?'
        params.append(activity_type)

    query += ' ORDER BY date ASC, time_in ASC'
    rows = conn.execute(query, params).fetchall()

    user_row = conn.execute('SELECT fullname FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()

    fullname = user_row['fullname'] if user_row else 'Pengguna'

    output = io.StringIO()
    writer = csv.writer(output)

    # Header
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

    output.seek(0)
    filename_label = month_filter or datetime.now().strftime('%Y-%m')
    csv_filename = f"rekap_{fullname.replace(' ', '_')}_{filename_label}.csv"

    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename="{csv_filename}"'
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    return response

@app.route('/api/templates', methods=['GET'])
def get_templates():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    conn = get_db()
    rows = conn.execute('SELECT * FROM templates ORDER BY name ASC').fetchall()
    conn.close()
    
    result = []
    for r in rows:
        result.append({
            'id': r['id'],
            'name': r['name'],
            'description': r['description'],
            'filename': r['filename']
        })
    return jsonify(result)

@app.route('/api/profile/update', methods=['POST'])
def profile_update():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    fullname = request.form.get('fullname')
    nip = request.form.get('nip')
    email = request.form.get('email')
    phone = request.form.get('phone')
    
    if not fullname:
        return jsonify({'error': 'Nama Lengkap wajib diisi!'}), 400
        
    avatar_filename = None
    if 'avatar' in request.files:
        file = request.files['avatar']
        if file and file.filename != '' and allowed_file(file.filename, ALLOWED_EXTENSIONS_IMG):
            # clean old avatar from disk if possible (except default)
            conn = get_db()
            curr = conn.execute('SELECT profile_pic FROM users WHERE id = ?', (session['user_id'],)).fetchone()
            if curr and curr['profile_pic'] not in ('default_avatar.svg', 'admin_avatar.svg'):
                old_path = os.path.join(UPLOAD_AVATAR_DIR, curr['profile_pic'])
                if os.path.exists(old_path):
                    try:
                        os.remove(old_path)
                    except:
                        pass
            
            ext = file.filename.rsplit('.', 1)[1].lower()
            avatar_filename = f"avatar_{session['user_id']}_{int(datetime.now().timestamp())}.{ext}"
            file.save(os.path.join(UPLOAD_AVATAR_DIR, avatar_filename))
    
    conn = get_db()
    if avatar_filename:
        conn.execute('''
            UPDATE users 
            SET fullname = ?, nip = ?, email = ?, phone = ?, profile_pic = ?
            WHERE id = ?
        ''', (fullname, nip, email, phone, avatar_filename, session['user_id']))
        session['fullname'] = fullname
    else:
        conn.execute('''
            UPDATE users 
            SET fullname = ?, nip = ?, email = ?, phone = ?
            WHERE id = ?
        ''', (fullname, nip, email, phone, session['user_id']))
        session['fullname'] = fullname
        
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Profil berhasil diperbarui!'})

@app.route('/api/user/academic_status', methods=['POST'])
def update_academic_status():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    data = request.get_json() or {}
    academic_status = data.get('academic_status')
    course_name = data.get('course_name')
    
    if academic_status not in ('Magang', 'Kuliah'):
        return jsonify({'error': 'Status tidak valid!'}), 400
        
    # course_name boleh kosong saat baru switch ke Kuliah
    # validasi mata kuliah dilakukan di frontend saat Catat Kegiatan
    if academic_status == 'Magang':
        course_name = None
        
    conn = get_db()
    conn.execute('''
        UPDATE users 
        SET academic_status = ?, course_name = ?
        WHERE id = ?
    ''', (academic_status, course_name, session['user_id']))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Status kegiatan berhasil diperbarui!'})

@app.route('/api/profile/password', methods=['POST'])
def profile_password():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    data = request.get_json() or {}
    old_password = data.get('old_password')
    new_password = data.get('new_password')
    
    if not old_password or not new_password:
        return jsonify({'error': 'Password lama dan baru harus diisi!'}), 400
        
    conn = get_db()
    user = conn.execute('SELECT password FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    if not user or not check_password_hash(user['password'], old_password):
        conn.close()
        return jsonify({'error': 'Password lama salah!'}), 400
        
    hashed = generate_password_hash(new_password)
    conn.execute('UPDATE users SET password = ? WHERE id = ?', (hashed, session['user_id']))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Password berhasil diperbarui!'})

@app.route('/api/stats', methods=['GET'])
def get_stats():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    today_month = datetime.now().strftime('%Y-%m')
    conn = get_db()
    
    # Present days count
    present = conn.execute('''
        SELECT COUNT(DISTINCT date) FROM presensi 
        WHERE user_id = ? AND date LIKE ?
    ''', (session['user_id'], f"{today_month}%")).fetchone()[0]
    
    # WFH / Daring count
    wfh = conn.execute('''
        SELECT COUNT(DISTINCT date) FROM presensi 
        WHERE user_id = ? AND status IN ('WFH', 'Daring') AND date LIKE ?
    ''', (session['user_id'], f"{today_month}%")).fetchone()[0]
    
    # WFO / Tatap Muka count
    wfo = conn.execute('''
        SELECT COUNT(DISTINCT date) FROM presensi 
        WHERE user_id = ? AND status IN ('WFO', 'Tatap Muka') AND date LIKE ?
    ''', (session['user_id'], f"{today_month}%")).fetchone()[0]
    
    # Approved leave count
    izin = conn.execute('''
        SELECT COUNT(*) FROM izin 
        WHERE user_id = ? AND status = 'Disetujui' AND start_date LIKE ?
    ''', (session['user_id'], f"{today_month}%")).fetchone()[0]
    
    conn.close()
    
    return jsonify({
        'present_days': present,
        'wfh_days': wfh,
        'wfo_days': wfo,
        'izin_days': izin
    })

def is_admin():
    if 'user_id' not in session:
        return False
    conn = get_db()
    user = conn.execute('SELECT role FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    return user and user['role'] == 'Staf Fakultas'

# ----------------- ADMIN ENDPOINTS -----------------

@app.route('/api/admin/stats', methods=['GET'])
def admin_stats():
    if not is_admin():
        return jsonify({'error': 'Unauthorized admin access'}), 403

    today = datetime.now().strftime('%Y-%m-%d')
    conn = get_db()

    total_users = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    today_presensi = conn.execute('SELECT COUNT(DISTINCT user_id) FROM presensi WHERE date = ?', (today,)).fetchone()[0]
    pending_izin = conn.execute("SELECT COUNT(*) FROM izin WHERE status = 'Pending'").fetchone()[0]
    total_presensi = conn.execute('SELECT COUNT(*) FROM presensi').fetchone()[0]

    conn.close()
    return jsonify({
        'total_users': total_users,
        'today_presensi': today_presensi,
        'pending_izin': pending_izin,
        'total_presensi': total_presensi
    })

@app.route('/api/admin/users', methods=['GET'])
def admin_get_users():
    if not is_admin():
        return jsonify({'error': 'Unauthorized admin access'}), 403

    conn = get_db()
    rows = conn.execute('SELECT id, username, password, fullname, role, nip, email, phone, academic_status FROM users ORDER BY id DESC').fetchall()
    conn.close()

    result = [dict(r) for r in rows]
    return jsonify(result)

@app.route('/api/admin/users/<int:user_id>/reset_password', methods=['POST'])
def admin_reset_user_password(user_id):
    if not is_admin():
        return jsonify({'error': 'Unauthorized admin access'}), 403

    data = request.get_json() or {}
    new_password = data.get('new_password')
    if not new_password or len(new_password.strip()) < 6:
        return jsonify({'error': 'Password minimal 6 karakter!'}), 400

    hashed = generate_password_hash(new_password.strip())
    conn = get_db()
    conn.execute('UPDATE users SET password = ? WHERE id = ?', (hashed, user_id))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': 'Password pengguna berhasil diubah!'})

@app.route('/api/admin/users/<int:user_id>', methods=['DELETE'])
def admin_delete_user(user_id):
    if not is_admin():
        return jsonify({'error': 'Unauthorized admin access'}), 403

    if user_id == session['user_id']:
        return jsonify({'error': 'Tidak dapat menghapus akun Anda sendiri!'}), 400

    conn = get_db()
    conn.execute('DELETE FROM presensi WHERE user_id = ?', (user_id,))
    conn.execute('DELETE FROM izin WHERE user_id = ?', (user_id,))
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Pengguna berhasil dihapus!'})

@app.route('/api/admin/izin', methods=['GET'])
def admin_get_izin():
    if not is_admin():
        return jsonify({'error': 'Unauthorized admin access'}), 403

    conn = get_db()
    rows = conn.execute('''
        SELECT i.*, u.fullname, u.username, u.role
        FROM izin i
        JOIN users u ON i.user_id = u.id
        ORDER BY i.id DESC
    ''').fetchall()
    conn.close()

    result = [dict(r) for r in rows]
    return jsonify(result)

@app.route('/api/admin/izin/<int:izin_id>/status', methods=['POST'])
def admin_update_izin_status(izin_id):
    if not is_admin():
        return jsonify({'error': 'Unauthorized admin access'}), 403

    data = request.get_json() or {}
    status = data.get('status') # 'Disetujui' or 'Ditolak'

    if status not in ('Disetujui', 'Ditolak'):
        return jsonify({'error': 'Status tidak valid!'}), 400

    conn = get_db()
    conn.execute('UPDATE izin SET status = ? WHERE id = ?', (status, izin_id))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': f'Izin berhasil diubah menjadi {status}!'})

@app.route('/api/admin/presensi', methods=['GET'])
def admin_get_presensi():
    if not is_admin():
        return jsonify({'error': 'Unauthorized admin access'}), 403

    month_filter = request.args.get('month')
    conn = get_db()

    query = '''
        SELECT p.*, u.fullname, u.username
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

    result = [dict(r) for r in rows]
    return jsonify(result)

@app.route('/api/admin/export', methods=['GET'])
def admin_export_data():
    if not is_admin():
        return jsonify({'error': 'Unauthorized admin access'}), 403

    month_filter = request.args.get('month')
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

    query += ' ORDER BY p.date ASC, p.time_in ASC'
    rows = conn.execute(query, params).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['No', 'Nama Pengguna', 'NIP/NIM', 'Tanggal', 'Judul Kegiatan', 'Jam Mulai', 'Jam Selesai', 'Metode', 'Jenis', 'Mata Kuliah', 'Catatan', 'Lokasi'])

    for i, r in enumerate(rows, start=1):
        writer.writerow([
            i,
            r['fullname'],
            r['nip'] or '-',
            r['date'],
            r['activity_title'],
            r['time_in'],
            r['time_out'],
            r['status'],
            r['activity_type'] if 'activity_type' in r.keys() else 'Magang',
            r['course_name'] if 'course_name' in r.keys() else '-',
            r['notes'] or '',
            r['location_in'] or ''
        ])

    output.seek(0)
    filename_label = month_filter or datetime.now().strftime('%Y-%m')
    csv_filename = f"rekap_ADMIN_ALL_{filename_label}.csv"

    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename="{csv_filename}"'
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    return response

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    app.run(host='0.0.0.0', port=port, debug=True)
