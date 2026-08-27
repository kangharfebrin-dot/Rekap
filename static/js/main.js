// Global State
let currentUser = null;
let currentAttendance = null;
let mockGpsEnabled = false;
let gpsWatchId = null;

// Global authenticated fetch — redirects to login on session expiry
async function apiFetch(url, options = {}) {
    const response = await fetch(url, options);
    if (response.status === 401) {
        showToast('Sesi Anda telah habis. Silakan login kembali.', 3000, 'error');
        setTimeout(() => { window.location.href = '/login'; }, 1500);
        throw new Error('Session expired');
    }
    return response;
}

// Clock updates
function updateClock() {
    const days = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'];
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
    
    const now = new Date();
    const dayName = days[now.getDay()];
    const dateNum = now.getDate();
    const monthName = months[now.getMonth()];
    const year = now.getFullYear();
    
    const hours = String(now.getHours()).padStart(2, '0');
    const minutes = String(now.getMinutes()).padStart(2, '0');
    
    const dateString = `${dayName}, ${dateNum} ${monthName} ${year}`;
    const timeString = `${hours}.${minutes} WIB`;
    
    const liveDateEl = document.getElementById('liveDate');
    const liveTimeEl = document.getElementById('liveTime');
    const presensiCurrentTimeEl = document.getElementById('presensiCurrentTime');
    
    if (liveDateEl) liveDateEl.textContent = dateString;
    if (liveTimeEl) liveTimeEl.textContent = timeString;
    if (presensiCurrentTimeEl) presensiCurrentTimeEl.textContent = `${hours}:${minutes}:${String(now.getSeconds()).padStart(2, '0')}`;
}

// SPA Navigation
function navigateTo(panelId) {
    // Hide all panels
    const panels = document.querySelectorAll('.app-panel');
    panels.forEach(p => p.classList.add('hidden'));
    
    // Show target panel
    const target = document.getElementById(panelId);
    if (target) {
        target.classList.remove('hidden');
    }
    
    // Hide notifications when navigating
    document.getElementById('notificationDropdown').classList.add('hidden');
    
    // Scroll body back to top on panel transition
    document.querySelector('.app-body').scrollTop = 0;
    
    // Custom triggers on navigate
    if (panelId === 'dashboard-panel') {
        fetchStats();
        fetchAttendanceStatus();
        fetchRecentActivities();
        const listTypeLabel = document.getElementById('presensiListType');
        if (currentUser && currentUser.role === 'Mahasiswa Magang') {
            listTypeLabel.textContent = currentUser.academic_status === 'Kuliah' ? 'Kuliah' : 'Magang';
        } else {
            if (listTypeLabel) listTypeLabel.textContent = 'Umum';
        }
    } else if (panelId === 'riwayat-panel') {
        // Set default month filter to current month if not set
        const monthInput = document.getElementById('riwayatMonthFilter');
        if (monthInput && !monthInput.value) {
            monthInput.value = new Date().toISOString().slice(0, 7);
        }
        fetchRiwayat();
    } else if (panelId === 'template-panel') {
        fetchTemplates();
    } else if (panelId === 'profile-panel') {
        populateProfileForm();
    } else if (panelId === 'presensi-panel') {
        // Set default date (today)
        const dateInput = document.getElementById('activityDate');
        if (dateInput) {
            dateInput.value = new Date().toISOString().split('T')[0];
        }
        
        // Set default start time (now)
        const timeInInput = document.getElementById('activityTimeIn');
        if (timeInInput) {
            const now = new Date();
            timeInInput.value = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
        }
        
        // Set default end time (now + 1 hour)
        const timeOutInput = document.getElementById('activityTimeOut');
        if (timeOutInput) {
            const now = new Date();
            const end = new Date(now.getTime() + 60 * 60 * 1000);
            timeOutInput.value = `${String(end.getHours()).padStart(2, '0')}:${String(end.getMinutes()).padStart(2, '0')}`;
        }
        
        // Clear previous custom inputs
        const titleInput = document.getElementById('activityTitle');
        if (titleInput) titleInput.value = '';
        
        const notesInput = document.getElementById('activityNotes');
        if (notesInput) notesInput.value = '';
        
        // Update judul panel dan label menu PRESENSI sesuai status aktif
        const panelTitle = document.getElementById('presensiPanelTitle');
        const menuLabel = document.getElementById('menuLabelPresensi');
        if (currentUser && currentUser.role === 'Mahasiswa Magang') {
            const label = currentUser.academic_status === 'Kuliah' ? 'Presensi Kuliah' : 'Presensi Magang';
            if (panelTitle) panelTitle.textContent = label;
            if (menuLabel) menuLabel.textContent = currentUser.academic_status === 'Kuliah' ? 'KULIAH' : 'MAGANG';
        } else {
            if (panelTitle) panelTitle.textContent = 'Presensi';
            if (menuLabel) menuLabel.textContent = 'PRESENSI';
        }
        
        startGpsTracking();
    }
}

// Handle klik menu PRESENSI / tombol Catat — sesuai status akademik
function handleCatatKegiatan() {
    if (!currentUser) {
        navigateTo('presensi-panel');
        return;
    }
    // Jika mahasiswa dengan status Kuliah dan belum isi mata kuliah, minta isi dulu
    if (currentUser.academic_status === 'Kuliah' && (!currentUser.course_name || currentUser.course_name.trim() === '')) {
        openCourseModal();
    } else {
        navigateTo('presensi-panel');
    }
}

// ======= LIVE MAP (Leaflet.js) =======
let liveMap = null;
let liveMarker = null;
let accuracyCircle = null;
let gpsWatchHandle = null;

