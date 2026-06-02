import sys
import os
import csv
import time
from datetime import datetime
import cv2
import numpy as np
import pyautogui
import mss
import mss.tools
from ultralytics import YOLO
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QStackedWidget, QFrame, QComboBox,
    QGraphicsDropShadowEffect, QLineEdit, QGridLayout, QSizePolicy
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap, QColor, QFont

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

MODEL_PATH = resource_path("best.pt")
# ================= PENGATURAN DIREKTORI LOKAL =================
USER_DOCS = os.path.join(os.path.expanduser('~'), 'Documents')
APP_DIR = os.path.join(USER_DOCS, 'Judi Blocker')
SCREENSHOT_DIR = os.path.join(APP_DIR, 'screenshot')
CSV_DIR = os.path.join(APP_DIR, 'tabel data csv')
os.makedirs(SCREENSHOT_DIR, exist_ok=True)
os.makedirs(CSV_DIR, exist_ok=True)
CSV_PATH = os.path.join(CSV_DIR, "log_utama_sistem.csv")

# ================= CONFIG Yolo =================
model = YOLO(MODEL_PATH)
CONF_THRESHOLD = 0.8
AREA_THRESHOLD = 50000
pyautogui.FAILSAFE = False

# ================= INIT CSV =================
if not os.path.exists(CSV_PATH):
    with open(CSV_PATH, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Tanggal & Waktu", "Status Deteksi", "Tingkat Kepercayaan", "Aksi Sistem", "File Bukti"])

# ================= MAIN APP =================
class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Judi Blocker Pro - CyberShield Edition")
        self.setMinimumSize(1280, 800)
        
        # ===== STYLESHEET (TEMA BIRU MUDA & FONT POPPINS) =====
        self.setStyleSheet("""
            QMainWindow { background-color: #F0F9FF; } 
            QWidget { font-family: 'Poppins', 'Segoe UI', sans-serif; }

            /* Sidebar */
            #Sidebar {
                background-color: #FFFFFF;
                border-right: 1px solid #E0F2FE;
            }

            /* Nav Buttons */
            QPushButton.SidebarBtn {
                background-color: transparent;
                color: #6B7280;
                font-size: 14px;
                font-weight: 600;
                padding: 14px 20px;
                text-align: left;
                border-left: 4px solid transparent;
                border-radius: 0px;
            }
            QPushButton.SidebarBtn:hover { background-color: #E0F2FE; color: #0284C7; }
            QPushButton.SidebarBtn:checked { 
                background-color: #E0F2FE; 
                color: #0284C7; 
                border-left: 4px solid #0284C7; 
            }

            /* Cards */
            QFrame.DashboardCard {
                background-color: #FFFFFF;
                border-radius: 12px;
                border: 1px solid #E0F2FE;
            }
            
            QFrame.BannerIdle {
                background-color: #FFFFFF;
                border-radius: 16px;
                border: 1px solid #E5E7EB;
            }
            QFrame.BannerActive {
                background-color: #E0F2FE;
                border-radius: 16px;
                border: 1px solid #BAE6FD;
            }

            /* Primary Action Button */
            QPushButton.PrimaryBtn {
                background-color: #0EA5E9;
                color: white;
                border-radius: 8px;
                padding: 10px 24px;
                font-weight: bold;
                font-size: 14px;
                border: none;
            }
            QPushButton.PrimaryBtn:hover { background-color: #0284C7; }
            
            QPushButton.SecondaryBtn {
                background-color: #FFFFFF;
                color: #4B5563;
                border-radius: 8px;
                padding: 10px 24px;
                font-weight: bold;
                font-size: 14px;
                border: 1px solid #E5E7EB;
            }
            QPushButton.SecondaryBtn:hover { background-color: #F3F4F6; }

            /* Log Box */
            QTextEdit#LogBox {
                background-color: transparent;
                border: none;
            }

            /* Search Bar */
            QLineEdit#SearchBar {
                background-color: #FFFFFF;
                border: 1px solid #E0F2FE;
                border-radius: 8px;
                padding: 10px 16px;
                color: #4B5563;
                font-size: 13px;
            }

            /* ComboBox */
            QComboBox {
                background-color: #FFFFFF;
                border: 1px solid #E0F2FE;
                border-radius: 8px;
                padding: 10px 16px;
                color: #374151;
                font-size: 14px;
                font-weight: 500;
                min-height: 24px;
            }
            QComboBox:hover {
                border-color: #BAE6FD;
                background-color: #E0F2FE;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 30px;
                border-left: 1px solid #E0F2FE;
                border-top-right-radius: 8px;
                border-bottom-right-radius: 8px;
            }
            QComboBox QAbstractItemView {
                border: 1px solid #E0F2FE;
                selection-background-color: #E0F2FE;
                selection-color: #0284C7;
                border-radius: 4px;
                background-color: #FFFFFF;
            }
        """)

        self.auto_block = True
        self.last_close = 0
        self.total_detect = 0
        self.tab_ditutup = 0
        self.detect_counter = 0

        self.sct = mss.mss()
        self.monitors = self.sct.monitors
        self.current_monitor_index = 0 

        try:
            self.model = YOLO(MODEL_PATH)
            self.model_loaded = True
        except Exception as e:
            self.model_loaded = False

        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.process_frame)

        self.initUI()
        self.log_event("Sistem siap digunakan.", "System")

    def add_shadow(self, widget, radius=15, offset=4, opacity=8):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(radius)
        shadow.setColor(QColor(0, 0, 0, opacity))
        shadow.setOffset(0, offset)
        widget.setGraphicsEffect(shadow)

    def initUI(self):
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ================= 1. SIDEBAR =================
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(240)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 30, 0, 20)
        sidebar_layout.setSpacing(5)

        # Logo (Direvisi menjadi logo teks rata tengah dengan warna biru muda)
        lbl_logo_text = QLabel("Judi Blocker")
        lbl_logo_text.setAlignment(Qt.AlignCenter)
        lbl_logo_text.setStyleSheet("font-size: 24px; font-weight: 600; color: #0EA5E9; margin-bottom: 30px; letter-spacing: 0.5px;")
        sidebar_layout.addWidget(lbl_logo_text)

        # Menu Navigasi
        self.nav_btns = []
        menus = [
            ("🛡️   Dashboard", 0),
            ("🖥️   Live Monitor", 1),
            ("📈   Log Aktivitas", 2),
            ("👤   Profil", 3)
        ]
        
        for text, idx in menus:
            btn = QPushButton(text)
            btn.setProperty("class", "SidebarBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda checked, i=idx: self.switch_tab(i))
            self.nav_btns.append(btn)
            sidebar_layout.addWidget(btn)
        
        self.nav_btns[0].setChecked(True) 
        sidebar_layout.addStretch()
        
        # Tombol Keluar Aplikasi diperbarui
        btn_logout = QPushButton("Keluar Aplikasi")
        btn_logout.setStyleSheet("""
            QPushButton {
                background-color: #0EA5E9;
                color: white;
                border-radius: 8px;
                padding: 12px 20px;
                font-weight: bold;
                font-size: 14px;
                margin: 0px 16px 10px 16px;
                border: none;
            }
            QPushButton:hover {
                background-color: #0284C7;
            }
        """)
        btn_logout.setCursor(Qt.PointingHandCursor)
        btn_logout.clicked.connect(self.close)
        sidebar_layout.addWidget(btn_logout)

        # ================= 2. MAIN CONTENT =================
        center_area = QWidget()
        center_layout = QVBoxLayout(center_area)
        center_layout.setContentsMargins(40, 40, 40, 40)
        center_layout.setSpacing(20)

        self.stacked = QStackedWidget()
        self.setup_dashboard()
        self.setup_monitor()
        self.setup_log()
        self.setup_profil()

        self.stacked.addWidget(self.tab_dashboard)
        self.stacked.addWidget(self.tab_monitor)
        self.stacked.addWidget(self.tab_log)
        self.stacked.addWidget(self.tab_profil)
        
        center_layout.addWidget(self.stacked)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(center_area)
        self.setCentralWidget(main_widget)

    def switch_tab(self, index):
        for i, btn in enumerate(self.nav_btns):
            btn.setChecked(i == index)
        if index < 4: 
            self.stacked.setCurrentIndex(index)

    def setup_dashboard(self):
        self.tab_dashboard = QWidget()
        layout = QVBoxLayout(self.tab_dashboard)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(24)

        # --- Header ---
        header = QVBoxLayout()
        header.setSpacing(4)
        lbl_title = QLabel("Security Dashboard")
        lbl_title.setStyleSheet("font-size: 28px; font-weight: 800; color: #111827;")
        lbl_sub = QLabel("Real-time protection status and system overview")
        lbl_sub.setStyleSheet("font-size: 14px; color: #6B7280;")
        header.addWidget(lbl_title)
        header.addWidget(lbl_sub)
        layout.addLayout(header)

        # --- Banner ---
        self.banner = QFrame()
        self.banner.setProperty("class", "BannerIdle")
        banner_layout = QHBoxLayout(self.banner)
        banner_layout.setContentsMargins(30, 30, 30, 30)
        banner_layout.setSpacing(20)
        
        self.banner_icon = QLabel("🛡️")
        self.banner_icon.setAlignment(Qt.AlignCenter)
        self.banner_icon.setStyleSheet("font-size: 40px; background-color: #F1F5F9; border-radius: 40px; min-width: 80px; min-height: 80px;")
        
        banner_text = QVBoxLayout()
        banner_text.setSpacing(4)
        self.lbl_banner_title = QLabel("Sistem Mati")
        self.lbl_banner_title.setStyleSheet("font-size: 24px; font-weight: 800; color: #111827;")
        self.lbl_banner_sub = QLabel("Sistem sedang standby. Tekan tombol untuk memulai proteksi layar.")
        self.lbl_banner_sub.setStyleSheet("font-size: 14px; color: #4B5563;")
        
        self.lbl_banner_last = QLabel(f"🕒 Engine Version: YOLOv11")
        self.lbl_banner_last.setStyleSheet("font-size: 12px; color: #9CA3AF; margin-top: 8px;")
        
        banner_text.addWidget(self.lbl_banner_title)
        banner_text.addWidget(self.lbl_banner_sub)
        banner_text.addWidget(self.lbl_banner_last)
        
        self.btn_action = QPushButton("Start Monitoring")
        self.btn_action.setProperty("class", "PrimaryBtn")
        self.btn_action.setCursor(Qt.PointingHandCursor)
        self.btn_action.clicked.connect(self.toggle_detection)

        banner_layout.addWidget(self.banner_icon)
        banner_layout.addLayout(banner_text)
        banner_layout.addStretch()
        banner_layout.addWidget(self.btn_action)
        self.add_shadow(self.banner)
        layout.addWidget(self.banner)

        # --- 3 Stats Cards ---
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(20)
        
        self.card_situs, self.val_situs = self.create_stat_card("0", "Situs Terdeteksi")
        self.card_tab, self.val_tab = self.create_stat_card("0", "Tab Dihentikan")
        self.card_conf, self.val_conf = self.create_stat_card(f"{int(CONF_THRESHOLD*100)}%", "Tingkat Akurasi")
        
        stats_layout.addWidget(self.card_situs)
        stats_layout.addWidget(self.card_tab)
        stats_layout.addWidget(self.card_conf)
        layout.addLayout(stats_layout)

        # --- Protection Status Overview (Grid) ---
        lbl_overview = QLabel("Protection Status Overview")
        lbl_overview.setStyleSheet("font-size: 16px; font-weight: 800; color: #111827; margin-top: 10px;")
        layout.addWidget(lbl_overview)

        grid = QGridLayout()
        grid.setSpacing(16)
        
        grid.addWidget(self.create_grid_card("🛡️", "Real-time Protection", "Monitoring all screen activity", True), 0, 0)
        grid.addWidget(self.create_grid_card("🌐", "Web Protection", "Tab Auto-Close (Ctrl+W) Ready", True), 0, 1)
        grid.addWidget(self.create_grid_card("📸", "Evidence System", f"Saving to: {SCREENSHOT_DIR[-20:]}", True), 1, 0)
        grid.addWidget(self.create_grid_card("🧠", "AI Threat Detection", "YOLOv11 engine loaded", self.model_loaded), 1, 1)
        
        layout.addLayout(grid)
        layout.addStretch()

    def create_stat_card(self, val, title):
        card = QFrame()
        card.setProperty("class", "DashboardCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setSpacing(8)
        
        lbl_val = QLabel(val)
        lbl_val.setStyleSheet("font-size: 36px; font-weight: 800; color: #111827;")
        lbl_val.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_val)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("font-size: 14px; color: #6B7280;")
        lbl_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_title)
        
        self.add_shadow(card, opacity=5)
        return card, lbl_val

    def create_grid_card(self, icon, title, subtitle, active):
        card = QFrame()
        card.setProperty("class", "DashboardCard")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(20, 20, 20, 20)
        
        lbl_icon = QLabel(icon)
        lbl_icon.setAlignment(Qt.AlignCenter)
        lbl_icon.setStyleSheet("font-size: 20px; background-color: #E0F2FE; border-radius: 8px; padding: 10px;")
        layout.addWidget(lbl_icon)
        
        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(10, 0, 0, 0)
        text_layout.setSpacing(2)
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("font-size: 14px; font-weight: 700; color: #111827;")
        lbl_sub = QLabel(subtitle)
        lbl_sub.setStyleSheet("font-size: 12px; color: #6B7280;")
        text_layout.addWidget(lbl_title)
        text_layout.addWidget(lbl_sub)
        layout.addLayout(text_layout)
        layout.addStretch()
        
        if active:
            lbl_status = QLabel("● Active")
            lbl_status.setStyleSheet("color: #10B981; font-weight: 600; font-size: 12px;")
        else:
            lbl_status = QLabel("● Error")
            lbl_status.setStyleSheet("color: #EF4444; font-weight: 600; font-size: 12px;")
        layout.addWidget(lbl_status)
        
        return card

    def setup_monitor(self):
        self.tab_monitor = QWidget()
        layout = QVBoxLayout(self.tab_monitor)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        lbl_title = QLabel("Live Monitor Preview")
        lbl_title.setStyleSheet("font-size: 28px; font-weight: 800; color: #111827;")
        lbl_sub = QLabel("Select display source and monitor AI analysis in real-time")
        lbl_sub.setStyleSheet("font-size: 14px; color: #6B7280;")
        title_box.addWidget(lbl_title)
        title_box.addWidget(lbl_sub)
        header.addLayout(title_box)
        header.addStretch()

        self.cb_monitor = QComboBox()
        self.cb_monitor.setFixedWidth(250)
        for i, monitor in enumerate(self.monitors):
            name = "Semua Layar" if i == 0 else f"Monitor {i}"
            self.cb_monitor.addItem(f"📺  {name} ({monitor['width']}x{monitor['height']})")
        self.cb_monitor.currentIndexChanged.connect(self.change_monitor)
        
        btn_capture = QPushButton("📸 Screenshot")
        btn_capture.setProperty("class", "SecondaryBtn")
        btn_capture.setCursor(Qt.PointingHandCursor)
        btn_capture.clicked.connect(self.take_screenshot)

        header.addWidget(self.cb_monitor)
        header.addWidget(btn_capture)
        layout.addLayout(header)

        self.preview_box = QLabel("Waiting for video feed...")
        self.preview_box.setAlignment(Qt.AlignCenter)
        self.preview_box.setStyleSheet("""
            background-color: #FFFFFF;
            border: 2px dashed #CBD5E1;
            border-radius: 16px;
            color: #9CA3AF;
            font-size: 16px;
            font-weight: 600;
        """)
        self.preview_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.preview_box)

    def setup_log(self):
        self.tab_log = QWidget()
        layout = QVBoxLayout(self.tab_log)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        header = QVBoxLayout()
        header.setSpacing(4)
        lbl_title = QLabel("Activity & Security Logs")
        lbl_title.setStyleSheet("font-size: 28px; font-weight: 800; color: #111827;")
        lbl_sub = QLabel("Monitor security events and system activity")
        lbl_sub.setStyleSheet("font-size: 14px; color: #6B7280;")
        header.addWidget(lbl_title)
        header.addWidget(lbl_sub)
        layout.addLayout(header)

        # Toolbar pencarian & Export
        toolbar = QHBoxLayout()
        search = QLineEdit()
        search.setObjectName("SearchBar")
        search.setPlaceholderText("Search logs...")
        
        btn_export = QPushButton("📥 Export CSV")
        btn_export.setProperty("class", "SecondaryBtn")
        btn_export.setCursor(Qt.PointingHandCursor)
        btn_export.clicked.connect(self.export_data)

        toolbar.addWidget(search)
        toolbar.addWidget(btn_export)
        layout.addLayout(toolbar)

        self.log_text = QTextEdit()
        self.log_text.setObjectName("LogBox")
        self.log_text.setReadOnly(True)
        layout.addWidget(self.log_text)

    def setup_profil(self):
        self.tab_profil = QWidget()
        layout = QVBoxLayout(self.tab_profil)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(24)

        header = QVBoxLayout()
        header.setSpacing(4)
        lbl_title = QLabel("Profil Pengguna & Tim")
        lbl_title.setStyleSheet("font-size: 28px; font-weight: 800; color: #111827;")
        lbl_sub = QLabel("Informasi data diri dan struktur proyek skripsi.")
        lbl_sub.setStyleSheet("font-size: 14px; color: #6B7280;")
        header.addWidget(lbl_title)
        header.addWidget(lbl_sub)
        layout.addLayout(header)

        profiles_layout = QHBoxLayout()
        profiles_layout.setSpacing(30)

        # ==========================================
        # KARTU PENGGUNA (USER)
        # ==========================================
        user_card = QFrame()
        user_card.setProperty("class", "DashboardCard")
        user_layout = QVBoxLayout(user_card)
        user_layout.setContentsMargins(30, 40, 30, 40)
        user_layout.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

        user_photo = QLabel()
        user_photo.setAlignment(Qt.AlignCenter)
        user_photo.setStyleSheet("background-color: #E0F2FE; border-radius: 12px; border: 1px solid #BAE6FD;")
        user_photo.setFixedSize(140, 140)
        pix_user = QPixmap(resource_path("foto_saya.jpg"))
        if not pix_user.isNull():
            user_photo.setPixmap(pix_user.scaled(140, 140, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
        else:
            user_photo.setText("🧑‍💻")
            user_photo.setFont(QFont("Poppins", 48))
        
        lbl_user_name = QLabel("Jabir Anshari")
        lbl_user_name.setStyleSheet("font-size: 20px; font-weight: 800; color: #111827; margin-top: 16px;")
        lbl_user_name.setAlignment(Qt.AlignCenter)
        
        lbl_user_prodi = QLabel("Teknik Komputer")
        lbl_user_prodi.setStyleSheet("font-size: 14px; color: #6B7280;")
        lbl_user_prodi.setAlignment(Qt.AlignCenter)

        lbl_user_univ = QLabel("Universitas Borneo Tarakan (UBT)")
        lbl_user_univ.setStyleSheet("font-size: 14px; color: #0284C7; font-weight: 700;")
        lbl_user_univ.setAlignment(Qt.AlignCenter)

        # >>> GANTI DESKRIPSI ANDA DI BAWAH SINI <<<
        teks_deskripsi_user = (
            "Mahasiswa aktif Program Studi Teknik Komputer yang saat ini sedang fokus "
            "mengembangkan sistem pendeteksi cerdas berbasis Computer Vision dan Deep Learning. "
            "Memiliki ketertarikan pada implementasi AI dalam memecahkan masalah di dunia nyata."
        )
        lbl_user_desc = QLabel(teks_deskripsi_user)
        lbl_user_desc.setStyleSheet("font-size: 13px; color: #4B5563; margin-top: 16px; line-height: 1.6;")
        lbl_user_desc.setAlignment(Qt.AlignCenter)
        lbl_user_desc.setWordWrap(True)

        user_layout.addWidget(user_photo, alignment=Qt.AlignCenter)
        user_layout.addWidget(lbl_user_name)
        user_layout.addWidget(lbl_user_prodi)
        user_layout.addWidget(lbl_user_univ)
        user_layout.addWidget(lbl_user_desc)
        
        self.add_shadow(user_card)
        profiles_layout.addWidget(user_card)

        # ==========================================
        # KARTU DOSEN PEMBIMBING (DOSPEM)
        # ==========================================
        dospem_card = QFrame()
        dospem_card.setProperty("class", "DashboardCard")
        dospem_layout = QVBoxLayout(dospem_card)
        dospem_layout.setContentsMargins(30, 40, 30, 40)
        dospem_layout.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

        dospem_photo = QLabel()
        dospem_photo.setAlignment(Qt.AlignCenter)
        dospem_photo.setStyleSheet("background-color: #E0F2FE; border-radius: 12px; border: 1px solid #BAE6FD;")
        dospem_photo.setFixedSize(140, 140)
        pix_dospem = QPixmap(resource_path("foto_dosen.jpg"))
        if not pix_dospem.isNull():
            dospem_photo.setPixmap(pix_dospem.scaled(140, 140, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
        else:
            dospem_photo.setText("👨‍🏫")
            dospem_photo.setFont(QFont("Poppins", 48))
        
        lbl_dospem_name = QLabel("[Nama Dospem]")
        lbl_dospem_name.setStyleSheet("font-size: 20px; font-weight: 800; color: #111827; margin-top: 16px;")
        lbl_dospem_name.setAlignment(Qt.AlignCenter)

        lbl_dospem_role = QLabel("Dosen Pembimbing")
        lbl_dospem_role.setStyleSheet("font-size: 14px; color: #6B7280;")
        lbl_dospem_role.setAlignment(Qt.AlignCenter)

        lbl_dospem_univ = QLabel("Universitas Borneo Tarakan (UBT)")
        lbl_dospem_univ.setStyleSheet("font-size: 14px; color: #0284C7; font-weight: 700;")
        lbl_dospem_univ.setAlignment(Qt.AlignCenter)

        # >>> GANTI DESKRIPSI DOSPEM DI BAWAH SINI <<<
        teks_deskripsi_dospem = (
            "Silakan isi deskripsi untuk Dosen Pembimbing Anda di bagian ini. "
            "Contoh: Beliau adalah dosen ahli di bidang kecerdasan buatan dan rekayasa perangkat lunak "
            "yang telah membimbing berbagai proyek inovatif."
        )
        lbl_dospem_desc = QLabel(teks_deskripsi_dospem)
        lbl_dospem_desc.setStyleSheet("font-size: 13px; color: #4B5563; margin-top: 16px; line-height: 1.6;")
        lbl_dospem_desc.setAlignment(Qt.AlignCenter)
        lbl_dospem_desc.setWordWrap(True)

        dospem_layout.addWidget(dospem_photo, alignment=Qt.AlignCenter)
        dospem_layout.addWidget(lbl_dospem_name)
        dospem_layout.addWidget(lbl_dospem_role)
        dospem_layout.addWidget(lbl_dospem_univ)
        dospem_layout.addWidget(lbl_dospem_desc)

        self.add_shadow(dospem_card)
        profiles_layout.addWidget(dospem_card)

        layout.addLayout(profiles_layout)
        layout.addStretch()

    # --- LOGIC UTAMA ---
    def log_event(self, message, type="Info"):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        bg_color = "#0284C7"    # Info / Default: Biru Gelap
        icon = "ℹ️"
        
        if type == "Threat":
            bg_color = "#DC2626"    # Merah Full
            icon = "⚠️"
        elif type == "Action":
            bg_color = "#D97706"    # Kuning/Oranye Full
            icon = "🛡️"
        elif type == "System":
            bg_color = "#059669"    # Hijau Full
            icon = "✅"

        html = f"""
        <table width='100%' border='0' cellpadding='14' cellspacing='0' bgcolor='{bg_color}'>
            <tr>
                <td width='35' valign='middle' align='center' style='font-size: 18px; color: #FFFFFF;'>{icon}</td>
                <td valign='middle'>
                    <span style='font-weight: bold; font-size: 13px; color: #FFFFFF;'>{message}</span><br>
                    <span style='color: #F8FAFC; font-size: 11px;'>🕒 {now} &nbsp;&bull;&nbsp; <b>{type.upper()}</b></span>
                </td>
            </tr>
        </table>
        <div style='font-size: 4px;'>&nbsp;</div>
        """
        self.log_text.append(html)
        self.log_text.moveCursor(self.log_text.textCursor().End)

    def toggle_detection(self):
        if self.timer.isActive():
            self.timer.stop()
            self.btn_action.setText("Start Monitoring")
            self.btn_action.setProperty("class", "PrimaryBtn")
            self.btn_action.style().unpolish(self.btn_action)
            self.btn_action.style().polish(self.btn_action)
            
            self.banner.setProperty("class", "BannerIdle")
            self.banner.style().unpolish(self.banner)
            self.banner.style().polish(self.banner)
            
            self.banner_icon.setStyleSheet("font-size: 40px; background-color: #F1F5F9; border-radius: 40px; min-width: 80px; min-height: 80px;")
            self.lbl_banner_title.setText("Sistem Mati")
            self.lbl_banner_title.setStyleSheet("font-size: 24px; font-weight: 800; color: #111827;")
            self.lbl_banner_sub.setText("Sistem sedang standby. Tekan tombol untuk memulai proteksi layar.")
            
            self.log_event("Monitoring sistem dihentikan.", "System")
        else:
            if not self.model_loaded:
                self.log_event("Gagal: Model YOLO tidak ditemukan!", "Threat")
                return
            self.timer.start()
            self.btn_action.setText("Stop Monitoring")
            self.btn_action.setProperty("class", "SecondaryBtn")
            self.btn_action.style().unpolish(self.btn_action)
            self.btn_action.style().polish(self.btn_action)
            
            self.banner.setProperty("class", "BannerActive")
            self.banner.style().unpolish(self.banner)
            self.banner.style().polish(self.banner)
            
            self.banner_icon.setStyleSheet("font-size: 40px; background-color: #BAE6FD; border-radius: 40px; min-width: 80px; min-height: 80px;")
            self.lbl_banner_title.setText("System Secure")
            self.lbl_banner_title.setStyleSheet("font-size: 24px; font-weight: 800; color: #0284C7;")
            self.lbl_banner_sub.setText("Sistem menyala. Layar Anda dilindungi dan dipantau secara real-time.")
            
            self.log_event("Sistem monitoring layar diaktifkan.", "System")

    def change_monitor(self, index):
        self.current_monitor_index = index
        self.log_event(f"Pindah ke sumber monitor {index}.", "System")

    def take_screenshot(self):
        self.hide()
        QApplication.processEvents()
        time.sleep(0.5)
        now = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(SCREENSHOT_DIR, f"Manual_{now}.png")
        try:
            sct_img = self.sct.grab(self.monitors[self.current_monitor_index])
            mss.tools.to_png(sct_img.rgb, sct_img.size, output=filepath)
            self.log_event(f"Tangkapan layar manual disimpan: Manual_{now}.png", "System")
        except Exception as e:
            self.log_event(f"Error mengambil screenshot: {e}", "Threat")
        self.show()

    def export_data(self):
        import shutil
        now = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(CSV_DIR, f"Laporan_{now}.csv")
        try:
            if os.path.exists(CSV_PATH):
                shutil.copy2(CSV_PATH, filepath)
                self.log_event("Data log berhasil diekspor ke folder CSV.", "System")
                os.startfile(CSV_DIR)
        except Exception as e:
            self.log_event(f"Gagal melakukan ekspor data: {e}", "Threat")

    def process_frame(self):
        try:
            monitor = self.monitors[self.current_monitor_index]
            sct_img = self.sct.grab(monitor)
            frame = np.array(sct_img)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR) 

            results = self.model(frame, conf=CONF_THRESHOLD, verbose=False)
            r = results[0]
            annotated = r.plot()
            boxes = r.boxes
            names = self.model.names

            is_judi = False
            conf_val = 0

            if boxes is not None and len(boxes) > 0:
                for i in range(len(boxes)):
                    cls_id = int(boxes.cls[i])
                    label = names.get(cls_id, str(cls_id))
                    conf = float(boxes.conf[i])
                    x1, y1, x2, y2 = boxes.xyxy[i]
                    area = (x2 - x1) * (y2 - y1)

                    if label.lower() == "judi" and conf > CONF_THRESHOLD and area > AREA_THRESHOLD:
                        is_judi = True
                        conf_val = conf
                        break

            if is_judi:
                self.detect_counter += 1
                cv2.putText(annotated, "ALERT: JUDI ONLINE", (50, 100),
                            cv2.FONT_HERSHEY_DUPLEX, 1.5, (0, 0, 255), 3)

                self.total_detect += 1
                self.val_situs.setText(str(self.total_detect))

                waktu_sekarang = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                aksi_sistem = "-"
                nama_file_bukti = "-"

                self.log_event(f"Aktivitas perjudian terdeteksi pada layar! (Confidence: {conf_val*100:.1f}%)", "Threat")

                if self.detect_counter >= 3 and self.auto_block:
                    current = time.time()
                    if current - self.last_close > 5:
                        now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                        nama_file_bukti = f"Bukti_Judi_{now_str}.png"
                        filepath = os.path.join(SCREENSHOT_DIR, nama_file_bukti)
                        cv2.imwrite(filepath, annotated)

                        pyautogui.hotkey('ctrl', 'w')
                        self.last_close = current
                        self.detect_counter = 0
                        self.tab_ditutup += 1
                        self.val_tab.setText(str(self.tab_ditutup))
                        aksi_sistem = "Blocked (Ctrl+W)"
                        
                        self.log_event("Akses diblokir (Ctrl+W dijalankan). Bukti tangkapan layar diamankan.", "Action")

                with open(CSV_PATH, mode='a', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow([waktu_sekarang, "Judi Terdeteksi",
                                     f"{conf_val*100:.2f}%", aksi_sistem, nama_file_bukti])
            else:
                self.detect_counter = 0

            if self.stacked.currentIndex() == 1:
                rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb.shape
                qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
                self.preview_box.setPixmap(
                    QPixmap.fromImage(qimg).scaled(
                        self.preview_box.size(),
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
                )

        except Exception as e:
            pass

import multiprocessing

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    font = QFont("Poppins", 10)
    font.setStyleHint(QFont.SansSerif)
    app.setFont(font)

    window = App()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()