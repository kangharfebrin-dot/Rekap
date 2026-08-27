"""
desktop_app/main.py
-------------------
Antarmuka Desktop Native berbasis CustomTkinter.
Didesain SAMA PERSIS seperti Perangkat Smartphone Mobile (Ukuran HP ~410x820):
- Bingkai HP (Smartphone Mockup) dengan Notch Speaker, Bezel Halus, & Bottom Home Indicator Bar.
- Header Dark Navy (#133863) dengan Foto Profil/Avatar, Nama, dan Toggle Pill [ MAGANG | KULIAH ].
- Card Utama Biru Navy (#133863) berisi Waktu Live (14.10 WIB), Tanggal, & 4 Tombol Putih Presensi/Izin/Riwayat/Template.
- Grid 4 Kartu Ringkasan Presensi Bulan Ini (Hadir, WFO/Tatap Muka, WFH/Daring, Izin/Sakit).
- Card Quick Banner Kegiatan Tercatat dengan aksen garis biru di sebelah kiri.
- Tampilan Form Login & Form Presensi/Izin/Riwayat 100% Responsif Mobile HP.
"""

import sys
import os
from datetime import datetime
import tkinter.simpledialog as simpledialog
import tkinter.filedialog as filedialog

# Pastikan folder desktop_app masuk ke sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import customtkinter as ctk
import tkinter.messagebox as messagebox

# Import logika bisnis
from database import init_db, get_db
from auth import login_user, register_user, reset_password_user
from presensi import check_status_hari_ini, catat_kegiatan
from riwayat import get_statistik, get_riwayat_semua
from export import export_ke_csv
from admin import (
    get_admin_stats, get_all_users, delete_user_by_admin, 
    get_all_izin, update_izin_status, admin_change_user_password,
    get_all_presensi, export_all_to_csv
)

# Inisialisasi tema visual
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