function initLiveMap(lat, lon, accuracyMeters) {
    const mapEl = document.getElementById('liveMap');
    if (!mapEl) return;

    if (!liveMap) {
        // Inisialisasi peta pertama kali
        liveMap = L.map('liveMap', {
            zoomControl: true,
            attributionControl: false,
            dragging: true,
            scrollWheelZoom: false
        }).setView([lat, lon], 17);

        // Tile layer OpenStreetMap (gratis, presisi tinggi)
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
        }).addTo(liveMap);
    } else {
        liveMap.setView([lat, lon], 17);
    }

    // Custom marker icon (merah, presisi)
    const icon = L.divIcon({
        html: `<div style="
            width: 18px; height: 18px;
            background: #1a3b6c;
            border: 3px solid #ffffff;
            border-radius: 50%;
            box-shadow: 0 0 0 3px rgba(26,59,108,0.35);
        "></div>`,
        iconSize: [18, 18],
        iconAnchor: [9, 9],
        className: ''
    });

    // Update atau buat marker
    if (liveMarker) {
        liveMarker.setLatLng([lat, lon]);
    } else {
        liveMarker = L.marker([lat, lon], { icon }).addTo(liveMap);
        liveMarker.bindPopup('<b>📍 Lokasi Anda</b>').openPopup();
    }

    // Lingkaran akurasi GPS
    if (accuracyCircle) {
        accuracyCircle.setLatLng([lat, lon]).setRadius(accuracyMeters);
    } else {
        accuracyCircle = L.circle([lat, lon], {
            radius: accuracyMeters,
            color: '#1a3b6c',
            fillColor: '#1a3b6c',
            fillOpacity: 0.08,
            weight: 1.5
        }).addTo(liveMap);
    }

    // Invalidate size agar peta render dengan benar di dalam panel
    setTimeout(() => { if (liveMap) liveMap.invalidateSize(); }, 200);
}

async function reverseGeocode(lat, lon) {
    try {
        const res = await fetch(`https://nominatim.openstreetmap.org/reverse?lat=${lat}&lon=${lon}&format=json`);
        const data = await res.json();
        return data.display_name || null;
    } catch {
        return null;
    }
}

function startGpsTracking() {
    const gpsLat = document.getElementById('gpsLat');
    const gpsLon = document.getElementById('gpsLon');
    const gpsAccuracy = document.getElementById('gpsAccuracy');
    const gpsStatus = document.getElementById('gpsStatus');

    if (!gpsStatus) return;

    if (mockGpsEnabled) {
        gpsStatus.textContent = '✅ Lokasi (Simulasi) terdeteksi.';
        gpsStatus.style.color = '#10b981';
        
        const lat = -6.364444;
        const lon = 106.828611;
        const acc = 5;
        
        if (gpsLat) gpsLat.textContent = lat.toFixed(6);
        if (gpsLon) gpsLon.textContent = lon.toFixed(6);
        if (gpsAccuracy) gpsAccuracy.textContent = `±${acc}m`;
        
        initLiveMap(lat, lon, acc);
        if (liveMarker) {
            liveMarker.bindPopup(`<b>📍 Simulasi GPS (UI)</b>`).openPopup();
        }
        return;
    }

    gpsStatus.textContent = '🔍 Mendeteksi lokasi GPS...';
    gpsStatus.style.color = '';

    if (!navigator.geolocation) {
        gpsStatus.textContent = '❌ GPS tidak didukung oleh browser Anda.';
        gpsStatus.style.color = '#ef4444';
        return;
    }

    // Stop watch sebelumnya
    if (gpsWatchHandle !== null) {
        navigator.geolocation.clearWatch(gpsWatchHandle);
        gpsWatchHandle = null;
    }

    let firstFix = true;

    gpsWatchHandle = navigator.geolocation.watchPosition(
        async (position) => {
            const lat = position.coords.latitude;
            const lon = position.coords.longitude;
            const acc = Math.round(position.coords.accuracy);

            if (gpsLat) gpsLat.textContent = lat.toFixed(6);
            if (gpsLon) gpsLon.textContent = lon.toFixed(6);
            if (gpsAccuracy) gpsAccuracy.textContent = `±${acc}m`;

            gpsStatus.style.color = '#10b981';

            // Tampilkan peta
            initLiveMap(lat, lon, acc);

            if (firstFix) {
                firstFix = false;
                gpsStatus.textContent = '✅ Lokasi terdeteksi. Mengambil alamat...';
                const alamat = await reverseGeocode(lat, lon);
                if (alamat) {
                    // Potong agar tidak terlalu panjang
                    const short = alamat.length > 80 ? alamat.substring(0, 80) + '...' : alamat;
                    gpsStatus.textContent = `📍 ${short}`;
                    if (liveMarker) {
                        liveMarker.bindPopup(`<b>📍 Lokasi Anda</b><br><small>${short}</small>`).openPopup();
                    }
                } else {
                    gpsStatus.textContent = `✅ Lokasi terdeteksi (akurasi ±${acc}m)`;
                }
            }
        },
        (error) => {
            let msg = '❌ Gagal mendeteksi lokasi.';
            if (error.code === 1) msg = '🔒 Izin GPS ditolak. Mohon izinkan akses lokasi.';
            else if (error.code === 2) msg = '📡 Sinyal GPS tidak tersedia.';
            else if (error.code === 3) msg = '⏱ Waktu deteksi GPS habis. Coba Refresh.';
            if (gpsStatus) { gpsStatus.textContent = msg; gpsStatus.style.color = '#ef4444'; }
        },
        {
            enableHighAccuracy: true,
            timeout: 15000,
            maximumAge: 0
        }
    );
}

function refreshGPS() {
    // Reset peta dan mulai ulang tracking
    if (gpsWatchHandle !== null) {
        navigator.geolocation.clearWatch(gpsWatchHandle);
        gpsWatchHandle = null;
    }
    if (liveMap && liveMarker) {
        liveMarker.closePopup();
    }
    const gpsStatus = document.getElementById('gpsStatus');
    if (gpsStatus) { gpsStatus.textContent = '🔍 Memperbarui lokasi...'; gpsStatus.style.color = ''; }
    startGpsTracking();
}

// Notification Dropdown Toggle
function toggleNotifications() {
    const dropdown = document.getElementById('notificationDropdown');
    dropdown.classList.toggle('hidden');
}

function clearNotifications() {
    document.getElementById('notifBody').innerHTML = '<div class="loading-spinner">Tidak ada pemberitahuan baru</div>';
    const badge = document.getElementById('notifBadge');
    if (badge) badge.classList.add('hidden');
}

// Toast Alert System
function showToast(message, duration = 3000, type = 'info') {
    const toast = document.getElementById('toast');
    const toastMsg = document.getElementById('toastMessage');
    if (!toast || !toastMsg) return;
    
    toastMsg.textContent = message;
    
    // Set type classes
    toast.className = 'toast';
    if (type === 'success') toast.classList.add('toast-success');
    if (type === 'error') toast.classList.add('toast-error');
    
    toast.classList.remove('hidden');
    
    setTimeout(() => {
        toast.classList.add('hidden');
    }, duration);
}

