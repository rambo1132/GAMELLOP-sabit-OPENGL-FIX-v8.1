import sys
import json
import subprocess
import ctypes
import shutil
import os
from pathlib import Path
from datetime import datetime
import psutil
import wmi
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QListWidget,
    QHBoxLayout, QVBoxLayout, QTextEdit, QMessageBox, QInputDialog,
    QMenuBar, QAction, QDialog, QSpinBox, QGroupBox, QGridLayout, QCheckBox,
    QTabWidget, QToolButton
)
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, QTimer, QSize, QUrl
from PyQt5.QtGui import QFont, QPixmap, QCursor, QDesktopServices
from urllib.parse import quote_plus

CONFIG_PATH = Path.home() / ".glloader_profiles.json"
SETTINGS_PATH = Path.home() / ".glloader_settings.json"

def get_cpu_temp():
    try:
        w = wmi.WMI(namespace="root\\wmi")
        temperature_info = w.MSAcpi_ThermalZoneTemperature()
        temps = []
        for temp in temperature_info:
            celsius = (temp.CurrentTemperature / 10) - 273.15
            temps.append(celsius)
        if temps:
            return max(temps)
        else:
            return None
    except Exception as e:
        print(f"CPU sıcaklık okuma hatası: {e}")
        return None

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run_as_admin():
    if sys.platform != "win32":
        print("Bu özellik sadece Windows'ta çalışır.")
        return False
    if is_admin():
        return True
    params = ' '.join([f'"{x}"' for x in sys.argv])
    try:
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
        return False
    except Exception as e:
        print(f"Admin haklarıyla başlatılamadı: {e}")
        return False

def load_profiles():
    if CONFIG_PATH.exists():
        try:
            return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except:
            return {}
    return {}

def save_profiles(data):
    CONFIG_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

def load_settings():
    if SETTINGS_PATH.exists():
        try:
            return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except:
            return {}
    return {"ram_cleanup_interval": 60}

def save_settings(data):
    SETTINGS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

def get_pc_info():
    cpu = psutil.cpu_freq()
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    info = (
        f"CPU: {psutil.cpu_count(logical=True)} çekirdek\n"
        f"CPU Frekansı: {cpu.current:.2f} MHz\n"
        f"RAM: {mem.total // (1024**2)} MB\n"
        f"RAM Kullanımı: %{mem.percent}\n"
        f"Disk Toplam: {disk.total // (1024**3)} GB\n"
        f"Disk Kullanımı: %{disk.percent}"
    )
    return info

def clear_temp_folder():
    temp_dir = os.getenv('TEMP') or os.getenv('TMP') or r'C:\Windows\Temp'
    if not temp_dir or not os.path.exists(temp_dir):
        return False, f"Temp dizini bulunamadı: {temp_dir}"
    try:
        deleted_files = []
        for filename in os.listdir(temp_dir):
            file_path = os.path.join(temp_dir, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                    deleted_files.append(filename)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
                    deleted_files.append(filename)
            except Exception:
                pass
        return True, f"Temp klasörü temizlendi: {temp_dir}. Silinenler: {', '.join(deleted_files)}"
    except Exception as e:
        return False, str(e)

class AnimatedButton(QPushButton):
    def __init__(self, text):
        super().__init__(text)
        self.setCursor(Qt.PointingHandCursor)
        self.update_style(enabled=True)
        self.animation = QPropertyAnimation(self, b"geometry")
        self.animation.setDuration(200)
        self.animation.setEasingCurve(QEasingCurve.OutBack)

    def update_style(self, enabled=True):
        if enabled:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #27ae60;
                    border: none;
                    color: white;
                    padding: 12px 20px;
                    border-radius: 12px;
                    font-weight: bold;
                    font-size: 16px;
                }
                QPushButton:hover {
                    background-color: #2ecc71;
                }
            """)
            self.setEnabled(True)
        else:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #7f8c8d;
                    border: none;
                    color: #bdc3c7;
                    padding: 12px 20px;
                    border-radius: 12px;
                    font-weight: bold;
                    font-size: 16px;
                }
            """)
            self.setEnabled(False)

    def enterEvent(self, event):
        if self.isEnabled():
            rect = self.geometry()
            self.animation.stop()
            self.animation.setStartValue(rect)
            self.animation.setEndValue(rect.adjusted(-5, -5, 5, 5))
            self.animation.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.isEnabled():
            rect = self.geometry()
            self.animation.stop()
            self.animation.setStartValue(rect)
            self.animation.setEndValue(rect.adjusted(5, 5, -5, -5))
            self.animation.start()
        super().leaveEvent(event)