# Skema Warna SAMA PERSIS Web App Screenshot
NAVY_HEADER = "#133863"
BG_PAGE = "#ffffff"
BG_OUTER = "#0f172a"  # Slate dark gray background di luar bezel HP
TEXT_DARK = "#0f172a"
TEXT_MUTED = "#64748b"
COLOR_BLUE = "#2563eb"
COLOR_SUCCESS = "#10b981"
COLOR_WARNING = "#f59e0b"
COLOR_DANGER = "#ef4444"
BORDER_COLOR = "#e2e8f0"


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Presensi Mobile - Fakultas (Mobile View)")
        # Ukuran layar HP Smartphone Asli (Rasio 19.5:9)
        self.geometry("430x840")
        self.resizable(False, False)
        self.configure(fg_color=BG_OUTER)
        
        # State pengguna
        self.current_user = None
        self.current_academic_status = "Magang"
        self.current_view = "home"
        self.notifications = [
            {"title": "ℹ️ Presensi Berhasil", "desc": "Presensi WFO hari ini berhasil dicatat.", "time": "1 jam yang lalu"},
            {"title": "⚠️ Update Izin", "desc": "Pengajuan izin Sakit telah dikonfirmasi.", "time": "1 hari yang lalu"}
        ]

        # Container Utama Bingkai HP (Phone Mockup Shell)
        self.phone_frame = ctk.CTkFrame(
            self, width=410, height=820, corner_radius=36,
            fg_color=BG_PAGE, border_width=6, border_color="#1e293b"
        )
        self.phone_frame.place(relx=0.5, rely=0.5, anchor="center")
        self.phone_frame.pack_propagate(False)

        # Speaker Notch HP Atas
        notch_bar = ctk.CTkFrame(self.phone_frame, width=120, height=14, corner_radius=7, fg_color="#1e293b")
        notch_bar.pack(side="top", pady=(8, 4))

        # Content Screen Inside Phone
        self.screen = ctk.CTkFrame(self.phone_frame, fg_color=BG_PAGE, corner_radius=0)
        self.screen.pack(fill="both", expand=True)

        # Bottom Home Indicator Bar (Garis gesture navigasi bawah HP)
        home_bar_frame = ctk.CTkFrame(self.phone_frame, height=20, fg_color=BG_PAGE, corner_radius=0)
        home_bar_frame.pack(side="bottom", fill="x")
        
        home_indicator = ctk.CTkFrame(home_bar_frame, width=130, height=4, corner_radius=2, fg_color="#94a3b8")
        home_indicator.place(relx=0.5, rely=0.5, anchor="center")

        # Tampilkan layar login awal
        self.show_login_screen()

    def clear_screen(self):
        """Menghapus semua widget di dalam layar HP."""
        for widget in self.screen.winfo_children():
            widget.destroy()

    # ================= 1. LAYAR LOGIN (BENTUK HP - SCREENSHOT 3) =================
    
    def show_login_screen(self):
        self.clear_screen()

        scroll = ctk.CTkScrollableFrame(self.screen, fg_color=BG_PAGE)
        scroll.pack(fill="both", expand=True)

        # Container Card Login
        card = ctk.CTkFrame(scroll, corner_radius=24, fg_color="#ffffff", border_width=1, border_color=BORDER_COLOR)
        card.pack(fill="x", padx=16, pady=16)

        # Header Navy Atas (Rounded Top)
        card_header = ctk.CTkFrame(card, height=115, corner_radius=24, fg_color=NAVY_HEADER)
        card_header.pack(fill="x", side="top")
        card_header.pack_propagate(False)

        ctk.CTkLabel(card_header, text="Presensi Online", font=("Outfit", 24, "bold"), text_color="#ffffff").pack(anchor="w", padx=20, pady=(22, 2))
        ctk.CTkLabel(card_header, text="Sistem Informasi Rekap & Presensi Fakultas", font=("Outfit", 12), text_color="#cbd5e1").pack(anchor="w", padx=20, pady=(0, 15))

        # Blue Accent Line
        line_accent = ctk.CTkFrame(card, height=4, width=50, fg_color=COLOR_BLUE, corner_radius=2)
        line_accent.pack(pady=14)

        # Form Inputs
        form_frame = ctk.CTkFrame(card, fg_color="transparent")
        form_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(form_frame, text="USERNAME", font=("Outfit", 11, "bold"), text_color=TEXT_MUTED).pack(anchor="w", pady=(0, 4))
        self.entry_username = ctk.CTkEntry(form_frame, placeholder_text="Masukkan username Anda", height=44, corner_radius=10, fg_color="#f8fafc", border_color=BORDER_COLOR)
        self.entry_username.pack(fill="x", pady=(0, 14))

        ctk.CTkLabel(form_frame, text="PASSWORD", font=("Outfit", 11, "bold"), text_color=TEXT_MUTED).pack(anchor="w", pady=(0, 4))
        self.entry_password = ctk.CTkEntry(form_frame, placeholder_text="Masukkan password Anda", show="*", height=44, corner_radius=10, fg_color="#f8fafc", border_color=BORDER_COLOR)
        self.entry_password.pack(fill="x", pady=(0, 18))

        btn_login = ctk.CTkButton(
            form_frame, text="Masuk ke Dashboard", height=46, corner_radius=10,
            fg_color=NAVY_HEADER, hover_color="#0e2a4e", font=("Outfit", 14, "bold"),
            command=self.handle_login
        )
        btn_login.pack(fill="x", pady=(0, 15))
        
        links_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        links_frame.pack(fill="x", pady=(0, 15))

        forgot_link = ctk.CTkLabel(links_frame, text="Lupa Password?", text_color=TEXT_MUTED, cursor="hand2", font=("Outfit", 11))
        forgot_link.pack(side="left")
        forgot_link.bind("<Button-1>", lambda e: self.show_reset_password_screen())

        register_link = ctk.CTkLabel(links_frame, text="Belum punya akun? Daftar", text_color=NAVY_HEADER, cursor="hand2", font=("Outfit", 11, "bold"))
        register_link.pack(side="right")
        register_link.bind("<Button-1>", lambda e: self.show_register_screen())

        # Demo Info Box (Sama persis screenshot 3)
        demo_box = ctk.CTkFrame(form_frame, fg_color="#eff6ff", corner_radius=12, border_width=1, border_color="#bfdbfe")
        demo_box.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(demo_box, text="💡 Demo Akun:", font=("Outfit", 11, "bold"), text_color=NAVY_HEADER).pack(anchor="w", padx=12, pady=(10, 2))
        ctk.CTkLabel(
            demo_box, text="Gunakan username admin dan password admin123 untuk masuk sebagai Staf Fakultas.",
            font=("Outfit", 11), text_color="#1e40af", justify="left", wraplength=280
        ).pack(anchor="w", padx=12, pady=(0, 10))

        # Footer
        ctk.CTkLabel(card, text="© 2026 Fakultas Kepegawaian. All Rights Reserved.", font=("Outfit", 10), text_color=TEXT_MUTED).pack(pady=(0, 18))

    def handle_login(self):
        username = self.entry_username.get()
        password = self.entry_password.get()

        user, error = login_user(username, password)
        if error:
            messagebox.showerror("Login Gagal", error)
        else:
            self.current_user = user
            self.current_academic_status = user.get('academic_status') or 'Magang'
            self.show_dashboard_screen()

    def show_register_screen(self):
        self.clear_screen()

        scroll = ctk.CTkScrollableFrame(self.screen, fg_color=BG_PAGE)
        scroll.pack(fill="both", expand=True)

        card = ctk.CTkFrame(scroll, corner_radius=20, fg_color="#ffffff", border_width=1, border_color=BORDER_COLOR)
        card.pack(fill="x", padx=16, pady=20)

        ctk.CTkLabel(card, text="Daftar Akun Baru", font=("Outfit", 20, "bold"), text_color=NAVY_HEADER).pack(pady=(20, 10))

        self.reg_username = ctk.CTkEntry(card, placeholder_text="Username", height=40)
        self.reg_username.pack(fill="x", padx=20, pady=6)
        self.reg_password = ctk.CTkEntry(card, placeholder_text="Password", show="*", height=40)
        self.reg_password.pack(fill="x", padx=20, pady=6)
        self.reg_fullname = ctk.CTkEntry(card, placeholder_text="Nama Lengkap", height=40)
        self.reg_fullname.pack(fill="x", padx=20, pady=6)
        
        self.reg_role = ctk.CTkOptionMenu(card, values=["Mahasiswa Magang", "Staf Fakultas"], height=40)
        self.reg_role.pack(fill="x", padx=20, pady=6)

        ctk.CTkButton(card, text="Daftar", height=44, fg_color=NAVY_HEADER, font=("Outfit", 14, "bold"), command=self.handle_register).pack(fill="x", padx=20, pady=15)
        
        login_link = ctk.CTkLabel(card, text="Kembali ke Login", text_color=COLOR_BLUE, cursor="hand2", font=("Outfit", 12))
        login_link.pack(pady=(0, 20))
        login_link.bind("<Button-1>", lambda e: self.show_login_screen())

    def handle_register(self):
        success, msg = register_user(
            self.reg_username.get(),
            self.reg_password.get(),
            self.reg_fullname.get(),
            self.reg_role.get()
        )
        if success:
            messagebox.showinfo("Sukses", msg)
            self.show_login_screen()
        else:
            messagebox.showerror("Gagal", msg)

    def show_reset_password_screen(self):
        self.clear_screen()

        scroll = ctk.CTkScrollableFrame(self.screen, fg_color=BG_PAGE)
        scroll.pack(fill="both", expand=True)

        card = ctk.CTkFrame(scroll, corner_radius=20, fg_color="#ffffff", border_width=1, border_color=BORDER_COLOR)
        card.pack(fill="x", padx=16, pady=20)

        ctk.CTkLabel(card, text="Reset Password", font=("Outfit", 20, "bold"), text_color=NAVY_HEADER).pack(pady=(20, 10))

        self.reset_username = ctk.CTkEntry(card, placeholder_text="Username Anda", height=40)
        self.reset_username.pack(fill="x", padx=20, pady=6)

        self.reset_verifier = ctk.CTkEntry(card, placeholder_text="Email atau NIP terdaftar", height=40)
        self.reset_verifier.pack(fill="x", padx=20, pady=6)

        self.reset_new_pass = ctk.CTkEntry(card, placeholder_text="Password Baru (min 6 char)", show="*", height=40)
        self.reset_new_pass.pack(fill="x", padx=20, pady=6)

        ctk.CTkButton(card, text="Perbarui Password", height=44, fg_color=NAVY_HEADER, font=("Outfit", 14, "bold"), command=self.handle_reset_password).pack(fill="x", padx=20, pady=15)

        login_link = ctk.CTkLabel(card, text="Kembali ke Login", text_color=COLOR_BLUE, cursor="hand2", font=("Outfit", 12))
        login_link.pack(pady=(0, 20))
        login_link.bind("<Button-1>", lambda e: self.show_login_screen())

    def handle_reset_password(self):
        success, msg = reset_password_user(
            self.reset_username.get(),
            self.reset_verifier.get(),
            self.reset_new_pass.get()
        )
        if success:
            messagebox.showinfo("Sukses", msg)
            self.show_login_screen()
        else:
            messagebox.showerror("Gagal", msg)


    # ================= 2. LAYAR DASHBOARD HP (SCREENSHOT 1 & 2) =================

    def show_dashboard_screen(self):
        self.clear_screen()

        # --- 1. HEADER BAR NAVY HP (#133863) ---
        header = ctk.CTkFrame(self.screen, height=68, corner_radius=0, fg_color=NAVY_HEADER)
        header.pack(side="top", fill="x")
        header.pack_propagate(False)

        # Left Header: Avatar & Name + Segmented Pill Toggle
        user_info_frame = ctk.CTkFrame(header, fg_color="transparent")
        user_info_frame.pack(side="left", padx=12)

        # Profile Avatar Icon Circle
        ctk.CTkLabel(user_info_frame, text="🎓", font=("Segoe UI Emoji", 20)).pack(side="left", padx=(0, 8))

        # Column for Name & Segmented Pill Toggle
        name_toggle_col = ctk.CTkFrame(user_info_frame, fg_color="transparent")
        name_toggle_col.pack(side="left")

        ctk.CTkLabel(name_toggle_col, text=self.current_user['fullname'], font=("Outfit", 13, "bold"), text_color="#ffffff").pack(anchor="w")

        # Segmented Pill Container [ MAGANG | KULIAH ] (Identik Screenshot 1 & 2)
        if self.current_user['role'] != 'Staf Fakultas':
            pill_frame = ctk.CTkFrame(name_toggle_col, height=24, corner_radius=12, fg_color="#1f477a")
            pill_frame.pack(anchor="w", pady=(2, 0))

            is_magang = (self.current_academic_status == "Magang")

            self.btn_pill_magang = ctk.CTkButton(
                pill_frame, text="MAGANG", width=58, height=20, corner_radius=10,
                fg_color="#ffffff" if is_magang else "transparent",
                text_color=NAVY_HEADER if is_magang else "#94a3b8",
                font=("Outfit", 9, "bold"), command=lambda: self.switch_academic_status("Magang")
            )
            self.btn_pill_magang.pack(side="left", padx=2, pady=2)

            self.btn_pill_kuliah = ctk.CTkButton(
                pill_frame, text="KULIAH", width=58, height=20, corner_radius=10,
                fg_color="#ffffff" if not is_magang else "transparent",
                text_color=NAVY_HEADER if not is_magang else "#94a3b8",
                font=("Outfit", 9, "bold"), command=lambda: self.switch_academic_status("Kuliah")
            )
            self.btn_pill_kuliah.pack(side="left", padx=2, pady=2)

        # Right Header: Bell Icon & Logout Button
        right_frame = ctk.CTkFrame(header, fg_color="transparent")
        right_frame.pack(side="right", padx=12)

        btn_notif = ctk.CTkButton(
            right_frame, text="🔔²", width=34, height=32, corner_radius=8,
            fg_color="transparent", hover_color="#1e40af", text_color="#ffffff", font=("Segoe UI Emoji", 13),
            command=self.show_notifications_dialog
        )
        btn_notif.pack(side="left", padx=(0, 4))

        btn_logout = ctk.CTkButton(
            right_frame, text="[→", width=34, height=32, corner_radius=8,
            fg_color="transparent", hover_color="#b91c1c", text_color="#ffffff", font=("Outfit", 15, "bold"),
            command=self.handle_logout
        )
        btn_logout.pack(side="right")

        # --- 2. MAIN SCROLLABLE HP SCREEN CONTENT ---
        self.scroll_content = ctk.CTkScrollableFrame(self.screen, fg_color="transparent")
        self.scroll_content.pack(fill="both", expand=True, padx=14, pady=12)

        if self.current_user['role'] == 'Staf Fakultas':
            self.view_admin_home()
        else:
            self.view_home()

    def switch_academic_status(self, status):
        self.current_academic_status = status
        
        # Update pills
        is_magang = (status == "Magang")
        self.btn_pill_magang.configure(
            fg_color="#ffffff" if is_magang else "transparent",
            text_color=NAVY_HEADER if is_magang else "#94a3b8"
        )
        self.btn_pill_kuliah.configure(
            fg_color="#ffffff" if not is_magang else "transparent",
            text_color=NAVY_HEADER if not is_magang else "#94a3b8"
        )

        # Update DB
        conn = get_db()
        conn.execute('UPDATE users SET academic_status = ? WHERE id = ?', (status, self.current_user['id']))
        conn.commit()
        conn.close()

        self.current_user['academic_status'] = status
        self.view_home()

    def show_notifications_dialog(self):
        msg = "Pemberitahuan Sistem:\n\n"
        for n in self.notifications:
            msg += f"{n['title']}\n{n['desc']}\n({n['time']})\n\n"
        messagebox.showinfo("Pemberitahuan", msg)

    def handle_logout(self):
        self.current_user = None
        self.show_login_screen()

    def clear_scroll_content(self):
        for widget in self.scroll_content.winfo_children():
            widget.destroy()

    # --- VIEW: BERANDA HP (100% IDENTIK SCREENSHOT 1 & 2) ---
    def view_home(self):
        self.clear_scroll_content()

        now = datetime.now()
        date_str = now.strftime('%A, %d %b %Y')
        time_str = now.strftime('%H.%M WIB')

        # === 1. CARD UTAMA BIRU NAVY (#133863) (SCREENSHOT 1 & 2) ===
        main_blue_card = ctk.CTkFrame(self.scroll_content, fg_color=NAVY_HEADER, corner_radius=20)
        main_blue_card.pack(fill="x", pady=(0, 16))

        ctk.CTkLabel(main_blue_card, text=date_str, font=("Outfit", 13), text_color="#cbd5e1").pack(pady=(18, 2))
        ctk.CTkLabel(main_blue_card, text=time_str, font=("Outfit", 26, "bold"), text_color="#ffffff").pack(pady=(0, 14))

        # Horizontal Divider Line inside blue card
        divider = ctk.CTkFrame(main_blue_card, height=1, fg_color="#24497d")
        divider.pack(fill="x", padx=20, pady=(0, 14))

        # 4 WHITE SQUARE BUTTONS GRID
        grid_frame = ctk.CTkFrame(main_blue_card, fg_color="transparent")
        grid_frame.pack(fill="x", padx=14, pady=(0, 18))
        grid_frame.columnconfigure((0, 1, 2, 3), weight=1)

        b1_label = "MAGANG" if self.current_academic_status == "Magang" else "KULIAH"

        b1 = ctk.CTkButton(grid_frame, text=f"📋\n\n{b1_label}", font=("Outfit", 10, "bold"), height=72, fg_color="#ffffff", text_color=NAVY_HEADER, hover_color="#f8fafc", corner_radius=14, command=self.view_presensi)
        b1.grid(row=0, column=0, padx=4, sticky="nsew")

        b2 = ctk.CTkButton(grid_frame, text="✉️\n\nIZIN", font=("Outfit", 10, "bold"), height=72, fg_color="#ffffff", text_color=NAVY_HEADER, hover_color="#f8fafc", corner_radius=14, command=self.view_izin)
        b2.grid(row=0, column=1, padx=4, sticky="nsew")

        b3 = ctk.CTkButton(grid_frame, text="📋\n\nRIWAYAT", font=("Outfit", 10, "bold"), height=72, fg_color="#ffffff", text_color=NAVY_HEADER, hover_color="#f8fafc", corner_radius=14, command=self.view_riwayat)
        b3.grid(row=0, column=2, padx=4, sticky="nsew")

        b4 = ctk.CTkButton(grid_frame, text="📥\n\nTEMPLATE", font=("Outfit", 10, "bold"), height=72, fg_color="#ffffff", text_color=NAVY_HEADER, hover_color="#f8fafc", corner_radius=14, command=self.view_template)
        b4.grid(row=0, column=3, padx=4, sticky="nsew")

        # === 2. RINGKASAN PRESENSI BULAN INI (4 KARTU COLUMNS) ===
        month_str = now.strftime('%Y-%m')
        stats = get_statistik(self.current_user['id'], month_str)

        ctk.CTkLabel(self.scroll_content, text="Ringkasan Presensi Bulan Ini", font=("Outfit", 14, "bold"), text_color=TEXT_DARK).pack(anchor="w", pady=(0, 8))

        frame_stats = ctk.CTkFrame(self.scroll_content, fg_color="transparent")
        frame_stats.pack(fill="x", pady=(0, 16))
        frame_stats.columnconfigure((0, 1, 2, 3), weight=1)

        wfo_label = "WFO" if self.current_academic_status == "Magang" else "Tatap Muka"
        wfh_label = "WFH" if self.current_academic_status == "Magang" else "Daring"

        self.create_mini_stat_card(frame_stats, "Hadir", stats['present_days'], 0, 0)
        self.create_mini_stat_card(frame_stats, wfo_label, stats['wfo_days'], 0, 1)
        self.create_mini_stat_card(frame_stats, wfh_label, stats['wfh_days'], 0, 2)
        self.create_mini_stat_card(frame_stats, "Izin/Sakit", stats['izin_days'], 0, 3)

        # === 3. QUICK STATUS BANNER (Aksen Garis Biru Kiri) ===
        presensi, _ = get_riwayat_semua(self.current_user['id'])

        quick_card = ctk.CTkFrame(self.scroll_content, fg_color="#f1f5f9", corner_radius=16, border_width=0)
        quick_card.pack(fill="x", pady=(0, 16))

        # Blue accent line left border
        left_accent = ctk.CTkFrame(quick_card, width=6, fg_color=COLOR_BLUE, corner_radius=3)
        left_accent.pack(side="left", fill="y", padx=(0, 12))

        info_box = ctk.CTkFrame(quick_card, fg_color="transparent")
        info_box.pack(side="left", fill="both", expand=True, pady=10)

        if presensi:
            last_p = presensi[0]
            ctk.CTkLabel(info_box, text=f"{len(presensi)} Kegiatan Tercatat", font=("Outfit", 13, "bold"), text_color=NAVY_HEADER).pack(anchor="w")
            ctk.CTkLabel(info_box, text=f"Terakhir: {last_p['activity_title']} ({last_p['time_in']}-{last_p['time_out']})", font=("Outfit", 11), text_color=TEXT_MUTED).pack(anchor="w", pady=(1, 0))
        else:
            ctk.CTkLabel(info_box, text="Belum ada kegiatan yang dicatat", font=("Outfit", 13, "bold"), text_color=NAVY_HEADER).pack(anchor="w")
            ctk.CTkLabel(info_box, text="Silakan catat presensi kegiatan Anda hari ini.", font=("Outfit", 11), text_color=TEXT_MUTED).pack(anchor="w", pady=(1, 0))

        # === 4. KEGIATAN TERCATAT SECTION ===
        ctk.CTkLabel(self.scroll_content, text=f"Kegiatan Tercatat ({self.current_academic_status})", font=("Outfit", 14, "bold"), text_color=TEXT_DARK).pack(anchor="w", pady=(0, 8))
        
        if not presensi:
            ctk.CTkLabel(self.scroll_content, text="Belum ada kegiatan yang dicatat hari ini.", font=("Outfit", 11, "italic"), text_color=TEXT_MUTED).pack(anchor="w", pady=8)
        else:
            for p in presensi[:5]:
                c_item = ctk.CTkFrame(self.scroll_content, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)
                c_item.pack(fill="x", pady=3)

                l = ctk.CTkFrame(c_item, fg_color="transparent")
                l.pack(side="left", padx=12, pady=10)

                ctk.CTkLabel(l, text=f"📅 {p['date']} ({p['time_in']} - {p['time_out']})", font=("Outfit", 11, "bold"), text_color=TEXT_DARK).pack(anchor="w")
                ctk.CTkLabel(l, text=p['activity_title'], font=("Outfit", 11), text_color=TEXT_MUTED).pack(anchor="w", pady=(1, 0))

                b_color = COLOR_SUCCESS if p['status'] in ('WFH', 'Daring') else COLOR_BLUE
                badge = ctk.CTkLabel(c_item, text=p['status'], font=("Outfit", 9, "bold"), fg_color=b_color, text_color="#ffffff", corner_radius=6, padx=6, pady=2)
                badge.pack(side="right", padx=12)

    def create_mini_stat_card(self, parent, title, value, row, col):
        card = ctk.CTkFrame(parent, height=72, corner_radius=12, fg_color="#f1f5f9", border_width=0)
        card.grid(row=row, column=col, padx=2, pady=2, sticky="nsew")
        
        ctk.CTkLabel(card, text=str(value), font=("Outfit", 20, "bold"), text_color=NAVY_HEADER).pack(pady=(10, 0))
        ctk.CTkLabel(card, text=title, font=("Outfit", 10), text_color=TEXT_MUTED).pack(pady=(0, 10))

    # --- VIEW: PRESENSI FORM ---
    def view_presensi(self):
        self.clear_scroll_content()

        # Navigation Bar Top inside view
        top_bar = ctk.CTkFrame(self.scroll_content, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(top_bar, text="← Kembali", width=80, height=28, fg_color="transparent", text_color=NAVY_HEADER, font=("Outfit", 11, "bold"), command=self.view_home).pack(side="left")

        title_text = "Presensi Magang" if self.current_academic_status == "Magang" else "Presensi Kuliah"
        ctk.CTkLabel(self.scroll_content, text=f"✍️ Form {title_text}", font=("Outfit", 18, "bold"), text_color=TEXT_DARK).pack(anchor="w", pady=(0, 10))

        card = ctk.CTkFrame(self.scroll_content, fg_color="#ffffff", corner_radius=16, border_width=1, border_color=BORDER_COLOR)
        card.pack(fill="x", pady=4)

        # GPS Box
        gps_box = ctk.CTkFrame(card, fg_color="#f1f5f9", corner_radius=12)
        gps_box.pack(fill="x", padx=14, pady=12)
        
        gps_top = ctk.CTkFrame(gps_box, fg_color="transparent")
        gps_top.pack(fill="x", padx=10, pady=8)
        ctk.CTkLabel(gps_top, text="📍 GPS Location", font=("Outfit", 11, "bold"), text_color=NAVY_HEADER).pack(side="left")
        ctk.CTkButton(gps_top, text="🔄 Refresh", width=70, height=22, fg_color=NAVY_HEADER, font=("Outfit", 9, "bold"), command=lambda: messagebox.showinfo("GPS", "Lokasi GPS diperbarui!")).pack(side="right")
        ctk.CTkLabel(gps_box, text="Lat: -7.250445 | Lon: 112.768845 (Kampus)", font=("Outfit", 10), text_color=TEXT_MUTED).pack(anchor="w", padx=10, pady=(0, 8))

        # Inputs
        ctk.CTkLabel(card, text="Judul Kegiatan / Ringkasan Tasks", font=("Outfit", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=14, pady=(8, 3))
        self.inp_title = ctk.CTkEntry(card, placeholder_text="Contoh: Menginput data...", height=38, corner_radius=8)
        self.inp_title.pack(fill="x", padx=14, pady=(0, 10))

        if self.current_academic_status == "Kuliah":
            ctk.CTkLabel(card, text="Nama Mata Kuliah", font=("Outfit", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=14, pady=(3, 3))
            self.inp_course = ctk.CTkEntry(card, placeholder_text="Contoh: Pemrograman Web", height=38, corner_radius=8)
            self.inp_course.pack(fill="x", padx=14, pady=(0, 10))

        time_frame = ctk.CTkFrame(card, fg_color="transparent")
        time_frame.pack(fill="x", padx=14, pady=(0, 10))
        time_frame.columnconfigure((0, 1), weight=1)

        t1 = ctk.CTkFrame(time_frame, fg_color="transparent")
        t1.grid(row=0, column=0, padx=(0, 4), sticky="nsew")
        ctk.CTkLabel(t1, text="Jam Mulai", font=("Outfit", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", pady=(0, 3))
        self.inp_in = ctk.CTkEntry(t1, height=38, corner_radius=8)
        self.inp_in.insert(0, datetime.now().strftime('%H:%M'))
        self.inp_in.pack(fill="x")

        t2 = ctk.CTkFrame(time_frame, fg_color="transparent")
        t2.grid(row=0, column=1, padx=(4, 0), sticky="nsew")
        ctk.CTkLabel(t2, text="Jam Selesai", font=("Outfit", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", pady=(0, 3))
        self.inp_out = ctk.CTkEntry(t2, height=38, corner_radius=8)
        self.inp_out.insert(0, "17:00")
        self.inp_out.pack(fill="x")

        status_opts = ["WFO", "WFH", "Dinas Luar"] if self.current_academic_status == "Magang" else ["Tatap Muka", "Daring"]
        ctk.CTkLabel(card, text="Metode Pelaksanaan", font=("Outfit", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=14, pady=(3, 3))
        self.inp_status = ctk.CTkOptionMenu(card, values=status_opts, height=38, corner_radius=8)
        self.inp_status.pack(fill="x", padx=14, pady=(0, 10))

        ctk.CTkLabel(card, text="Catatan Khusus", font=("Outfit", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=14, pady=(3, 3))
        self.inp_notes = ctk.CTkEntry(card, placeholder_text="Rincian pekerjaan...", height=38, corner_radius=8)
        self.inp_notes.pack(fill="x", padx=14, pady=(0, 14))

        btn_text = "Simpan Presensi Magang" if self.current_academic_status == "Magang" else "Simpan Presensi Kuliah"
        ctk.CTkButton(card, text=btn_text, height=44, corner_radius=10, fg_color=NAVY_HEADER, font=("Outfit", 13, "bold"), command=self.submit_kegiatan).pack(fill="x", padx=14, pady=(0, 16))

    def submit_kegiatan(self):
        title = self.inp_title.get()
        tin = self.inp_in.get()
        tout = self.inp_out.get()
        status = self.inp_status.get()
        notes = self.inp_notes.get()
        date = datetime.now().strftime('%Y-%m-%d')
        loc = "-7.250445, 112.768845"
        atype = self.current_academic_status
        
        success, msg = catat_kegiatan(self.current_user['id'], date, title, tin, tout, status, notes, loc, atype)
        if success:
            messagebox.showinfo("Berhasil", msg)
            self.view_home()
        else:
            messagebox.showerror("Gagal", msg)

    # --- VIEW: IZIN ---
    def view_izin(self):
        self.clear_scroll_content()

        top_bar = ctk.CTkFrame(self.scroll_content, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(top_bar, text="← Kembali", width=80, height=28, fg_color="transparent", text_color=NAVY_HEADER, font=("Outfit", 11, "bold"), command=self.view_home).pack(side="left")

        ctk.CTkLabel(self.scroll_content, text="📑 Form Pengajuan Izin", font=("Outfit", 18, "bold"), text_color=TEXT_DARK).pack(anchor="w", pady=(0, 10))

        card = ctk.CTkFrame(self.scroll_content, fg_color="#ffffff", corner_radius=16, border_width=1, border_color=BORDER_COLOR)
        card.pack(fill="x", pady=4)

        ctk.CTkLabel(card, text="Jenis Izin", font=("Outfit", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=14, pady=(14, 3))
        self.inp_izin_type = ctk.CTkOptionMenu(card, values=["Sakit", "Sakit (Surat Dokter)", "Keperluan Pribadi", "Cuti Tahunan", "Dinas Perjalanan"], height=38, corner_radius=8)
        self.inp_izin_type.pack(fill="x", padx=14, pady=(0, 10))

        d_frame = ctk.CTkFrame(card, fg_color="transparent")
        d_frame.pack(fill="x", padx=14, pady=(0, 10))
        d_frame.columnconfigure((0, 1), weight=1)

        d1 = ctk.CTkFrame(d_frame, fg_color="transparent")
        d1.grid(row=0, column=0, padx=(0, 4), sticky="nsew")
        ctk.CTkLabel(d1, text="Tanggal Mulai", font=("Outfit", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", pady=(0, 3))
        self.inp_izin_start = ctk.CTkEntry(d1, height=38, corner_radius=8)
        self.inp_izin_start.insert(0, datetime.now().strftime('%Y-%m-%d'))
        self.inp_izin_start.pack(fill="x")

        d2 = ctk.CTkFrame(d_frame, fg_color="transparent")
        d2.grid(row=0, column=1, padx=(4, 0), sticky="nsew")
        ctk.CTkLabel(d2, text="Tanggal Selesai", font=("Outfit", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", pady=(0, 3))
        self.inp_izin_end = ctk.CTkEntry(d2, height=38, corner_radius=8)
        self.inp_izin_end.insert(0, datetime.now().strftime('%Y-%m-%d'))
        self.inp_izin_end.pack(fill="x")

        ctk.CTkLabel(card, text="Alasan Pengajuan", font=("Outfit", 10, "bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=14, pady=(3, 3))
        self.inp_izin_reason = ctk.CTkEntry(card, placeholder_text="Alasan izin...", height=38, corner_radius=8)
        self.inp_izin_reason.pack(fill="x", padx=14, pady=(0, 14))

        ctk.CTkButton(card, text="Kirim Pengajuan Izin", height=44, corner_radius=10, fg_color=NAVY_HEADER, font=("Outfit", 13, "bold"), command=self.submit_izin).pack(fill="x", padx=14, pady=(0, 16))

    def submit_izin(self):
        itype = self.inp_izin_type.get()
        start_d = self.inp_izin_start.get()
        end_d = self.inp_izin_end.get()
        reason = self.inp_izin_reason.get()

        if not reason.strip():
            messagebox.showerror("Gagal", "Alasan izin wajib diisi!")
            return

        conn = get_db()
        conn.execute('INSERT INTO izin (user_id, type, start_date, end_date, reason, status) VALUES (?, ?, ?, ?, ?, ?)',
                     (self.current_user['id'], itype, start_d, end_d, reason, 'Pending'))
        conn.commit()
        conn.close()
        messagebox.showinfo("Sukses", "Pengajuan izin dikirim!")
        self.view_home()

    # --- VIEW: RIWAYAT ---
    def view_riwayat(self):
        self.clear_scroll_content()

        top_bar = ctk.CTkFrame(self.scroll_content, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(top_bar, text="← Kembali", width=80, height=28, fg_color="transparent", text_color=NAVY_HEADER, font=("Outfit", 11, "bold"), command=self.view_home).pack(side="left")
        ctk.CTkButton(top_bar, text="📥 CSV", width=70, height=28, fg_color=COLOR_SUCCESS, font=("Outfit", 10, "bold"), command=self.do_export).pack(side="right")

        ctk.CTkLabel(self.scroll_content, text="📜 Riwayat Presensi Saya", font=("Outfit", 18, "bold"), text_color=TEXT_DARK).pack(anchor="w", pady=(0, 10))

        presensi, izin_list = get_riwayat_semua(self.current_user['id'])

        if not presensi:
            ctk.CTkLabel(self.scroll_content, text="Belum ada catatan presensi.", font=("Outfit", 11), text_color=TEXT_MUTED).pack(anchor="w", pady=8)
        else:
            for p in presensi:
                c = ctk.CTkFrame(self.scroll_content, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)
                c.pack(fill="x", pady=3)
                l = ctk.CTkFrame(c, fg_color="transparent")
                l.pack(side="left", padx=12, pady=10)
                ctk.CTkLabel(l, text=f"📅 {p['date']} ({p['time_in']} - {p['time_out']})", font=("Outfit", 11, "bold"), text_color=TEXT_DARK).pack(anchor="w")
                ctk.CTkLabel(l, text=p['activity_title'], font=("Outfit", 11), text_color=TEXT_MUTED).pack(anchor="w", pady=(1, 0))
                b_color = COLOR_SUCCESS if p['status'] in ('WFH', 'Daring') else COLOR_BLUE
                badge = ctk.CTkLabel(c, text=p['status'], font=("Outfit", 9, "bold"), fg_color=b_color, text_color="#ffffff", corner_radius=6, padx=6, pady=2)
                badge.pack(side="right", padx=12)

    def do_export(self):
        dir_path = filedialog.askdirectory(title="Folder Penyimpanan CSV")
        if not dir_path: return
        file_path = export_ke_csv(self.current_user['id'], self.current_user['fullname'], self.current_academic_status, save_dir=dir_path)
        if file_path:
            messagebox.showinfo("Berhasil", f"CSV tersimpan di:\n{file_path}")

    # --- VIEW: TEMPLATE DOKUMEN ---
    def view_template(self):
        self.clear_scroll_content()

        top_bar = ctk.CTkFrame(self.scroll_content, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(top_bar, text="← Kembali", width=80, height=28, fg_color="transparent", text_color=NAVY_HEADER, font=("Outfit", 11, "bold"), command=self.view_home).pack(side="left")

        ctk.CTkLabel(self.scroll_content, text="📄 Template Dokumen Resmi", font=("Outfit", 18, "bold"), text_color=TEXT_DARK).pack(anchor="w", pady=(0, 10))

        templates = [
            {"title": "Form Permohonan Izin / Cuti.docx", "desc": "Format permohonan izin Fakultas."},
            {"title": "Format Laporan Harian Magang.docx", "desc": "Template logbook kegiatan harian."},
            {"title": "Surat Persetujuan Magang.pdf", "desc": "Form persetujuan magang luar kampus."}
        ]

        for t in templates:
            card = ctk.CTkFrame(self.scroll_content, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)
            card.pack(fill="x", pady=6)

            l = ctk.CTkFrame(card, fg_color="transparent")
            l.pack(side="left", padx=12, pady=10)

            ctk.CTkLabel(l, text=f"📄 {t['title']}", font=("Outfit", 12, "bold"), text_color=NAVY_HEADER).pack(anchor="w")
            ctk.CTkLabel(l, text=t['desc'], font=("Outfit", 10), text_color=TEXT_MUTED).pack(anchor="w", pady=(1, 0))

            btn = ctk.CTkButton(card, text="Unduh", width=70, height=28, fg_color=NAVY_HEADER, font=("Outfit", 10, "bold"), command=lambda title=t['title']: messagebox.showinfo("Unduh", f"Dokumen '{title}' berhasil diunduh!"))
            btn.pack(side="right", padx=12)

    # --- VIEW ADMIN HP ---
    def view_admin_home(self):
        self.clear_scroll_content()

        ctk.CTkLabel(self.scroll_content, text="👑 Dashboard Admin", font=("Outfit", 18, "bold"), text_color=TEXT_DARK).pack(anchor="w", pady=(0, 10))

        stats = get_admin_stats()
        frame_stats = ctk.CTkFrame(self.scroll_content, fg_color="transparent")
        frame_stats.pack(fill="x", pady=4)
        frame_stats.columnconfigure((0, 1), weight=1)

        self.create_mini_stat_card(frame_stats, "Total Pengguna", stats['total_users'], 0, 0)
        self.create_mini_stat_card(frame_stats, "Izin Pending", stats['pending_izin'], 0, 1)
        self.create_mini_stat_card(frame_stats, "Total Presensi", stats['total_presensi'], 1, 0)

        # Action Buttons
        ctk.CTkButton(self.scroll_content, text="📑 Persetujuan Izin", height=38, fg_color=NAVY_HEADER, font=("Outfit", 12, "bold"), command=self.view_admin_izin).pack(fill="x", pady=4)
        ctk.CTkButton(self.scroll_content, text="👥 Kelola Pengguna & Hash", height=38, fg_color=COLOR_BLUE, font=("Outfit", 12, "bold"), command=self.view_admin_users).pack(fill="x", pady=4)
        ctk.CTkButton(self.scroll_content, text="📊 Semua Data Presensi", height=38, fg_color=COLOR_SUCCESS, font=("Outfit", 12, "bold"), command=self.view_admin_presensi).pack(fill="x", pady=4)

    def view_admin_izin(self):
        self.clear_scroll_content()

        top_bar = ctk.CTkFrame(self.scroll_content, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(top_bar, text="← Dashboard", width=90, height=28, fg_color="transparent", text_color=NAVY_HEADER, font=("Outfit", 11, "bold"), command=self.view_home).pack(side="left")

        ctk.CTkLabel(self.scroll_content, text="📑 Persetujuan Izin", font=("Outfit", 18, "bold"), text_color=TEXT_DARK).pack(anchor="w", pady=(0, 10))

        izin_list = get_all_izin()
        if not izin_list:
            ctk.CTkLabel(self.scroll_content, text="Tidak ada pengajuan izin saat ini.", font=("Outfit", 11), text_color=TEXT_MUTED).pack(anchor="w", pady=8)
        else:
            for item in izin_list:
                card = ctk.CTkFrame(self.scroll_content, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)
                card.pack(fill="x", pady=4)

                top = ctk.CTkFrame(card, fg_color="transparent")
                top.pack(fill="x", padx=12, pady=(8, 2))

                ctk.CTkLabel(top, text=f"👤 {item['fullname']}", font=("Outfit", 12, "bold"), text_color=NAVY_HEADER).pack(side="left")
                
                status_bg = COLOR_SUCCESS if item['status'] == 'Disetujui' else (COLOR_DANGER if item['status'] == 'Ditolak' else COLOR_WARNING)
                ctk.CTkLabel(top, text=item['status'], font=("Outfit", 9, "bold"), fg_color=status_bg, text_color="#ffffff", corner_radius=6, padx=6, pady=2).pack(side="right")

                ctk.CTkLabel(card, text=f"Jenis: {item['type']} ({item['start_date']})\nAlasan: {item['reason']}", font=("Outfit", 11), text_color=TEXT_DARK, justify="left").pack(anchor="w", padx=12, pady=(0, 8))

                if item['status'] == 'Pending':
                    btn_f = ctk.CTkFrame(card, fg_color="transparent")
                    btn_f.pack(anchor="e", padx=12, pady=(0, 8))
                    ctk.CTkButton(btn_f, text="Setujui", width=65, height=24, fg_color=COLOR_SUCCESS, font=("Outfit", 10, "bold"), command=lambda i=item['id']: self.handle_admin_izin(i, "Disetujui")).pack(side="left", padx=2)
                    ctk.CTkButton(btn_f, text="Tolak", width=65, height=24, fg_color=COLOR_DANGER, font=("Outfit", 10, "bold"), command=lambda i=item['id']: self.handle_admin_izin(i, "Ditolak")).pack(side="left", padx=2)

    def handle_admin_izin(self, izin_id, new_status):
        update_izin_status(izin_id, new_status)
        self.view_admin_izin()

    def view_admin_users(self):
        self.clear_scroll_content()

        top_bar = ctk.CTkFrame(self.scroll_content, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(top_bar, text="← Dashboard", width=90, height=28, fg_color="transparent", text_color=NAVY_HEADER, font=("Outfit", 11, "bold"), command=self.view_home).pack(side="left")

        ctk.CTkLabel(self.scroll_content, text="👥 Kelola Pengguna", font=("Outfit", 18, "bold"), text_color=TEXT_DARK).pack(anchor="w", pady=(0, 10))

        users = get_all_users()
        for u in users:
            card = ctk.CTkFrame(self.scroll_content, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)
            card.pack(fill="x", pady=4)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", padx=12, pady=10)

            ctk.CTkLabel(left, text=f"{u['fullname']} (@{u['username']})", font=("Outfit", 12, "bold"), text_color=NAVY_HEADER).pack(anchor="w")
            ctk.CTkLabel(left, text=f"Role: {u['role']} | NIP: {u['nip'] or '-'}", font=("Outfit", 10), text_color=TEXT_MUTED).pack(anchor="w", pady=(1, 2))

            pwd_hash = u.get('password', '-')
            hash_display = pwd_hash[:22] + "..." if len(pwd_hash) > 22 else pwd_hash
            ctk.CTkLabel(left, text=f"Hash: {hash_display}", font=("Consolas", 8), text_color="#475569", fg_color="#f1f5f9", corner_radius=4, padx=4, pady=1).pack(anchor="w")

            right = ctk.CTkFrame(card, fg_color="transparent")
            right.pack(side="right", padx=10)

            ctk.CTkButton(right, text="Pass", width=55, height=24, fg_color=COLOR_BLUE, font=("Outfit", 9, "bold"), command=lambda uid=u['id'], name=u['fullname']: self.handle_admin_reset_pass(uid, name)).pack(side="top", pady=2)
            ctk.CTkButton(right, text="Hapus", width=55, height=24, fg_color=COLOR_DANGER, font=("Outfit", 9, "bold"), command=lambda uid=u['id']: self.handle_admin_delete_user(uid)).pack(side="bottom", pady=2)

    def handle_admin_reset_pass(self, user_id, fullname):
        new_pass = simpledialog.askstring("Ganti Password", f"Password baru untuk {fullname}:", show="*")
        if new_pass:
            admin_change_user_password(user_id, new_pass)
            messagebox.showinfo("Sukses", "Password berhasil diubah!")
            self.view_admin_users()

    def handle_admin_delete_user(self, user_id):
        if user_id == self.current_user['id']:
            messagebox.showerror("Error", "Tidak dapat menghapus akun sendiri.")
            return
        if messagebox.askyesno("Konfirmasi", "Hapus pengguna ini beserta seluruh datanya?"):
            delete_user_by_admin(user_id)
            self.view_admin_users()

    def view_admin_presensi(self):
        self.clear_scroll_content()

        top_bar = ctk.CTkFrame(self.scroll_content, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(top_bar, text="← Dashboard", width=90, height=28, fg_color="transparent", text_color=NAVY_HEADER, font=("Outfit", 11, "bold"), command=self.view_home).pack(side="left")
        ctk.CTkButton(top_bar, text="📥 CSV", width=65, height=28, fg_color=COLOR_SUCCESS, font=("Outfit", 10, "bold"), command=self.do_admin_export).pack(side="right")

        ctk.CTkLabel(self.scroll_content, text="📊 Rekap Presensi", font=("Outfit", 18, "bold"), text_color=TEXT_DARK).pack(anchor="w", pady=(0, 10))

        presensi = get_all_presensi()

        if not presensi:
            ctk.CTkLabel(self.scroll_content, text="Belum ada catatan presensi.", font=("Outfit", 11), text_color=TEXT_MUTED).pack(anchor="w", pady=8)
        else:
            for p in presensi:
                card_item = ctk.CTkFrame(self.scroll_content, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)
                card_item.pack(fill="x", pady=3)
                left = ctk.CTkFrame(card_item, fg_color="transparent")
                left.pack(side="left", padx=12, pady=10)
                ctk.CTkLabel(left, text=f"📅 {p['date']} | {p.get('fullname', 'User')}", font=("Outfit", 11, "bold"), text_color=NAVY_HEADER).pack(anchor="w")
                ctk.CTkLabel(left, text=p['activity_title'], font=("Outfit", 10), text_color=TEXT_MUTED).pack(anchor="w", pady=(1, 0))
                b_color = COLOR_SUCCESS if p['status'] in ('WFH', 'Daring') else COLOR_BLUE
                badge = ctk.CTkLabel(card_item, text=p['status'], font=("Outfit", 9, "bold"), fg_color=b_color, text_color="#ffffff", corner_radius=6, padx=6, pady=2)
                badge.pack(side="right", padx=12)

    def do_admin_export(self):
        dir_path = filedialog.askdirectory(title="Folder CSV Admin")
        if dir_path:
            file_path = export_all_to_csv(save_dir=dir_path)
            if file_path:
                messagebox.showinfo("Berhasil", f"CSV Admin tersimpan di:\n{file_path}")


if __name__ == "__main__":
    init_db()
    app = App()
    app.mainloop()