// Fetch App stats
async function fetchStats() {
    try {
        const response = await fetch('/api/stats');
        const stats = await response.json();
        
        document.getElementById('statPresent').textContent = stats.present_days;
        document.getElementById('statWFO').textContent = stats.wfo_days;
        document.getElementById('statWFH').textContent = stats.wfh_days;
        document.getElementById('statIzin').textContent = stats.izin_days;
    } catch (e) {
        console.error("Error fetching stats:", e);
    }
}

// Fetch User Profile info
async function fetchUserInfo() {
    try {
        const response = await fetch('/api/user_info');
        if (response.status === 401) {
            window.location.href = '/login';
            return;
        }
        currentUser = await response.json();
        
        document.getElementById('userName').textContent = currentUser.fullname;
        
        const userRoleEl = document.getElementById('userRole');
        const headerRoleToggle = document.getElementById('headerRoleToggle');
        const btnCatatKegiatan = document.getElementById('btnCatatKegiatan');
        
        if (currentUser.role === 'Mahasiswa Magang') {
            if (userRoleEl) userRoleEl.classList.add('hidden');
            if (headerRoleToggle) {
                headerRoleToggle.classList.remove('hidden');
                
                const btnMagang = document.getElementById('headerStatusBtnMagang');
                const btnKuliah = document.getElementById('headerStatusBtnKuliah');
                
                if (currentUser.academic_status === 'Kuliah') {
                    if (btnMagang) btnMagang.classList.remove('active');
                    if (btnKuliah) btnKuliah.classList.add('active');
                    // Update label menu PRESENSI
                    const menuLabel = document.getElementById('menuLabelPresensi');
                    if (menuLabel) menuLabel.textContent = 'KULIAH';
                } else {
                    if (btnKuliah) btnKuliah.classList.remove('active');
                    if (btnMagang) btnMagang.classList.add('active');
                    // Update label menu PRESENSI
                    const menuLabel = document.getElementById('menuLabelPresensi');
                    if (menuLabel) menuLabel.textContent = 'MAGANG';
                }
            }
        } else {
            if (headerRoleToggle) headerRoleToggle.classList.add('hidden');
            if (userRoleEl) {
                userRoleEl.classList.remove('hidden');
                userRoleEl.textContent = currentUser.role;
            }
            // Reset tombol ke default untuk non-mahasiswa
            if (btnCatatKegiatan) btnCatatKegiatan.textContent = 'Catat Kegiatan';
        }

        
        const studentCard = document.getElementById('studentStatusCard');
        if (studentCard) {
            if (currentUser.role === 'Mahasiswa Magang') {
                studentCard.classList.remove('hidden');
                updateAcademicStatusUI(currentUser.academic_status || 'Magang', currentUser.course_name);
            } else {
                studentCard.classList.add('hidden');
            }
        }
        
        const avatarSrc = currentUser.profile_pic ? `/static/uploads/avatars/${currentUser.profile_pic}` : '/static/uploads/avatars/default_avatar.svg';
        document.getElementById('userAvatar').src = avatarSrc;
        
        // update profile panel edit avatar if open
        const editAvatar = document.getElementById('profileEditAvatar');
        if (editAvatar) editAvatar.src = avatarSrc;
        
        // Profile pic logic
        const headerAvatar = document.getElementById('headerAvatar');
        const settingsAvatar = document.getElementById('settingsAvatar');
        if (currentUser.profile_pic) {
            const avatarUrl = `/static/uploads/avatars/${currentUser.profile_pic}?t=${new Date().getTime()}`;
            if (headerAvatar) headerAvatar.src = avatarUrl;
            if (settingsAvatar) settingsAvatar.src = avatarUrl;
        }
        
        if (currentUser.role === 'Staf Fakultas') {
            if (headerRoleToggle) headerRoleToggle.classList.add('hidden');
            if (userRoleEl) {
                userRoleEl.classList.remove('hidden');
                userRoleEl.textContent = '👑 Administrator';
            }
            navigateTo('admin-dashboard-panel');
            fetchAdminData();
        } else {
            updateDynamicUI();
        }
    } catch (e) {
        console.error("Error fetching user info:", e);
    }
}

function updateDynamicUI() {
    if (!currentUser) return;
    
    const isKuliah = currentUser.academic_status === 'Kuliah';
    
    // Dashboard Stats
    const statWFO = document.getElementById('statLabelWFO');
    const statWFH = document.getElementById('statLabelWFH');
    if (statWFO) statWFO.textContent = isKuliah ? 'Tatap Muka' : 'WFO';
    if (statWFH) statWFH.textContent = isKuliah ? 'Daring' : 'WFH';
    
    // Form Presensi Options
    const labelStatus = document.getElementById('labelActivityStatus');
    const selectStatus = document.getElementById('activityStatus');
    
    if (labelStatus) labelStatus.textContent = isKuliah ? 'Metode Kuliah' : 'Metode Kerja';
    
    if (selectStatus) {
        // preserve current value if possible, else reset
        const currentVal = selectStatus.value;
        selectStatus.innerHTML = ''; // clear options
        
        if (isKuliah) {
            selectStatus.insertAdjacentHTML('beforeend', '<option value="Tatap Muka">Tatap Muka (Luring)</option>');
            selectStatus.insertAdjacentHTML('beforeend', '<option value="Daring">Daring (Online)</option>');
            selectStatus.insertAdjacentHTML('beforeend', '<option value="Tugas Mandiri">Tugas Mandiri / Praktikum</option>');
        } else {
            selectStatus.insertAdjacentHTML('beforeend', '<option value="WFO">Work From Office (WFO)</option>');
            selectStatus.insertAdjacentHTML('beforeend', '<option value="WFH">Work From Home (WFH)</option>');
            selectStatus.insertAdjacentHTML('beforeend', '<option value="Dinas">Dinas Luar</option>');
        }
        
        // try to re-select previous value if still valid
        if ([...selectStatus.options].some(opt => opt.value === currentVal)) {
            selectStatus.value = currentVal;
        }
    }
}

