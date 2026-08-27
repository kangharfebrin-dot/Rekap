// Global State & StorageDB Engine
let currentUser = null;
let currentAttendance = null;
let mockGpsEnabled = false;
let gpsWatchId = null;

// LocalStorage Data Manager (Client-Side Database for GitHub Pages)
const StorageDB = {
    init() {
        if (!localStorage.getItem('rekap_users')) {
            const initialUsers = [
                {
                    id: 1,
                    username: 'admin',
                    password: 'admin123',
                    fullname: 'Admin Staf Fakultas',
                    role: 'Staf Fakultas',
                    nip: '198706122015041001',
                    email: 'admin@fakultas.univ.ac.id',
                    phone: '081234567890',
                    profile_pic: 'default_avatar.svg',
                    academic_status: 'Magang',
                    course_name: ''
                },
                {
                    id: 2,
                    username: 'mahasiswa',
                    password: 'mhs123',
                    fullname: 'Budi Pratama (Mahasiswa)',
                    role: 'Mahasiswa Magang',
                    nip: '210101002',
                    email: 'budi@student.univ.ac.id',
                    phone: '085712345678',
                    profile_pic: 'default_avatar.svg',
                    academic_status: 'Magang',
                    course_name: ''
                }
            ];
            localStorage.setItem('rekap_users', JSON.stringify(initialUsers));
        }

        if (!localStorage.getItem('rekap_presensi')) {
            const today = new Date().toISOString().split('T')[0];
            const initialPresensi = [
                {
                    id: 1,
                    user_id: 2,
                    date: today,
                    activity_title: 'Bimbingan Laporan & Input Data Administrasi',
                    time_in: '08:00',
                    time_out: '16:00',
                    status: 'WFO',
                    notes: 'Kegiatan hari ini berjalan lancar.',
                    location_in: '-6.364444,106.828611',
                    activity_type: 'Magang',
                    course_name: ''
                }
            ];
            localStorage.setItem('rekap_presensi', JSON.stringify(initialPresensi));
        }

        if (!localStorage.getItem('rekap_izin')) {
            const today = new Date().toISOString().split('T')[0];
            const initialIzin = [
                {
                    id: 1,
                    user_id: 2,
                    type: 'Izin Sakit',
                    start_date: today,
                    end_date: today,
                    reason: 'Demam dan perlu istirahat dokter',
                    file_path: '',
                    status: 'Disetujui',
                    created_at: new Date().toLocaleDateString()
                }
            ];
            localStorage.setItem('rekap_izin', JSON.stringify(initialIzin));
        }
    },

    getUsers() {
        return JSON.parse(localStorage.getItem('rekap_users') || '[]');
    },
    setUsers(users) {
        localStorage.setItem('rekap_users', JSON.stringify(users));
    },

    getPresensi() {
        return JSON.parse(localStorage.getItem('rekap_presensi') || '[]');
    },
    setPresensi(presensi) {
        localStorage.setItem('rekap_presensi', JSON.stringify(presensi));
    },

    getIzin() {
        return JSON.parse(localStorage.getItem('rekap_izin') || '[]');
    },
    setIzin(izin) {
        localStorage.setItem('rekap_izin', JSON.stringify(izin));
    },

    getCurrentUser() {
        const userId = parseInt(localStorage.getItem('rekap_current_user_id') || '0');
        if (!userId) return null;
        const users = this.getUsers();
        return users.find(u => u.id === userId) || null;
    },
    setCurrentUserId(id) {
        if (id) {
            localStorage.setItem('rekap_current_user_id', String(id));
        } else {
            localStorage.removeItem('rekap_current_user_id');
        }
    }
};

// Initialize StorageDB on script load
StorageDB.init();