class SettingsDialog(QDialog):
    def __init__(self, parent, log_func):
        super().__init__(parent)
        self.setWindowTitle("Ayarlar")
        self.resize(620, 500)
        self.log_func = log_func
        self.settings = load_settings()
        self.init_ui()
        self.load_settings()
        self.setStyleSheet(self.dialog_stylesheet())

    def dialog_stylesheet(self):
        return """
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 #1f2c34, stop:1 #162022);
                color: #e6f2f1;
                font-family: 'Segoe UI', Arial;
            }
            QGroupBox {
                border: 1px solid #2b7a78;
                border-radius: 8px;
                margin-top: 8px;
            }
            QGroupBox::title {
                color: #7bed9f;
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 2px 6px;
            }
            QPushButton#refreshBtn {
                background-color: #0984e3;
                color: white;
                padding: 8px;
                border-radius: 6px;
            }
            QPushButton#saveBtn {
                background-color: #00b894;
                color: white;
                padding: 10px;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton#defaultBtn {
                background-color: #6c5ce7;
                color: white;
                padding: 8px;
                border-radius: 6px;
            }
            QTextEdit {
                background-color: #122328;
                border: 1px solid #234f4d;
                border-radius: 6px;
                padding: 6px;
                color: #dff3ef;
            }
            QLabel#small {
                color: #bfe7dd;
                font-size: 12px;
            }
        """

    def init_ui(self):
        layout = QVBoxLayout()

        header = QHBoxLayout()
        logo = QLabel()
        pix = QPixmap(64, 64)
        pix.fill(Qt.transparent)
        # small stylized square as logo
        logo.setPixmap(pix)
        logo.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #00b894, stop:1 #55efc4); border-radius:8px;")
        header_label = QLabel("<h2 style='margin:0'>Ayarlar</h2><div id='small'>Launcher Ayarları ve Sistem Bilgileri</div>")
        header.addWidget(logo)
        header.addWidget(header_label)
        header.addStretch()
        layout.addLayout(header)

        tabs = QTabWidget()
        tabs.setObjectName("settingsTabs")

        # --- Sistem Bilgileri Tab ---
        tab_info = QWidget()
        info_layout = QVBoxLayout()
        self.pc_info_text = QTextEdit()
        self.pc_info_text.setReadOnly(True)
        info_btn_layout = QHBoxLayout()
        self.refresh_btn = QPushButton("Yenile")
        self.refresh_btn.setObjectName("refreshBtn")
        self.refresh_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.refresh_btn.clicked.connect(self.refresh_pc_info)
        info_btn_layout.addWidget(self.refresh_btn)
        info_btn_layout.addStretch()
        info_layout.addLayout(info_btn_layout)
        info_layout.addWidget(self.pc_info_text)
        tab_info.setLayout(info_layout)

        # --- RAM Ayarları Tab ---
        tab_ram = QWidget()
        ram_layout = QVBoxLayout()
        ram_group = QGroupBox("RAM Temizleme Süresi (saniye)")
        ram_inner = QHBoxLayout()
        self.ram_spin = QSpinBox()
        self.ram_spin.setRange(10, 3600)
        self.ram_spin.setSingleStep(10)
        ram_inner.addWidget(self.ram_spin)
        ram_inner.addStretch()
        ram_group.setLayout(ram_inner)
        ram_layout.addWidget(ram_group)

        self.btn_temp_clear = AnimatedButton("Temp Klasörünü Temizle")
        self.btn_temp_clear.clicked.connect(self.clear_temp)
        ram_layout.addWidget(self.btn_temp_clear)
        tab_ram.setLayout(ram_layout)

        # --- Loglar Tab ---
        tab_log = QWidget()
        log_layout = QVBoxLayout()
        log_group = QGroupBox("Hata Logları & İşlem Geçmişi")
        log_inner = QVBoxLayout()
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        log_inner.addWidget(self.log_text)
        log_group.setLayout(log_inner)
        log_layout.addWidget(log_group)
        tab_log.setLayout(log_layout)

        tabs.addTab(tab_info, "Sistem")
        tabs.addTab(tab_ram, "Temizlik")
        tabs.addTab(tab_log, "Loglar")

        # Footer buttons
        footer = QHBoxLayout()
        self.btn_defaults = QPushButton("Varsayılanları Geri Yükle")
        self.btn_defaults.setObjectName("defaultBtn")
        self.btn_defaults.clicked.connect(self.restore_defaults)

        self.btn_save = QPushButton("Ayarları Kaydet")
        self.btn_save.setObjectName("saveBtn")
        self.btn_save.clicked.connect(self.save_settings)

        footer.addWidget(self.btn_defaults)
        footer.addStretch()
        footer.addWidget(self.btn_save)

        copyright_label = QLabel("© 2025 yasinoffcil48 tüm hakları saklıdır")
        copyright_label.setAlignment(Qt.AlignCenter)
        copyright_label.setObjectName("small")

        layout.addWidget(tabs)
        layout.addLayout(footer)
        layout.addWidget(copyright_label)
        self.setLayout(layout)

    def load_settings(self):
        self.pc_info_text.setText(get_pc_info())
        self.ram_spin.setValue(self.settings.get("ram_cleanup_interval", 60))
        self.log_text.setText("Ayarlar penceresi açıldı.\n")

    def refresh_pc_info(self):
        self.pc_info_text.setText(get_pc_info())
        self.log_text.append(f"{datetime.now().strftime('%H:%M:%S')} - Sistem bilgileri yenilendi.")
        self.log_func("Sistem bilgileri yenilendi.")

    def save_settings(self):
        self.settings["ram_cleanup_interval"] = self.ram_spin.value()
        save_settings(self.settings)
        self.log_func(f"RAM temizleme süresi ayarlandı: {self.ram_spin.value()} saniye.")
        self.log_text.append(f"{datetime.now().strftime('%H:%M:%S')} - Ayarlar kaydedildi.")
        QMessageBox.information(self, "Kaydedildi", "Ayarlar başarıyla kaydedildi.")

    def clear_temp(self):
        success, msg = clear_temp_folder()
        self.log_text.append(f"{datetime.now().strftime('%H:%M:%S')} - {msg}")
        self.log_func(msg)
        if success:
            QMessageBox.information(self, "Başarılı", msg)
        else:
            QMessageBox.warning(self, "Hata", msg)

    def restore_defaults(self):
        reply = QMessageBox.question(self, "Varsayılanlar", "Tüm ayarları varsayılanlara geri yüklemek istediğine emin misin?",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.settings = {"ram_cleanup_interval": 60}
            self.load_settings()
            save_settings(self.settings)
            self.log_text.append(f"{datetime.now().strftime('%H:%M:%S')} - Varsayılanlar yüklendi.")
            self.log_func("Ayarlar varsayılanlara döndü.")
            QMessageBox.information(self, "Tamam", "Varsayılan ayarlar yüklendi.")

class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Hakkında - rambo Launcher'ı")
        self.setModal(True)
        self.resize(520, 360)
        self.init_ui()
        self.setStyleSheet(self.about_stylesheet())

    def about_stylesheet(self):
        return """
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0f2027, stop:1 #203a43);
                color: #e8f6f3;
                font-family: 'Segoe UI', Arial;
            }
            QLabel#title {
                color: #ffd166;
                font-size: 20px;
                font-weight: bold;
            }
            QLabel#subtitle {
                color: #bfe3de;
                font-size: 12px;
            }
            QTextEdit {
                background-color: rgba(255,255,255,0.03);
                border: none;
                color: #e8f6f3;
            }
            QToolButton {
                background-color: #06d6a0;
                border-radius: 8px;
                padding: 8px;
                color: #003d2e;
            }
            QToolButton:hover { background-color: #38e6b9; }
        """

    def init_ui(self):
        layout = QVBoxLayout()

        header = QHBoxLayout()
        badge = QLabel()
        badge.setFixedSize(88, 88)
        badge.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #ffd166, stop:1 #ff8fab); border-radius:12px;")
        title_block = QVBoxLayout()
        title = QLabel("RAMBO'in GameLoop Launcher")
        title.setObjectName("title")
        subtitle = QLabel("Özel Sürüm • Beta • Hızlı ve Hafif")
        subtitle.setObjectName("subtitle")
        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        header.addWidget(badge)
        header.addLayout(title_block)
        header.addStretch()
        layout.addLayout(header)

        info = QTextEdit()
        info.setReadOnly(True)
        info.setHtml(
            "<b>YAPAN:</b> RAMBO<br>"
            "<b>SÜRÜM:</b> V6.0 BETA<br><br>"
            "Bu launcher, GameLoop ve benzeri emülatörleri kolayca yönetmek için tasarlandı. "
            "Profil bazlı ayar, temp temizleme ve sistem izleme özellikleri içerir. "
            "<i>Güç sende, uçuşa geç!</i><br><br>"
            "<b>İletişim & Sosyal:</b>"
        )
        layout.addWidget(info)

        # Social buttons row
        social_row = QHBoxLayout()
        insta_btn = QToolButton()
        insta_btn.setText("Instagram")
        insta_btn.clicked.connect(lambda: QDesktopServices.openUrl(
            QUrl("https://instagram.com/yasinoffcil48?igsh=MW9rNWgweXJmdnEzdg==")
        ))
        yt_btn = QToolButton()
        yt_btn.setText("YouTube")
        yt_btn.clicked.connect(lambda: QDesktopServices.openUrl(
            QUrl("https://youtube.com/@rambo240fps")
        ))
        tg_btn = QToolButton()
        tg_btn.setText("Telegram")
        tg_btn.clicked.connect(lambda: QDesktopServices.openUrl(
            QUrl("https://t.me/pcfpstxt")
        ))
        report_btn = QToolButton()
        report_btn.setText("Geri Bildirim")
        report_btn.clicked.connect(self.send_feedback)

        social_row.addWidget(insta_btn)
        social_row.addWidget(yt_btn)
        social_row.addWidget(tg_btn)
        social_row.addStretch()
        social_row.addWidget(report_btn)

        layout.addLayout(social_row)

        footer = QHBoxLayout()
        footer.addStretch()
        close_btn = QPushButton("Kapat")
        close_btn.clicked.connect(self.close)
        close_btn.setCursor(QCursor(Qt.PointingHandCursor))
        close_btn.setStyleSheet("background:#ffd166; padding:8px; border-radius:6px;")
        footer.addWidget(close_btn)

        layout.addStretch()
        layout.addLayout(footer)
        self.setLayout(layout)

    def send_feedback(self):
        # opens mailto or creates a quick tweet - simple feedback flow
        subject = quote_plus("GameLoop Launcher Feedback")
        body = quote_plus("Merhaba Yasin, uygulama hakkında şunları düşünüyordum: ")
        QDesktopServices.openUrl(QUrl(f"mailto:yasinoffcil48@example.com?subject={subject}&body={body}"))

class GameLoopLauncher(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🔥 GameLoop Launcher V8.1🔥")
        self.resize(700, 720)
        self.profiles = load_profiles()
        self.current_process = None
        self.cpu_temp_available = True  # Track if CPU temp monitoring is available
        self.init_ui()
        self.refresh_profiles()
        self.set_buttons_state(running=False)

        self.cpu_timer = QTimer()
        self.cpu_timer.timeout.connect(self.check_cpu_temp)
        self.cpu_timer.start(10000)

    def init_ui(self):
        self.menu_bar = QMenuBar(self)
        about_menu = self.menu_bar.addMenu("Hakkında")
        about_action = QAction("Bilgi...", self)
        about_action.triggered.connect(self.show_about)
        about_menu.addAction(about_action)

        settings_menu = self.menu_bar.addMenu("Ayarlar")
        settings_action = QAction("Ayarlar...", self)
        settings_action.triggered.connect(self.show_settings)
        settings_menu.addAction(settings_action)

        main_layout = QVBoxLayout()
        self.description_label = QLabel(
            "<b>🔥 GameLoop Launcher  Ultra - Özel Sürüm BETA 🔥</b><br>"
            "🎮 PUBG Mobile ve diğer Android emülatörlerini kolayca yönet!<br>"
            "⚡ Profil yönetimi, optimizasyon ve daha fazlası!"
        )
        self.description_label.setWordWrap(True)
        self.description_label.setAlignment(Qt.AlignCenter)

        profile_group = QGroupBox("Profiller")
        profile_layout = QVBoxLayout()
        self.profile_list = QListWidget()
        self.profile_list.currentItemChanged.connect(self.profile_selected)
        profile_layout.addWidget(self.profile_list)

        profile_btn_layout = QHBoxLayout()
        self.btn_add_profile = AnimatedButton("+ Profil Ekle")
        self.btn_add_profile.clicked.connect(self.add_profile)
        self.btn_del_profile = AnimatedButton("− Profili Sil")
        self.btn_del_profile.clicked.connect(self.delete_profile)
        profile_btn_layout.addWidget(self.btn_add_profile)
        profile_btn_layout.addWidget(self.btn_del_profile)
        profile_layout.addLayout(profile_btn_layout)
        profile_group.setLayout(profile_layout)

        config_group = QGroupBox("Profil Ayarları")
        config_layout = QGridLayout()
        self.lbl_exe = QLabel("GameLoop .exe yolu:")
        self.exe_path = QLineEdit()
        self.exe_path.setPlaceholderText("C:/Program Files/TxGameAssistant/ui/AndroidEmulatorEn.exe")
        config_layout.addWidget(self.lbl_exe, 0, 0)
        config_layout.addWidget(self.exe_path, 0, 1, 1, 2)

        self.lbl_args = QLabel("Başlatma Argümanları:")
        self.args_input = QLineEdit()
        self.args_input.setPlaceholderText("-vm 100")
        config_layout.addWidget(self.lbl_args, 1, 0)
        config_layout.addWidget(self.args_input, 1, 1, 1, 2)

        self.lbl_res = QLabel("Çözünürlük (W x H):")
        self.res_w = QLineEdit()
        self.res_w.setPlaceholderText("1920")
        self.res_h = QLineEdit()
        self.res_h.setPlaceholderText("1080")
        config_layout.addWidget(self.lbl_res, 2, 0)
        config_layout.addWidget(self.res_w, 2, 1)
        config_layout.addWidget(self.res_h, 2, 2)

        self.lbl_dpi = QLabel("DPI:")
        self.dpi = QLineEdit()
        self.dpi.setPlaceholderText("300")
        config_layout.addWidget(self.lbl_dpi, 3, 0)
        config_layout.addWidget(self.dpi, 3, 1, 1, 2)
        config_group.setLayout(config_layout)

        log_group = QGroupBox("ADMİN PANEL")
        log_layout = QVBoxLayout()
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setFixedHeight(150)
        log_layout.addWidget(self.log)
        log_group.setLayout(log_layout)

        btn_layout = QHBoxLayout()
        self.btn_launch = AnimatedButton("Oyna 🚀")
        self.btn_launch.clicked.connect(self.launch_emulator)
        self.btn_stop = AnimatedButton("Durdur ✋")
        self.btn_stop.clicked.connect(self.stop_emulator)
        btn_layout.addWidget(self.btn_launch)
        btn_layout.addWidget(self.btn_stop)

        self.dev_checkbox = QCheckBox("Geliştirici Seçeneklerini Göster")
        self.dev_checkbox.stateChanged.connect(self.toggle_dev_options)
        self.btn_disable_services = AnimatedButton("Gereksiz Hizmetleri Kapat")
        self.btn_disable_services.clicked.connect(self.disable_services)
        self.btn_disable_services.setVisible(False)

        main_layout.addWidget(self.description_label)
        main_layout.addWidget(self.dev_checkbox)
        main_layout.addWidget(self.btn_disable_services)
        main_layout.addWidget(profile_group)
        main_layout.addWidget(config_group)
        main_layout.addWidget(log_group)
        main_layout.addLayout(btn_layout)
        main_layout.addStretch()
        self.setLayout(main_layout)
        self.layout().setMenuBar(self.menu_bar)

    def toggle_dev_options(self, state):
        self.btn_disable_services.setVisible(state == Qt.Checked)
        self.log_msg("Geliştirici seçenekleri " + ("aktif" if state == Qt.Checked else "pasif"))

    def disable_services(self):
        self.log_msg("Gereksiz hizmetler kapatılıyor... (Uyarı: Bu işlem anti-cheat tarafından riskli olarak algılanabilir!)")
        services_to_stop = ["WSearch"]
        stopped = []
        failed = []
        for svc in services_to_stop:
            try:
                subprocess.run(["sc", "stop", svc], capture_output=True, check=True)
                stopped.append(svc)
            except Exception as e:
                failed.append((svc, str(e)))

        msg = f"Durdurulan hizmetler: {', '.join(stopped)}"
        if failed:
            msg += "\nBaşarısız olanlar: " + ", ".join(f"{s[0]} ({s[1]})" for s in failed)
        QMessageBox.information(self, "Hizmetler Kapatıldı", msg)
        self.log_msg(msg)

    def show_about(self):
        dlg = AboutDialog(self)
        dlg.exec_()

    def show_settings(self):
        dlg = SettingsDialog(self, self.log_msg)
        dlg.exec_()

    def log_msg(self, message):
        now = datetime.now().strftime("%H:%M:%S")
        self.log.append(f"[{now}] {message}")

    def refresh_profiles(self):
        self.profile_list.clear()
        for name in self.profiles.keys():
            self.profile_list.addItem(name)
        if self.profile_list.count() > 0:
            self.profile_list.setCurrentRow(0)

    def profile_selected(self, current, previous=None):
        if current is None:
            return
        name = current.text()
        profile = self.profiles.get(name, {})
        self.exe_path.setText(profile.get("exe", ""))
        self.args_input.setText(profile.get("args", ""))
        self.res_w.setText(str(profile.get("width", "")))
        self.res_h.setText(str(profile.get("height", "")))
        self.dpi.setText(str(profile.get("dpi", "")))
        self.log_msg(f"Profil '{name}' seçildi.")

    def add_profile(self):
        text, ok = QInputDialog.getText(self, "Yeni Profil", "Profil adı gir:")
        if ok and text.strip():
            name = text.strip()
            if name in self.profiles:
                QMessageBox.warning(self, "Hata", "Bu isimde profil zaten var!")
                return
            self.profiles[name] = {"exe": "", "args": "", "width": "1280", "height": "720", "dpi": "320"}
            save_profiles(self.profiles)
            self.refresh_profiles()
            self.log_msg(f"Profil '{name}' eklendi.")

    def delete_profile(self):
        item = self.profile_list.currentItem()
        if not item:
            QMessageBox.warning(self, "Hata", "Silinecek profil seç!")
            return
        name = item.text()
        reply = QMessageBox.question(self, "Profil Sil", f"'{name}' profili silinsin mi?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.profiles.pop(name, None)
            save_profiles(self.profiles)
            self.refresh_profiles()
            self.log_msg(f"Profil '{name}' silindi.")

    def save_current_profile(self):
        item = self.profile_list.currentItem()
        if not item:
            self.log_msg("Profil kaydedilemiyor, profil seç!")
            return
        name = item.text()
        self.profiles[name] = {
            "exe": self.exe_path.text().strip(),
            "args": self.args_input.text().strip().lower(),
            "width": self.res_w.text().strip(),
            "height": self.res_h.text().strip(),
            "dpi": self.dpi.text().strip()
        }
        save_profiles(self.profiles)
        self.log_msg(f"Profil '{name}' kaydedildi.")

    def launch_emulator(self):
        if self.current_process is not None:
            self.log_msg("Emülatör zaten çalışıyor!")
            return
        exe = self.exe_path.text().strip()
        if not exe or not Path(exe).exists():
            QMessageBox.warning(self, "Hata", "Geçerli bir GameLoop .exe yolu gir.")
            return
        args = self.args_input.text().strip().lower().split() if self.args_input.text().strip() else []
        safe_args = ["-vm"]  # Whitelist safe arguments
        if any(arg not in safe_args for arg in args if arg.startswith("-")):
            self.log_msg("Uyarı: Bilinmeyen başlatma argümanları tespit edildi. Ban riskini önlemek için yalnızca güvenli argümanlar kullanın.")
        self.save_current_profile()
        self.log_msg(f"'{exe}' başlatılıyor... Args: {' '.join(args)}")
        try:
            cmd = [exe] + args
            self.current_process = subprocess.Popen(cmd)
            self.set_buttons_state(running=True)
            self.log_msg("Emülatör başlatıldı.")
            self.timer = QTimer()
            self.timer.timeout.connect(self.check_process)
            self.timer.start(1000)
        except Exception as e:
            self.log_msg(f"Hata: {e}")
            QMessageBox.critical(self, "Başlatma Hatası", str(e))

    def stop_emulator(self):
        if not self.current_process:
            self.log_msg("Çalışan emülatör yok.")
            return
        self.log_msg("Emülatör durduruluyor...")
        try:
            self.current_process.terminate()
            self.current_process.wait(timeout=5)
        except Exception:
            self.current_process.kill()
        self.current_process = None
        self.set_buttons_state(running=False)
        self.log_msg("Emülatör durduruldu.")
        if hasattr(self, "timer"):
            self.timer.stop()

    def check_process(self):
        if self.current_process.poll() is not None:
            self.log_msg("Emülatör kapandı.")
            self.current_process = None
            self.set_buttons_state(running=False)
            if hasattr(self, "timer"):
                self.timer.stop()

    def check_cpu_temp(self):
        if not self.cpu_temp_available:
            return  # Skip if temperature monitoring is disabled
        temp = get_cpu_temp()
        if temp is not None:
            self.log_msg(f"CPU Sıcaklığı: {temp:.1f}°C")
            if temp > 75:
                QMessageBox.warning(self, "Sıcaklık Uyarısı", f"CPU sıcaklığı {temp:.1f}°C! Sistem aşırı ısınıyor.")
        else:
            self.log_msg("CPU sıcaklığı okunamadı. Sensör verisi bulunamadı veya erişim reddedildi.")
            self.cpu_temp_available = False  # Disable further checks
            QMessageBox.warning(self, "Uyarı", "CPU sıcaklık izleme desteklenmiyor. Bu özellik devre dışı bırakıldı.")

    def set_buttons_state(self, running):
        self.btn_launch.update_style(not running)
        self.btn_stop.update_style(running)

def set_app_style(app):
    app.setStyleSheet("""
        QWidget {
            background-color: #2d3436;
            color: #dfe6e9;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 14px;
        }
        QLineEdit, QTextEdit, QListWidget {
            background-color: #353b48;
            border: 1px solid #636e72;
            border-radius: 8px;
            padding: 8px;
            color: #dfe6e9;
        }
        QLineEdit:focus {
            border: 1px solid #00b894;
        }
        QPushButton {
            background-color: #00b894;
            border: none;
            color: white;
            padding: 10px 20px;
            border-radius: 10px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #55efc4;
        }
        QPushButton:disabled {
            background-color: #636e72;
            color: #b2bec3;
        }
        QMenuBar {
            background-color: #2d3436;
            color: #dfe6e9;
        }
        QMenuBar::item:selected {
            background-color: #00b894;
        }
        QLabel {
            color: #dfe6e9;
        }
        QGroupBox {
            border: 1px solid #636e72;
            border-radius: 8px;
            margin-top: 10px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top center;
            padding: 0 3px;
            color: #00b894;
        }
    """)

if __name__ == "__main__":
    if not is_admin():
        print("Admin hakları yok, admin olarak yeniden başlatılıyor...")
        if not run_as_admin():
            print("Yönetici hakları alınamadı, çıkılıyor.")
            sys.exit(1)
        sys.exit(0)

    app = QApplication(sys.argv)
    set_app_style(app)
    window = GameLoopLauncher()
    window.show()
    sys.exit(app.exec_())