// Fetch Attendance Status
async function fetchAttendanceStatus() {
    try {
        const response = await fetch('/api/presensi/status');
        currentAttendance = await response.json();
        
        const pBadge = document.getElementById('presensiBadge');
        const pDetail = document.getElementById('presensiStatusDetail');
        
        const dashTitle = document.getElementById('quickStatusTitle');
        const dashDesc = document.getElementById('quickStatusDesc');
        
        if (currentAttendance.has_checked_in && currentAttendance.activities_count > 0) {
            const count = currentAttendance.activities_count;
            const last = currentAttendance.last_activity;
            
            pBadge.textContent = `${count} Kegiatan`;
            pBadge.className = "indicator-badge badge-approved";
            pDetail.innerHTML = `Hari ini Anda mencatat <strong>${count} kegiatan</strong>.<br>
                Terakhir: <strong>${last.activity_title}</strong> (${last.time_in} - ${last.time_out})`;
                
            dashTitle.textContent = `${count} Kegiatan Tercatat`;
            dashDesc.textContent = `Terakhir: ${last.activity_title} (${last.time_in}-${last.time_out})`;
        } else {
            pBadge.textContent = "Belum Ada";
            pBadge.className = "indicator-badge badge-pending";
            pDetail.textContent = "Anda belum mencatat kegiatan atau kehadiran hari ini.";
            
            dashTitle.textContent = "Belum Ada Kegiatan";
            dashDesc.textContent = "Silakan catat kegiatan harian Anda hari ini.";
        }
    } catch (e) {
        console.error("Error checking attendance status:", e);
    }
}

// Submit Activity & Attendance Form
async function submitActivityForm(e) {
    e.preventDefault();
    
    const date = document.getElementById('activityDate').value;
    const activity_title = document.getElementById('activityTitle').value;
    const time_in = document.getElementById('activityTimeIn').value;
    const time_out = document.getElementById('activityTimeOut').value;
    const status = document.getElementById('activityStatus').value;
    const notes = document.getElementById('activityNotes').value;
    
    const lat = document.getElementById('gpsLat').textContent;
    const lon = document.getElementById('gpsLon').textContent;
    
    const body = { date, activity_title, time_in, time_out, status, notes };
    if (lat !== '-' && lon !== '-') {
        body.latitude = parseFloat(lat);
        body.longitude = parseFloat(lon);
    }
    
    try {
        const response = await fetch('/api/presensi/checkin', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        });
        
        const result = await response.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            
            // Clear inputs
            document.getElementById('activityTitle').value = '';
            document.getElementById('activityNotes').value = '';
            
            // Refresh stats
            fetchStats();
            fetchAttendanceStatus();
            
            // Navigate back to dashboard
            setTimeout(() => navigateTo('dashboard-panel'), 1000);
        } else {
            showToast(result.error, 3000, 'error');
        }
    } catch (e) {
        showToast("Terjadi kesalahan koneksi server.", 3000, 'error');
    }
}

// Submit Permission Form (Izin)
async function submitIzinForm(e) {
    e.preventDefault();
    
    const type = document.getElementById('izinType').value;
    const start_date = document.getElementById('izinStartDate').value;
    const end_date = document.getElementById('izinEndDate').value;
    const reason = document.getElementById('izinReason').value;
    const fileInput = document.getElementById('izinFile');
    
    const formData = new FormData();
    formData.append('type', type);
    formData.append('start_date', start_date);
    formData.append('end_date', end_date);
    formData.append('reason', reason);
    
    if (fileInput.files[0]) {
        formData.append('file', fileInput.files[0]);
    }
    
    try {
        const response = await fetch('/api/izin', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            document.getElementById('formIzin').reset();
            document.querySelector('.file-upload-text').textContent = "Pilih File...";
            navigateTo('dashboard-panel');
        } else {
            showToast(result.error, 3000, 'error');
        }
    } catch (err) {
        showToast("Gagal mengirim permohonan.", 3000, 'error');
    }
}

// Switch History Tabs
function switchRiwayatTab(tab) {
    const pBtn = document.querySelectorAll('.tab-btn')[0];
    const iBtn = document.querySelectorAll('.tab-btn')[1];
    
    const pTab = document.getElementById('riwayat-presensi-tab');
    const iTab = document.getElementById('riwayat-izin-tab');
    
    if (tab === 'presensi') {
        pBtn.classList.add('active');
        iBtn.classList.remove('active');
        pTab.classList.remove('hidden');
        iTab.classList.add('hidden');
    } else {
        pBtn.classList.remove('active');
        iBtn.classList.add('active');
        pTab.classList.add('hidden');
        iTab.classList.remove('hidden');
    }
}

// Fetch Riwayat Logs
async function fetchRiwayat() {
    const pList = document.getElementById('riwayatPresensiList');
    const iList = document.getElementById('riwayatIzinList');
    
    pList.innerHTML = '<div class="loading-spinner">Memuat data presensi...</div>';
    iList.innerHTML = '<div class="loading-spinner">Memuat data izin...</div>';
    
    // Get selected month filter
    const monthInput = document.getElementById('riwayatMonthFilter');
    const monthParam = monthInput && monthInput.value ? `?month=${monthInput.value}` : '';
    
    try {
        const response = await apiFetch(`/api/riwayat${monthParam}`);
        const data = await response.json();
        
        // Populate Presensi/Kegiatan
        if (data.presensi.length === 0) {
            pList.innerHTML = '<div class="loading-spinner">Tidak ada riwayat kegiatan.</div>';
        } else {
            pList.innerHTML = data.presensi.map(r => `
                <div class="riwayat-card">
                    <div class="riwayat-card-left">
                        <h4 style="margin: 0 0 4px 0; font-size: 14px; font-weight: 600; color: var(--color-deep-blue);">${r.activity_title}</h4>
                        <span class="date">${formatDateIndo(r.date)}</span>
                        <span class="time">Waktu: ${r.time_in} s/d ${r.time_out}</span>
                        ${r.notes && r.notes !== '-' ? `<span class="notes">Keterangan: ${r.notes}</span>` : ''}
                    </div>
                    <div class="riwayat-card-right">
                        <span class="badge-status badge-${r.status.toLowerCase().replace(/\s+/g, '-')}">${r.status}</span>
                    </div>
                </div>
            `).join('');
        }
        
        // Populate Izin
        if (data.izin.length === 0) {
            iList.innerHTML = '<div class="loading-spinner">Tidak ada riwayat izin.</div>';
        } else {
            iList.innerHTML = data.izin.map(r => {
                let badgeClass = 'badge-pending';
                if (r.status === 'Disetujui') badgeClass = 'badge-approved';
                if (r.status === 'Ditolak') badgeClass = 'badge-rejected';
                
                return `
                    <div class="riwayat-card">
                        <div class="riwayat-card-left">
                            <span class="date">${r.status_izin}</span>
                            <span class="time">Periode: ${formatDateIndo(r.start_date)} s/d ${formatDateIndo(r.end_date)}</span>
                            <span class="notes">Alasan: ${r.reason}</span>
                            ${r.file_path ? `<a href="${r.file_path}" target="_blank" class="notes text-blue" style="text-decoration: underline; margin-top: 4px; display: inline-block;">📄 Lihat Lampiran</a>` : ''}
                        </div>
                        <div class="riwayat-card-right">
                            <span class="badge-status ${badgeClass}">${r.status}</span>
                        </div>
                    </div>
                `;
            }).join('');
        }
    } catch (e) {
        if (e.message !== 'Session expired') {
            pList.innerHTML = '<div class="loading-spinner">Gagal memuat data.</div>';
            iList.innerHTML = '<div class="loading-spinner">Gagal memuat data.</div>';
        }
    }
}