// Global authenticated fetch — fallback to StorageDB on static host
async function apiFetch(url, options = {}) {
    try {
        const response = await fetch(url, options);
        if (response.status === 401) {
            showToast('Sesi Anda telah habis. Silakan login kembali.', 3000, 'error');
            setTimeout(() => { navigateTo('login-panel'); }, 1000);
            throw new Error('Session expired');
        }
        return response;
    } catch (err) {
        // Fallback for static hosting (GitHub Pages)
        console.warn("Using StorageDB fallback for endpoint:", url);
        return null;
    }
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
    const panels = document.querySelectorAll('.app-panel');
    panels.forEach(p => p.classList.add('hidden'));
    
    const target = document.getElementById(panelId);
    if (target) {
        target.classList.remove('hidden');
    }
    
    const notifDropdown = document.getElementById('notificationDropdown');
    if (notifDropdown) notifDropdown.classList.add('hidden');

    const appHeader = document.getElementById('appHeader');
    const bottomNav = document.querySelector('.bottom-nav');
    const isAuthPanel = ['login-panel', 'register-panel', 'reset-password-panel'].includes(panelId);

    if (isAuthPanel) {
        if (appHeader) appHeader.classList.add('hidden');
        if (bottomNav) bottomNav.classList.add('hidden');
    } else {
        if (appHeader) appHeader.classList.remove('hidden');
        if (bottomNav) bottomNav.classList.remove('hidden');
    }
    
    const appBody = document.querySelector('.app-body');
    if (appBody) appBody.scrollTop = 0;
    
    if (panelId === 'dashboard-panel') {
        fetchStats();
        fetchAttendanceStatus();
        fetchRecentActivities();
        const listTypeLabel = document.getElementById('presensiListType');
        if (currentUser && currentUser.role === 'Mahasiswa Magang') {
            if (listTypeLabel) listTypeLabel.textContent = currentUser.academic_status === 'Kuliah' ? 'Kuliah' : 'Magang';
        } else {
            if (listTypeLabel) listTypeLabel.textContent = 'Umum';
        }
    } else if (panelId === 'riwayat-panel') {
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
        const dateInput = document.getElementById('activityDate');
        if (dateInput) {
            dateInput.value = new Date().toISOString().split('T')[0];
        }
        
        const timeInInput = document.getElementById('activityTimeIn');
        if (timeInInput) {
            const now = new Date();
            timeInInput.value = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
        }
        
        const timeOutInput = document.getElementById('activityTimeOut');
        if (timeOutInput) {
            const now = new Date();
            const end = new Date(now.getTime() + 60 * 60 * 1000);
            timeOutInput.value = `${String(end.getHours()).padStart(2, '0')}:${String(end.getMinutes()).padStart(2, '0')}`;
        }
        
        const titleInput = document.getElementById('activityTitle');
        if (titleInput) titleInput.value = '';
        
        const notesInput = document.getElementById('activityNotes');
        if (notesInput) notesInput.value = '';
        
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

// Handle login/register client-side
function handleClientLogin(e) {
    if (e) e.preventDefault();
    const usernameInput = (document.getElementById('loginUsername').value || '').trim();
    const passwordInput = (document.getElementById('loginPassword').value || '').trim();
    const alertEl = document.getElementById('loginAlert');

    const users = StorageDB.getUsers();
    const user = users.find(u => u.username.toLowerCase() === usernameInput.toLowerCase() && u.password === passwordInput);

    if (user) {
        StorageDB.setCurrentUserId(user.id);
        currentUser = user;
        if (alertEl) alertEl.classList.add('hidden');
        showToast(`Selamat datang, ${user.fullname}!`, 3000, 'success');
        fetchUserInfo();
    } else {
        if (alertEl) {
            alertEl.className = 'alert-error';
            alertEl.classList.remove('hidden');
            alertEl.style.display = 'block';
            alertEl.style.backgroundColor = '#fef2f2';
            alertEl.style.color = '#b91c1c';
            alertEl.style.border = '1px solid #fca5a5';
            alertEl.style.padding = '12px';
            alertEl.style.borderRadius = '10px';
            alertEl.style.marginBottom = '15px';
            alertEl.textContent = '❌ Username atau Password salah!';
        } else {
            showToast('Username atau Password salah!', 3000, 'error');
        }
    }
}

function handleClientRegister(e) {
    e.preventDefault();
    const username = document.getElementById('regUsername').value.trim();
    const password = document.getElementById('regPassword').value.trim();
    const fullname = document.getElementById('regFullname').value.trim();
    const role = document.getElementById('regRole').value;
    const nip = document.getElementById('regNip').value.trim();
    const email = document.getElementById('regEmail').value.trim();
    const phone = document.getElementById('regPhone').value.trim();

    if (!username || !password || !fullname) {
        showToast('Username, Password, dan Nama Lengkap wajib diisi!', 3000, 'error');
        return;
    }

    const users = StorageDB.getUsers();
    if (users.some(u => u.username === username)) {
        showToast('Username telah digunakan! Pilih username lain.', 3000, 'error');
        return;
    }

    const newUser = {
        id: Date.now(),
        username,
        password,
        fullname,
        role,
        nip,
        email,
        phone,
        profile_pic: 'default_avatar.svg',
        academic_status: 'Magang',
        course_name: ''
    };

    users.push(newUser);
    StorageDB.setUsers(users);
    StorageDB.setCurrentUserId(newUser.id);
    currentUser = newUser;

    showToast('Registrasi akun berhasil!', 3000, 'success');
    fetchUserInfo();
}

function handleClientResetPassword(e) {
    e.preventDefault();
    const username = document.getElementById('resetUsername').value.trim();
    const verifier = document.getElementById('resetVerifier').value.trim();
    const newPassword = document.getElementById('resetNewPassword').value.trim();

    const users = StorageDB.getUsers();
    const user = users.find(u => u.username === username && (u.email === verifier || u.nip === verifier));

    if (user) {
        user.password = newPassword;
        StorageDB.setUsers(users);
        showToast('Password berhasil diperbarui! Silakan login.', 3000, 'success');
        navigateTo('login-panel');
    } else {
        showToast('Username dan Email/NIP tidak cocok!', 3000, 'error');
    }
}

function handleLogout() {
    StorageDB.setCurrentUserId(null);
    currentUser = null;
    showToast('Anda telah keluar.', 2000, 'info');
    navigateTo('login-panel');
}

// Handle click on PRESENSI / Catat button
function handleCatatKegiatan() {
    if (!currentUser) {
        navigateTo('login-panel');
        return;
    }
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
        liveMap = L.map('liveMap', {
            zoomControl: true,
            attributionControl: false,
            dragging: true,
            scrollWheelZoom: false
        }).setView([lat, lon], 17);

        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
        }).addTo(liveMap);
    } else {
        liveMap.setView([lat, lon], 17);
    }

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

    if (liveMarker) {
        liveMarker.setLatLng([lat, lon]);
    } else {
        liveMarker = L.marker([lat, lon], { icon }).addTo(liveMap);
        liveMarker.bindPopup('<b>📍 Lokasi Anda</b>').openPopup();
    }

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
            initLiveMap(lat, lon, acc);

            if (firstFix) {
                firstFix = false;
                gpsStatus.textContent = '✅ Lokasi terdeteksi. Mengambil alamat...';
                const alamat = await reverseGeocode(lat, lon);
                if (alamat) {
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

function toggleNotifications() {
    const dropdown = document.getElementById('notificationDropdown');
    if (dropdown) dropdown.classList.toggle('hidden');
}

function clearNotifications() {
    const body = document.getElementById('notifBody');
    if (body) body.innerHTML = '<div class="loading-spinner">Tidak ada pemberitahuan baru</div>';
    const badge = document.getElementById('notifBadge');
    if (badge) badge.classList.add('hidden');
}

function showToast(message, duration = 3000, type = 'info') {
    const toast = document.getElementById('toast');
    const toastMsg = document.getElementById('toastMessage');
    if (!toast || !toastMsg) return;
    
    toastMsg.textContent = message;
    toast.className = 'toast';
    if (type === 'success') toast.classList.add('toast-success');
    if (type === 'error') toast.classList.add('toast-error');
    
    toast.classList.remove('hidden');
    setTimeout(() => { toast.classList.add('hidden'); }, duration);
}

// Stats calculator
function fetchStats() {
    if (!currentUser) return;
    const presensiList = StorageDB.getPresensi().filter(p => p.user_id === currentUser.id);
    const izinList = StorageDB.getIzin().filter(i => i.user_id === currentUser.id && i.status === 'Disetujui');

    const presentDays = new Set(presensiList.map(p => p.date)).size;
    const wfoDays = presensiList.filter(p => p.status === 'WFO' || p.status === 'Tatap Muka').length;
    const wfhDays = presensiList.filter(p => p.status === 'WFH' || p.status === 'Daring').length;
    const izinDays = izinList.length;

    const elPresent = document.getElementById('statPresent');
    const elWfo = document.getElementById('statWFO');
    const elWfh = document.getElementById('statWFH');
    const elIzin = document.getElementById('statIzin');

    if (elPresent) elPresent.textContent = presentDays;
    if (elWfo) elWfo.textContent = wfoDays;
    if (elWfh) elWfh.textContent = wfhDays;
    if (elIzin) elIzin.textContent = izinDays;
}

// Fetch User Profile info
function fetchUserInfo() {
    currentUser = StorageDB.getCurrentUser();
    if (!currentUser) {
        navigateTo('login-panel');
        return;
    }
    
    const userName = document.getElementById('userName');
    if (userName) userName.textContent = currentUser.fullname;
    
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
                const menuLabel = document.getElementById('menuLabelPresensi');
                if (menuLabel) menuLabel.textContent = 'KULIAH';
            } else {
                if (btnKuliah) btnKuliah.classList.remove('active');
                if (btnMagang) btnMagang.classList.add('active');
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
    
    const avatarSrc = './static/uploads/avatars/default_avatar.svg';
    const userAvatar = document.getElementById('userAvatar');
    if (userAvatar) userAvatar.src = avatarSrc;
    
    const editAvatar = document.getElementById('profileEditAvatar');
    if (editAvatar) editAvatar.src = avatarSrc;
    
    if (currentUser.role === 'Staf Fakultas') {
        if (headerRoleToggle) headerRoleToggle.classList.add('hidden');
        if (userRoleEl) {
            userRoleEl.classList.remove('hidden');
            userRoleEl.textContent = '👑 Administrator';
        }
        navigateTo('admin-dashboard-panel');
        fetchAdminData();
    } else {
        navigateTo('dashboard-panel');
        updateDynamicUI();
    }
}

function updateDynamicUI() {
    if (!currentUser) return;
    
    const isKuliah = currentUser.academic_status === 'Kuliah';
    
    const statWFO = document.getElementById('statLabelWFO');
    const statWFH = document.getElementById('statLabelWFH');
    if (statWFO) statWFO.textContent = isKuliah ? 'Tatap Muka' : 'WFO';
    if (statWFH) statWFH.textContent = isKuliah ? 'Daring' : 'WFH';
    
    const labelStatus = document.getElementById('labelActivityStatus');
    const selectStatus = document.getElementById('activityStatus');
    
    if (labelStatus) labelStatus.textContent = isKuliah ? 'Metode Kuliah' : 'Metode Kerja';
    
    if (selectStatus) {
        const currentVal = selectStatus.value;
        selectStatus.innerHTML = '';
        
        if (isKuliah) {
            selectStatus.insertAdjacentHTML('beforeend', '<option value="Tatap Muka">Tatap Muka (Luring)</option>');
            selectStatus.insertAdjacentHTML('beforeend', '<option value="Daring">Daring (Online)</option>');
            selectStatus.insertAdjacentHTML('beforeend', '<option value="Tugas Mandiri">Tugas Mandiri / Praktikum</option>');
        } else {
            selectStatus.insertAdjacentHTML('beforeend', '<option value="WFO">Work From Office (WFO)</option>');
            selectStatus.insertAdjacentHTML('beforeend', '<option value="WFH">Work From Home (WFH)</option>');
            selectStatus.insertAdjacentHTML('beforeend', '<option value="Dinas">Dinas Luar</option>');
        }
        
        if ([...selectStatus.options].some(opt => opt.value === currentVal)) {
            selectStatus.value = currentVal;
        }
    }
}

// Fetch Attendance Status
function fetchAttendanceStatus() {
    if (!currentUser) return;
    const today = new Date().toISOString().split('T')[0];
    const presensiList = StorageDB.getPresensi().filter(p => p.user_id === currentUser.id && p.date === today);
    
    const pBadge = document.getElementById('presensiBadge');
    const pDetail = document.getElementById('presensiStatusDetail');
    const dashTitle = document.getElementById('quickStatusTitle');
    const dashDesc = document.getElementById('quickStatusDesc');

    if (presensiList.length > 0) {
        const count = presensiList.length;
        const last = presensiList[presensiList.length - 1];
        
        if (pBadge) {
            pBadge.textContent = `${count} Kegiatan`;
            pBadge.className = "indicator-badge badge-approved";
        }
        if (pDetail) {
            pDetail.innerHTML = `Hari ini Anda mencatat <strong>${count} kegiatan</strong>.<br>Terakhir: <strong>${last.activity_title}</strong> (${last.time_in} - ${last.time_out})`;
        }
        if (dashTitle) dashTitle.textContent = `${count} Kegiatan Tercatat`;
        if (dashDesc) dashDesc.textContent = `Terakhir: ${last.activity_title} (${last.time_in}-${last.time_out})`;
    } else {
        if (pBadge) {
            pBadge.textContent = "Belum Ada";
            pBadge.className = "indicator-badge badge-pending";
        }
        if (pDetail) pDetail.textContent = "Anda belum mencatat kegiatan atau kehadiran hari ini.";
        if (dashTitle) dashTitle.textContent = "Belum Ada Kegiatan";
        if (dashDesc) dashDesc.textContent = "Silakan catat kegiatan harian Anda hari ini.";
    }
}

function fetchRecentActivities() {
    if (!currentUser) return;
    const container = document.getElementById('presensiListContent');
    if (!container) return;

    const list = StorageDB.getPresensi().filter(p => p.user_id === currentUser.id).slice(-5).reverse();
    if (list.length === 0) {
        container.innerHTML = '<div class="loading-spinner">Belum ada catatan kegiatan.</div>';
        return;
    }

    container.innerHTML = list.map(item => `
        <div class="riwayat-card">
            <div class="riwayat-card-left">
                <h4 style="margin: 0 0 4px 0; font-size: 14px; font-weight: 600; color: #1a3b6c;">${item.activity_title}</h4>
                <span class="date">${item.date}</span>
                <span class="time">Waktu: ${item.time_in} - ${item.time_out}</span>
            </div>
            <div class="riwayat-card-right">
                <span class="badge-status badge-approved">${item.status}</span>
            </div>
        </div>
    `).join('');
}

// Submit Activity & Attendance Form
function submitActivityForm(e) {
    e.preventDefault();
    if (!currentUser) return;

    const date = document.getElementById('activityDate').value;
    const activity_title = document.getElementById('activityTitle').value;
    const time_in = document.getElementById('activityTimeIn').value;
    const time_out = document.getElementById('activityTimeOut').value;
    const status = document.getElementById('activityStatus').value;
    const notes = document.getElementById('activityNotes').value;
    const lat = document.getElementById('gpsLat').textContent;
    const lon = document.getElementById('gpsLon').textContent;

    const location_in = (lat !== '-' && lon !== '-') ? `${lat},${lon}` : 'Lokasi GPS';

    const presensiList = StorageDB.getPresensi();
    const newRecord = {
        id: Date.now(),
        user_id: currentUser.id,
        date,
        activity_title,
        time_in,
        time_out,
        status,
        notes,
        location_in,
        activity_type: currentUser.academic_status || 'Magang',
        course_name: currentUser.course_name || ''
    };

    presensiList.push(newRecord);
    StorageDB.setPresensi(presensiList);

    showToast('Kegiatan berhasil dicatat!', 3000, 'success');
    document.getElementById('activityTitle').value = '';
    document.getElementById('activityNotes').value = '';

    fetchStats();
    fetchAttendanceStatus();
    setTimeout(() => navigateTo('dashboard-panel'), 1000);
}

// Submit Permission Form (Izin)
function submitIzinForm(e) {
    e.preventDefault();
    if (!currentUser) return;

    const type = document.getElementById('izinType').value;
    const start_date = document.getElementById('izinStartDate').value;
    const end_date = document.getElementById('izinEndDate').value;
    const reason = document.getElementById('izinReason').value;

    const izinList = StorageDB.getIzin();
    const newIzin = {
        id: Date.now(),
        user_id: currentUser.id,
        type,
        start_date,
        end_date,
        reason,
        file_path: '',
        status: 'Pending',
        created_at: new Date().toLocaleDateString()
    };

    izinList.push(newIzin);
    StorageDB.setIzin(izinList);

    showToast('Pengajuan izin berhasil dikirim!', 3000, 'success');
    document.getElementById('formIzin').reset();
    navigateTo('dashboard-panel');
}

// Switch History Tabs
function switchRiwayatTab(tab) {
    const pBtn = document.querySelectorAll('.tab-btn')[0];
    const iBtn = document.querySelectorAll('.tab-btn')[1];
    
    const pTab = document.getElementById('riwayat-presensi-tab');
    const iTab = document.getElementById('riwayat-izin-tab');
    
    if (tab === 'presensi') {
        if (pBtn) pBtn.classList.add('active');
        if (iBtn) iBtn.classList.remove('active');
        if (pTab) pTab.classList.remove('hidden');
        if (iTab) iTab.classList.add('hidden');
    } else {
        if (pBtn) pBtn.classList.remove('active');
        if (iBtn) iBtn.classList.add('active');
        if (pTab) pTab.classList.add('hidden');
        if (iTab) iTab.classList.remove('hidden');
    }
}

// Fetch Riwayat Logs
function fetchRiwayat() {
    if (!currentUser) return;
    const pList = document.getElementById('riwayatPresensiList');
    const iList = document.getElementById('riwayatIzinList');
    
    const monthInput = document.getElementById('riwayatMonthFilter');
    const selectedMonth = monthInput ? monthInput.value : '';

    const presensiList = StorageDB.getPresensi().filter(p => p.user_id === currentUser.id && (!selectedMonth || p.date.startsWith(selectedMonth)));
    const izinList = StorageDB.getIzin().filter(i => i.user_id === currentUser.id && (!selectedMonth || i.start_date.startsWith(selectedMonth)));

    if (pList) {
        if (presensiList.length === 0) {
            pList.innerHTML = '<div class="loading-spinner">Tidak ada riwayat kegiatan.</div>';
        } else {
            pList.innerHTML = presensiList.map(r => `
                <div class="riwayat-card">
                    <div class="riwayat-card-left">
                        <h4 style="margin: 0 0 4px 0; font-size: 14px; font-weight: 600; color: #1a3b6c;">${r.activity_title}</h4>
                        <span class="date">${formatDateIndo(r.date)}</span>
                        <span class="time">Waktu: ${r.time_in} s/d ${r.time_out}</span>
                        ${r.notes ? `<span class="notes">Keterangan: ${r.notes}</span>` : ''}
                    </div>
                    <div class="riwayat-card-right">
                        <span class="badge-status badge-approved">${r.status}</span>
                    </div>
                </div>
            `).join('');
        }
    }

    if (iList) {
        if (izinList.length === 0) {
            iList.innerHTML = '<div class="loading-spinner">Tidak ada riwayat izin.</div>';
        } else {
            iList.innerHTML = izinList.map(r => {
                let badgeClass = 'badge-pending';
                if (r.status === 'Disetujui') badgeClass = 'badge-approved';
                if (r.status === 'Ditolak') badgeClass = 'badge-rejected';
                
                return `
                    <div class="riwayat-card">
                        <div class="riwayat-card-left">
                            <span class="date">${r.type}</span>
                            <span class="time">Periode: ${formatDateIndo(r.start_date)} s/d ${formatDateIndo(r.end_date)}</span>
                            <span class="notes">Alasan: ${r.reason}</span>
                        </div>
                        <div class="riwayat-card-right">
                            <span class="badge-status ${badgeClass}">${r.status}</span>
                        </div>
                    </div>
                `;
            }).join('');
        }
    }
}

// Export data to CSV Blob (Client-Side)
function exportData() {
    if (!currentUser) return;
    const monthInput = document.getElementById('riwayatMonthFilter');
    const selectedMonth = monthInput ? monthInput.value : '';

    const list = StorageDB.getPresensi().filter(p => p.user_id === currentUser.id && (!selectedMonth || p.date.startsWith(selectedMonth)));

    let csvContent = "data:text/csv;charset=utf-8,";
    csvContent += "No,Tanggal,Judul Kegiatan,Jam Mulai,Jam Selesai,Metode/Status,Keterangan\n";

    list.forEach((r, idx) => {
        csvContent += `${idx + 1},"${r.date}","${r.activity_title}","${r.time_in}","${r.time_out}","${r.status}","${r.notes || ''}"\n`;
    });

    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", `Rekap_Presensi_${currentUser.username}_${selectedMonth || 'all'}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    showToast('File CSV berhasil diunduh!', 3000, 'success');
}

// Templates list
function fetchTemplates() {
    const listEl = document.getElementById('templateList');
    if (!listEl) return;

    const templates = [
        { name: 'Template Surat Sakit.docx', description: 'Digunakan untuk mengajukan izin sakit dengan surat keterangan dokter.' },
        { name: 'Template Surat Izin Keperluan Pribadi.docx', description: 'Digunakan untuk mengajukan izin keperluan keluarga atau mendesak.' },
        { name: 'Template Surat Perjalanan Dinas.docx', description: 'Digunakan untuk perjalanan dinas atau tugas luar fakultas.' }
    ];

    listEl.innerHTML = templates.map(t => `
        <div class="template-card">
            <div class="template-info">
                <h4>${t.name}</h4>
                <p>${t.description}</p>
            </div>
            <button onclick="showToast('Unduhan template siap!', 2000, 'success')" class="download-btn" title="Unduh Template">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                    <polyline points="7 10 12 15 17 10"></polyline>
                    <line x1="12" y1="15" x2="12" y2="3"></line>
                </svg>
            </button>
        </div>
    `).join('');
}

function populateProfileForm() {
    if (!currentUser) return;
    const nameEl = document.getElementById('profileFullname');
    const nipEl = document.getElementById('profileNip');
    const emailEl = document.getElementById('profileEmail');
    const phoneEl = document.getElementById('profilePhone');

    if (nameEl) nameEl.value = currentUser.fullname || '';
    if (nipEl) nipEl.value = currentUser.nip || '';
    if (emailEl) emailEl.value = currentUser.email || '';
    if (phoneEl) phoneEl.value = currentUser.phone || '';
}

function submitProfileForm(e) {
    e.preventDefault();
    if (!currentUser) return;

    const users = StorageDB.getUsers();
    const user = users.find(u => u.id === currentUser.id);

    if (user) {
        user.fullname = document.getElementById('profileFullname').value;
        user.nip = document.getElementById('profileNip').value;
        user.email = document.getElementById('profileEmail').value;
        user.phone = document.getElementById('profilePhone').value;

        StorageDB.setUsers(users);
        currentUser = user;
        showToast('Profil berhasil diperbarui!', 3000, 'success');
        fetchUserInfo();
    }
}

function submitPasswordForm(e) {
    e.preventDefault();
    if (!currentUser) return;

    const oldPass = document.getElementById('profileOldPassword').value;
    const newPass = document.getElementById('profileNewPassword').value;

    const users = StorageDB.getUsers();
    const user = users.find(u => u.id === currentUser.id);

    if (user && user.password === oldPass) {
        user.password = newPass;
        StorageDB.setUsers(users);
        showToast('Password berhasil diperbarui!', 3000, 'success');
        document.getElementById('profileOldPassword').value = '';
        document.getElementById('profileNewPassword').value = '';
    } else {
        showToast('Password lama tidak sesuai!', 3000, 'error');
    }
}

function setHeaderAcademicStatus(status, event) {
    if (event) event.stopPropagation();
    if (!currentUser) return;

    const users = StorageDB.getUsers();
    const user = users.find(u => u.id === currentUser.id);

    if (user) {
        user.academic_status = status;
        StorageDB.setUsers(users);
        currentUser = user;
        fetchUserInfo();
        showToast(`Status beralih ke Mode ${status}`, 2000, 'info');
    }
}

function setAcademicStatus(status) {
    setHeaderAcademicStatus(status, null);
}

function updateAcademicStatusUI(status, courseName) {
    const btnMagang = document.getElementById('statusBtnMagang');
    const btnKuliah = document.getElementById('statusBtnKuliah');
    const courseBox = document.getElementById('studentCourseDisplayBox');
    const courseText = document.getElementById('studentCourseNameText');

    if (status === 'Kuliah') {
        if (btnMagang) btnMagang.classList.remove('active');
        if (btnKuliah) btnKuliah.classList.add('active');
        if (courseBox) courseBox.classList.remove('hidden');
        if (courseText) courseText.textContent = courseName || 'Belum diisi';
    } else {
        if (btnKuliah) btnKuliah.classList.remove('active');
        if (btnMagang) btnMagang.classList.add('active');
        if (courseBox) courseBox.classList.add('hidden');
    }
}

function openCourseModal() {
    const modal = document.getElementById('courseModal');
    if (modal) modal.classList.remove('hidden');
}

function closeCourseModal() {
    const modal = document.getElementById('courseModal');
    if (modal) modal.classList.add('hidden');
}

function saveCourseName() {
    const input = document.getElementById('modalCourseInput');
    if (!input || !currentUser) return;

    const courseName = input.value.trim();
    if (!courseName) {
        showToast('Nama Mata Kuliah wajib diisi!', 2000, 'error');
        return;
    }

    const users = StorageDB.getUsers();
    const user = users.find(u => u.id === currentUser.id);

    if (user) {
        user.course_name = courseName;
        StorageDB.setUsers(users);
        currentUser = user;
        closeCourseModal();
        showToast('Mata Kuliah disimpan!', 2000, 'success');
        navigateTo('presensi-panel');
    }
}

// ADMIN DATA
function fetchAdminData() {
    if (!currentUser || currentUser.role !== 'Staf Fakultas') return;

    const users = StorageDB.getUsers();
    const presensiList = StorageDB.getPresensi();
    const izinList = StorageDB.getIzin();

    const elUsers = document.getElementById('adminTotalUsers');
    const elPresensi = document.getElementById('adminTotalPresensi');
    const elPending = document.getElementById('adminPendingIzin');

    if (elUsers) elUsers.textContent = users.length;
    if (elPresensi) elPresensi.textContent = presensiList.length;
    if (elPending) elPending.textContent = izinList.filter(i => i.status === 'Pending').length;

    fetchAdminIzin();
    fetchAdminUsers();
    fetchAdminPresensi();
}

function fetchAdminIzin() {
    const container = document.getElementById('adminIzinContainer');
    if (!container) return;

    const izinList = StorageDB.getIzin();
    const users = StorageDB.getUsers();

    if (izinList.length === 0) {
        container.innerHTML = '<p style="font-size: 13px; color: #64748b;">Belum ada pengajuan izin.</p>';
        return;
    }

    let html = '<table class="admin-table"><thead><tr><th>User</th><th>Jenis</th><th>Periode</th><th>Alasan</th><th>Status</th><th>Aksi</th></tr></thead><tbody>';
    izinList.forEach(item => {
        const u = users.find(usr => usr.id === item.user_id) || { fullname: 'Pengguna' };
        const actions = item.status === 'Pending' ? `
            <button onclick="updateIzinStatus(${item.id}, 'Disetujui')" style="background:#10b981; color:white; border:none; padding:4px 8px; border-radius:6px; font-size:11px; cursor:pointer; margin-right:4px;">Setujui</button>
            <button onclick="updateIzinStatus(${item.id}, 'Ditolak')" style="background:#ef4444; color:white; border:none; padding:4px 8px; border-radius:6px; font-size:11px; cursor:pointer;">Tolak</button>
        ` : `<span style="font-size:11px; color:#64748b;">Selesai</span>`;

        html += `<tr>
            <td><strong>${u.fullname}</strong></td>
            <td>${item.type}</td>
            <td>${item.start_date} s/d ${item.end_date}</td>
            <td>${item.reason}</td>
            <td><span class="badge-status badge-${item.status === 'Disetujui' ? 'approved' : (item.status === 'Ditolak' ? 'rejected' : 'pending')}">${item.status}</span></td>
            <td>${actions}</td>
        </tr>`;
    });
    html += '</tbody></table>';
    container.innerHTML = html;
}

function updateIzinStatus(id, newStatus) {
    const izinList = StorageDB.getIzin();
    const item = izinList.find(i => i.id === id);
    if (item) {
        item.status = newStatus;
        StorageDB.setIzin(izinList);
        showToast(`Izin diubah menjadi ${newStatus}`, 3000, 'success');
        fetchAdminData();
    }
}

function fetchAdminUsers() {
    const container = document.getElementById('adminUsersContainer');
    if (!container) return;

    const users = StorageDB.getUsers();
    let html = '<table class="admin-table"><thead><tr><th>Nama</th><th>Username</th><th>Peran</th><th>Aksi</th></tr></thead><tbody>';

    users.forEach(u => {
        html += `<tr>
            <td><strong>${u.fullname}</strong><br><small style="color:#64748b;">${u.nip || 'NIP/NIM: -'}</small></td>
            <td>${u.username}</td>
            <td>${u.role}</td>
            <td>
                <button onclick="adminResetUserPassword(${u.id}, '${u.fullname}')" style="background:#3b82f6; color:white; border:none; padding:4px 8px; border-radius:6px; font-size:11px; cursor:pointer; margin-right:4px;">Reset Pass</button>
                <button onclick="deleteUserByAdmin(${u.id})" style="background:#ef4444; color:white; border:none; padding:4px 8px; border-radius:6px; font-size:11px; cursor:pointer;">Hapus</button>
            </td>
        </tr>`;
    });
    html += '</tbody></table>';
    container.innerHTML = html;
}

function adminResetUserPassword(userId, fullname) {
    const newPass = prompt(`Masukkan password baru untuk pengguna: ${fullname}`);
    if (!newPass) return;

    const users = StorageDB.getUsers();
    const user = users.find(u => u.id === userId);
    if (user) {
        user.password = newPass.trim();
        StorageDB.setUsers(users);
        showToast('Password pengguna berhasil diubah!', 3000, 'success');
        fetchAdminUsers();
    }
}

function deleteUserByAdmin(userId) {
    if (!confirm('Apakah Anda yakin ingin menghapus pengguna ini?')) return;
    let users = StorageDB.getUsers();
    users = users.filter(u => u.id !== userId);
    StorageDB.setUsers(users);
    showToast('Pengguna berhasil dihapus!', 3000, 'success');
    fetchAdminUsers();
}

function fetchAdminPresensi() {
    const container = document.getElementById('adminPresensiContainer');
    if (!container) return;

    const presensiList = StorageDB.getPresensi();
    const users = StorageDB.getUsers();

    if (presensiList.length === 0) {
        container.innerHTML = '<p style="font-size: 13px; color: #64748b;">Belum ada catatan presensi.</p>';
        return;
    }

    let html = '<table class="admin-table"><thead><tr><th>User</th><th>Tanggal</th><th>Judul Kegiatan</th><th>Jam</th><th>Metode</th></tr></thead><tbody>';
    presensiList.forEach(p => {
        const u = users.find(usr => usr.id === p.user_id) || { fullname: 'Pengguna' };
        html += `<tr>
            <td><strong>${u.fullname}</strong></td>
            <td>${p.date}</td>
            <td>${p.activity_title}</td>
            <td>${p.time_in} - ${p.time_out}</td>
            <td><span class="badge-status badge-approved">${p.status}</span></td>
        </tr>`;
    });
    html += '</tbody></table>';
    container.innerHTML = html;
}

function formatDateIndo(dateStr) {
    if (!dateStr) return '-';
    try {
        const parts = dateStr.split('-');
        if (parts.length === 3) {
            const months = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
            return `${parts[2]} ${months[parseInt(parts[1]) - 1]} ${parts[0]}`;
        }
        return dateStr;
    } catch {
        return dateStr;
    }
}

// Initial event listeners on document load
document.addEventListener('DOMContentLoaded', () => {
    updateClock();
    setInterval(updateClock, 1000);

    const formPresensi = document.getElementById('formPresensi');
    if (formPresensi) formPresensi.addEventListener('submit', submitActivityForm);

    const formIzin = document.getElementById('formIzin');
    if (formIzin) formIzin.addEventListener('submit', submitIzinForm);

    const profileForm = document.getElementById('profileForm');
    if (profileForm) profileForm.addEventListener('submit', submitProfileForm);

    const passwordForm = document.getElementById('passwordForm');
    if (passwordForm) passwordForm.addEventListener('submit', submitPasswordForm);

    fetchUserInfo();
});