// Export data to CSV
function exportData() {
    const monthInput = document.getElementById('riwayatMonthFilter');
    const month = monthInput && monthInput.value ? monthInput.value : '';
    const type = currentUser && currentUser.academic_status === 'Kuliah' ? 'Kuliah' : 'Magang';
    
    let url = `/api/export?type=${encodeURIComponent(type)}`;
    if (month) url += `&month=${encodeURIComponent(month)}`;
    
    // Trigger file download
    const a = document.createElement('a');
    a.href = url;
    a.download = '';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    showToast('Mengunduh laporan CSV...', 3000, 'success');
}

// Fetch Templates
async function fetchTemplates() {
    const listEl = document.getElementById('templateList');
    listEl.innerHTML = '<div class="loading-spinner">Memuat data template...</div>';
    
    try {
        const response = await fetch('/api/templates');
        const data = await response.json();
        
        if (data.length === 0) {
            listEl.innerHTML = '<div class="loading-spinner">Tidak ada template tersedia.</div>';
        } else {
            listEl.innerHTML = data.map(t => `
                <div class="template-card">
                    <div class="template-info">
                        <h4>${t.name}</h4>
                        <p>${t.description}</p>
                    </div>
                    <a href="/static/templates/${t.filename}" class="download-btn" download title="Unduh Template">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                            <polyline points="7 10 12 15 17 10"></polyline>
                            <line x1="12" y1="15" x2="12" y2="3"></line>
                        </svg>
                    </a>
                </div>
            `).join('');
        }
    } catch (e) {
        listEl.innerHTML = '<div class="loading-spinner">Gagal memuat template.</div>';
    }
}

// Populate profile fields
function populateProfileForm() {
    if (!currentUser) return;
    document.getElementById('profileFullname').value = currentUser.fullname;
    document.getElementById('profileNip').value = currentUser.nip;
    document.getElementById('profileEmail').value = currentUser.email;
    document.getElementById('profilePhone').value = currentUser.phone;
    
    const avatarSrc = currentUser.profile_pic ? `/static/uploads/avatars/${currentUser.profile_pic}` : '/static/uploads/avatars/default_avatar.svg';
    document.getElementById('profileEditAvatar').src = avatarSrc;
}

// Preview avatar
function previewAvatar(e) {
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = function(evt) {
            document.getElementById('profileEditAvatar').src = evt.target.result;
        };
        reader.readAsDataURL(file);
    }
}

// Submit Profile Changes
async function submitProfileForm(e) {
    e.preventDefault();
    
    const fullname = document.getElementById('profileFullname').value;
    const nip = document.getElementById('profileNip').value;
    const email = document.getElementById('profileEmail').value;
    const phone = document.getElementById('profilePhone').value;
    const fileInput = document.getElementById('profileAvatarInput');
    
    const formData = new FormData();
    formData.append('fullname', fullname);
    formData.append('nip', nip);
    formData.append('email', email);
    formData.append('phone', phone);
    
    if (fileInput.files[0]) {
        formData.append('avatar', fileInput.files[0]);
    }
    
    try {
        const response = await fetch('/api/profile/update', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            await fetchUserInfo(); // reload header info
            navigateTo('settings-panel');
        } else {
            showToast(result.error, 3000, 'error');
        }
    } catch (err) {
        showToast("Gagal memperbarui profil.", 3000, 'error');
    }
}

// Submit password update
async function submitPasswordForm(e) {
    e.preventDefault();
    
    const old_password = document.getElementById('pwdOld').value;
    const new_password = document.getElementById('pwdNew').value;
    const confirm = document.getElementById('pwdConfirm').value;
    
    if (new_password !== confirm) {
        showToast("Konfirmasi password baru tidak cocok!", 3000, 'error');
        return;
    }
    
    try {
        const response = await fetch('/api/profile/password', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ old_password, new_password })
        });
        
        const result = await response.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            document.getElementById('formPassword').reset();
            navigateTo('settings-panel');
        } else {
            showToast(result.error, 3000, 'error');
        }
    } catch (err) {
        showToast("Gagal memperbarui password.", 3000, 'error');
    }
}

// App Preferences toggles
function toggleMockGps() {
    mockGpsEnabled = document.getElementById('prefMockGps').checked;
    showToast(mockGpsEnabled ? "Simulasi GPS Aktif (Kantor)" : "GPS Asli Aktif", 3000, 'success');
    if (document.getElementById('presensi-panel').classList.contains('hidden') === false) {
        startGpsTracking();
    }
}

function toggleDarkMode() {
    const isDark = document.getElementById('prefDarkMode').checked;
    if (isDark) {
        document.body.classList.add('dark-theme');
        localStorage.setItem('theme', 'dark');
    } else {
        document.body.classList.remove('dark-theme');
        localStorage.setItem('theme', 'light');
    }
}

// Helper date formatting
function formatDateIndo(dateStr) {
    if (!dateStr) return '-';
    // YYYY-MM-DD
    const parts = dateStr.split('-');
    if (parts.length !== 3) return dateStr;
    
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
    const day = parseInt(parts[2], 10);
    const month = months[parseInt(parts[1], 10) - 1];
    const year = parts[0];
    
    return `${day} ${month} ${year}`;
}

// Academic Status UI handlers for students
function updateAcademicStatusUI(status, courseName) {
    const btnMagang = document.getElementById('statusBtnMagang');
    const btnKuliah = document.getElementById('statusBtnKuliah');
    const courseGroup = document.getElementById('studentCourseInputGroup');
    const courseInput = document.getElementById('studentCourseInput');

    if (!btnMagang || !btnKuliah) return;

    if (status === 'Kuliah') {
        btnKuliah.style.background = 'linear-gradient(135deg, var(--color-deep-blue) 0%, #1c3d73 100%)';
        btnKuliah.style.color = '#ffffff';
        btnKuliah.style.border = 'none';

        btnMagang.style.background = '#e2e8f0';
        btnMagang.style.color = '#1e293b';
        btnMagang.style.border = '1px solid #cbd5e1';

        if (courseGroup) courseGroup.classList.remove('hidden');
        if (courseInput) courseInput.value = courseName || '';
    } else {
        btnMagang.style.background = 'linear-gradient(135deg, var(--color-deep-blue) 0%, #1c3d73 100%)';
        btnMagang.style.color = '#ffffff';
        btnMagang.style.border = 'none';

        btnKuliah.style.background = '#e2e8f0';
        btnKuliah.style.color = '#1e293b';
        btnKuliah.style.border = '1px solid #cbd5e1';

        if (courseGroup) courseGroup.classList.add('hidden');
    }
}

async function setAcademicStatus(status) {
    if (status === 'Magang') {
        try {
            const response = await fetch('/api/user/academic_status', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ academic_status: 'Magang' })
            });
            const result = await response.json();
            if (result.success) {
                showToast(result.message);
                await fetchUserInfo();
            } else {
                showToast(result.error || "Gagal memperbarui status.");
            }
        } catch (e) {
            showToast("Gagal memperbarui status.");
        }
    } else {
        updateAcademicStatusUI('Kuliah', currentUser ? currentUser.course_name : '');
    }
}

async function saveStudentCourse() {
    const courseInput = document.getElementById('studentCourseInput');
    if (!courseInput) return;
    const course_name = courseInput.value.trim();
    if (!course_name) {
        showToast("Nama Mata Kuliah tidak boleh kosong!", 3000, 'error');
        return;
    }
    
    try {
        const response = await fetch('/api/user/academic_status', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ academic_status: 'Kuliah', course_name: course_name })
        });
        const result = await response.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            await fetchUserInfo();
        } else {
            showToast(result.error || "Gagal memperbarui status.", 3000, 'error');
        }
    } catch (e) {
        showToast("Gagal memperbarui status.", 3000, 'error');
    }
}

// Header academic status toggler
async function setHeaderAcademicStatus(status, event) {
    if (event) event.stopPropagation(); // prevent navigation to settings
    
    if (!currentUser) return;
    
    const currentStatus = currentUser.academic_status || 'Magang';
    
    // Jika sudah sama dan status Kuliah, klik badge untuk edit mata kuliah (bukan toggle btn)
    if (currentStatus === status) return;
    
    // Simpan status ke server tanpa membuka modal — pengguna tetap di dashboard
    try {
        const body = status === 'Kuliah'
            ? { academic_status: 'Kuliah', course_name: currentUser.course_name || '' }
            : { academic_status: 'Magang' };
        
        const response = await fetch('/api/user/academic_status', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        });
        const result = await response.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            await fetchUserInfo();
            fetchRecentActivities();
            const listTypeLabel = document.getElementById('presensiListType');
            if (listTypeLabel && currentUser) {
                listTypeLabel.textContent = currentUser.academic_status === 'Kuliah' ? 'Kuliah' : 'Magang';
            }
        } else {
            showToast(result.error || "Gagal memperbarui status.", 3000, 'error');
        }
    } catch (e) {
        showToast("Gagal memperbarui status.", 3000, 'error');
    }
}

function openCourseModal() {
    const modal = document.getElementById('courseModal');
    const input = document.getElementById('modalCourseInput');
    if (modal) {
        modal.classList.remove('hidden');
        if (input) {
            input.value = currentUser && currentUser.course_name ? currentUser.course_name : '';
            input.focus();
        }
    }
}

function closeCourseModal() {
    const modal = document.getElementById('courseModal');
    if (modal) {
        modal.classList.add('hidden');
    }
}

// Handle Catat Kegiatan button with validation for course name
function handleCatatKegiatan() {
    if (!currentUser) return;
    if (currentUser.academic_status === 'Kuliah' && (!currentUser.course_name || currentUser.course_name.trim() === '')) {
        // Prompt user to input course name first
        openCourseModal();
    } else {
        // All good, navigate to presensi panel
        navigateTo('presensi-panel');
    }
}

async function submitModalCourse() {
    const input = document.getElementById('modalCourseInput');
    if (!input) return;
    const course_name = input.value.trim();
    if (!course_name) {
        showToast("Nama Mata Kuliah tidak boleh kosong!", 3000, 'error');
        return;
    }
    
    try {
        const response = await fetch('/api/user/academic_status', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ academic_status: 'Kuliah', course_name: course_name })
        });
        const result = await response.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            const modal = document.getElementById('courseModal');
            if (modal) modal.classList.add('hidden');
            await fetchUserInfo();
            // After setting course, navigate to presensi panel
            navigateTo('presensi-panel');
        } else {
            showToast(result.error || "Gagal memperbarui status.", 3000, 'error');
        }
    } catch (e) {
        showToast("Gagal memperbarui status.", 3000, 'error');
    }
}

// File upload text updates listener
document.addEventListener('change', function(e) {
    if (e.target && e.target.id === 'izinFile') {
        const fileName = e.target.files[0] ? e.target.files[0].name : "Pilih File...";
        document.querySelector('.file-upload-text').textContent = fileName;
    }
});

// App Entry Point
document.addEventListener('DOMContentLoaded', () => {
    // Start Clock
    setInterval(updateClock, 1000);
    updateClock();
    
    // Fetch initial profile
    fetchUserInfo();
    
    // Fetch stats
    fetchStats();
    
    // Check initial attendance
    fetchAttendanceStatus();
    
    // Local storage theme load
    const savedTheme = localStorage.getItem('theme');
    const darkModeToggle = document.getElementById('prefDarkMode');
    if (savedTheme === 'dark') {
        document.body.classList.add('dark-theme');
        if (darkModeToggle) darkModeToggle.checked = true;
    }
    
    // Hide dropdown on click outside
    document.addEventListener('click', (e) => {
        const notifBtn = document.getElementById('btnNotification');
        const notifDropdown = document.getElementById('notificationDropdown');
        if (notifBtn && notifDropdown && !notifBtn.contains(e.target) && !notifDropdown.contains(e.target)) {
            notifDropdown.classList.add('hidden');
        }
    });
});

// Recent Activities CRUD Handlers
async function fetchRecentActivities() {
    const listEl = document.getElementById('recentActivitiesList');
    if (!listEl) return;
    
    listEl.innerHTML = '<div class="loading-spinner">Memuat data...</div>';
    
    let typeParam = '';
    if (currentUser && currentUser.role === 'Mahasiswa Magang') {
        typeParam = `?type=${currentUser.academic_status === 'Kuliah' ? 'Kuliah' : 'Magang'}`;
    }
    
    try {
        const res = await fetch(`/api/presensi/activities${typeParam}`);
        const data = await res.json();
        
        if (data.length === 0) {
            listEl.innerHTML = '<div class="loading-spinner">Belum ada kegiatan yang dicatat hari ini.</div>';
            return;
        }
        
        listEl.innerHTML = data.map(r => {
            const escapedNotes = (r.notes || '').replace(/'/g, "\\'").replace(/"/g, '&quot;');
            const escapedTitle = (r.activity_title || '').replace(/'/g, "\\'").replace(/"/g, '&quot;');
            return `
            <div class="riwayat-card recent-activity-card">
                <div class="riwayat-card-left">
                    <h4 class="recent-activity-title">${r.activity_title}</h4>
                    <span class="date">${formatDateIndo(r.date)}</span>
                    <span class="time">Waktu: ${r.time_in} s/d ${r.time_out}</span>
                    <span class="notes">Status: <strong class="badge-status badge-${r.status.toLowerCase().replace(/\s+/g, '-')} recent-activity-status-wrapper">${r.status}</strong></span>
                    ${r.notes ? `<span class="notes recent-activity-notes">Catatan: ${r.notes}</span>` : ''}
                </div>
                <div class="riwayat-card-right recent-activity-actions">
                    <button class="btn-secondary btn-edit" onclick="openEditActivityModal(${r.id}, '${r.date}', '${escapedTitle}', '${r.time_in}', '${r.time_out}', '${r.status}', '${escapedNotes}')">Edit</button>
                    <button class="btn-delete" onclick="deleteActivity(${r.id})">Hapus</button>
                </div>
            </div>`;
        }).join('');
    } catch (e) {
        listEl.innerHTML = '<div class="loading-spinner">Gagal memuat data.</div>';
    }
}

async function deleteActivity(id) {
    if (!confirm('Apakah Anda yakin ingin menghapus catatan kegiatan ini?')) return;
    
    try {
        const res = await fetch(`/api/presensi/${id}`, { method: 'DELETE' });
        const result = await res.json();
        
        if (result.success) {
            showToast(result.message, 3000, 'success');
            fetchRecentActivities();
            fetchStats();
            fetchAttendanceStatus();
            fetchRiwayat();
        } else {
            showToast(result.error, 3000, 'error');
        }
    } catch (e) {
        showToast("Gagal menghapus kegiatan.", 3000, 'error');
    }
}

function openEditActivityModal(id, date, title, time_in, time_out, status, notes) {
    const modal = document.getElementById('editActivityModal');
    if (!modal) return;
    
    document.getElementById('editActivityId').value = id;
    document.getElementById('editActivityDate').value = date;
    document.getElementById('editActivityTitle').value = title;
    document.getElementById('editActivityTimeIn').value = time_in;
    document.getElementById('editActivityTimeOut').value = time_out;
    document.getElementById('editActivityStatus').value = status;
    document.getElementById('editActivityNotes').value = notes;
    
    modal.classList.remove('hidden');
}

function closeEditActivityModal() {
    const modal = document.getElementById('editActivityModal');
    if (modal) modal.classList.add('hidden');
}

async function submitEditActivity(e) {
    e.preventDefault();
    
    const id = document.getElementById('editActivityId').value;
    const date = document.getElementById('editActivityDate').value;
    const title = document.getElementById('editActivityTitle').value;
    const time_in = document.getElementById('editActivityTimeIn').value;
    const time_out = document.getElementById('editActivityTimeOut').value;
    const status = document.getElementById('editActivityStatus').value;
    const notes = document.getElementById('editActivityNotes').value;
    
    try {
        const res = await fetch(`/api/presensi/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                date,
                activity_title: title,
                time_in,
                time_out,
                status,
                notes
            })
        });
        
        const result = await res.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            closeEditActivityModal();
            fetchRecentActivities();
            fetchStats();
            fetchAttendanceStatus();
            fetchRiwayat();
        } else {
            showToast(result.error, 3000, 'error');
        }
    } catch (err) {
        showToast("Gagal memperbarui kegiatan.", 3000, 'error');
    }
}

// ================= ADMIN DASHBOARD FUNCTIONS =================

function switchAdminTab(tabName) {
    document.querySelectorAll('.admin-tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.admin-tab-content').forEach(content => content.classList.add('hidden'));

    if (tabName === 'izin') {
        document.getElementById('adminTabBtnIzin').classList.add('active');
        document.getElementById('adminTabIzin').classList.remove('hidden');
    } else if (tabName === 'users') {
        document.getElementById('adminTabBtnUsers').classList.add('active');
        document.getElementById('adminTabUsers').classList.remove('hidden');
    } else if (tabName === 'presensi') {
        document.getElementById('adminTabBtnPresensi').classList.add('active');
        document.getElementById('adminTabPresensi').classList.remove('hidden');
    }
}

async function fetchAdminData() {
    try {
        const statsRes = await fetch('/api/admin/stats');
        if (statsRes.ok) {
            const stats = await statsRes.json();
            document.getElementById('adminStatUsers').textContent = stats.total_users;
            document.getElementById('adminStatToday').textContent = stats.today_presensi;
            document.getElementById('adminStatIzin').textContent = stats.pending_izin;
            document.getElementById('adminStatTotal').textContent = stats.total_presensi;
        }

        fetchAdminIzin();
        fetchAdminUsers();
        fetchAdminPresensi();
    } catch (err) {
        console.error("Error fetching admin data:", err);
    }
}

async function fetchAdminIzin() {
    const container = document.getElementById('adminIzinContainer');
    try {
        const res = await fetch('/api/admin/izin');
        const data = await res.json();

        if (data.length === 0) {
            container.innerHTML = '<p style="font-size: 13px; color: #64748b; padding: 10px 0;">Tidak ada pengajuan izin.</p>';
            return;
        }

        let html = '<table class="admin-table"><thead><tr><th>User</th><th>Jenis</th><th>Tanggal</th><th>Alasan</th><th>Status</th><th>Aksi</th></tr></thead><tbody>';
        data.forEach(item => {
            let actions = item.status === 'Pending' ? `
                <button onclick="updateIzinStatus(${item.id}, 'Disetujui')" style="background:#10b981; color:white; border:none; padding:4px 8px; border-radius:6px; font-size:11px; cursor:pointer;">Setujui</button>
                <button onclick="updateIzinStatus(${item.id}, 'Ditolak')" style="background:#ef4444; color:white; border:none; padding:4px 8px; border-radius:6px; font-size:11px; cursor:pointer; margin-left:4px;">Tolak</button>
            ` : `<span style="font-size:11px; color:#64748b;">Selesai</span>`;

            html += `<tr>
                <td><strong>${item.fullname}</strong><br><small style="color:#64748b;">${item.username}</small></td>
                <td>${item.type}</td>
                <td>${item.start_date} s/d ${item.end_date}</td>
                <td>${item.reason}</td>
                <td><span class="badge-status badge-${item.status === 'Disetujui' ? 'approved' : (item.status === 'Ditolak' ? 'rejected' : 'pending')}">${item.status}</span></td>
                <td>${actions}</td>
            </tr>`;
        });
        html += 'tbody></table>';
        container.innerHTML = html;
    } catch (err) {
        container.innerHTML = '<p style="color:red;">Gagal memuat data izin.</p>';
    }
}

async function updateIzinStatus(id, newStatus) {
    try {
        const res = await fetch(`/api/admin/izin/${id}/status`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: newStatus })
        });
        const result = await res.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            fetchAdminData();
        } else {
            showToast(result.error, 3000, 'error');
        }
    } catch (err) {
        showToast('Gagal memproses izin', 3000, 'error');
    }
}

async function fetchAdminUsers() {
    const container = document.getElementById('adminUsersContainer');
    try {
        const res = await fetch('/api/admin/users');
        const data = await res.json();

        let html = '<table class="admin-table"><thead><tr><th>Nama</th><th>Username</th><th>Peran</th><th>Password (Enkripsi)</th><th>Aksi</th></tr></thead><tbody>';
        data.forEach(u => {
            const shortHash = u.password ? (u.password.length > 20 ? u.password.substring(0, 20) + '...' : u.password) : '-';
            html += `<tr>
                <td><strong>${u.fullname}</strong><br><small style="color:#64748b;">${u.nip || 'NIP/NIM: -'}</small></td>
                <td>${u.username}</td>
                <td>${u.role}</td>
                <td><code style="background:#f1f5f9; color:#475569; padding:2px 6px; border-radius:4px; font-size:10px;" title="${u.password}">${shortHash}</code></td>
                <td>
                    <button onclick="adminResetUserPassword(${u.id}, '${u.fullname}')" style="background:#3b82f6; color:white; border:none; padding:4px 8px; border-radius:6px; font-size:11px; cursor:pointer; margin-right:4px;">Ganti Pass</button>
                    <button onclick="deleteUserByAdmin(${u.id})" style="background:#ef4444; color:white; border:none; padding:4px 8px; border-radius:6px; font-size:11px; cursor:pointer;">Hapus</button>
                </td>
            </tr>`;
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (err) {
        container.innerHTML = '<p style="color:red;">Gagal memuat pengguna.</p>';
    }
}

async function adminResetUserPassword(userId, fullname) {
    const newPass = prompt(`Masukkan password baru untuk pengguna: ${fullname}`);
    if (!newPass) return;
    if (newPass.trim().length < 6) {
        alert("Password minimal 6 karakter!");
        return;
    }
    try {
        const res = await fetch(`/api/admin/users/${userId}/reset_password`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ new_password: newPass.trim() })
        });
        const result = await res.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            fetchAdminData();
        } else {
            showToast(result.error, 3000, 'error');
        }
    } catch (err) {
        showToast('Gagal mereset password pengguna.', 3000, 'error');
    }
}

async function deleteUserByAdmin(userId) {
    if (!confirm('Apakah Anda yakin ingin menghapus pengguna ini beserta seluruh data presensinya?')) return;
    try {
        const res = await fetch(`/api/admin/users/${userId}`, { method: 'DELETE' });
        const result = await res.json();
        if (result.success) {
            showToast(result.message, 3000, 'success');
            fetchAdminData();
        } else {
            showToast(result.error, 3000, 'error');
        }
    } catch (err) {
        showToast('Gagal menghapus pengguna.', 3000, 'error');
    }
}

async function fetchAdminPresensi() {
    const container = document.getElementById('adminPresensiContainer');
    try {
        const res = await fetch('/api/admin/presensi');
        const data = await res.json();

        if (data.length === 0) {
            container.innerHTML = '<p style="font-size: 13px; color: #64748b;">Belum ada catatan presensi.</p>';
            return;
        }

        let html = '<table class="admin-table"><thead><tr><th>User</th><th>Tanggal</th><th>Judul Kegiatan</th><th>Jam</th><th>Metode</th></tr></thead><tbody>';
        data.forEach(p => {
            html += `<tr>
                <td><strong>${p.fullname}</strong></td>
                <td>${p.date}</td>
                <td>${p.activity_title}</td>
                <td>${p.time_in} - ${p.time_out}</td>
                <td><span class="badge-status badge-wfo">${p.status}</span></td>
            </tr>`;
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (err) {
        container.innerHTML = '<p style="color:red;">Gagal memuat data presensi.</p>';
    }
}


