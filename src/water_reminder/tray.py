from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QObject, pyqtSignal

from .config import get_asset_path

class TrayManager(QObject):
    test_requested = pyqtSignal()
    preview_3d_requested = pyqtSignal()
    preview_3d_run_requested = pyqtSignal()
    toast_requested = pyqtSignal()
    drink_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    pause_requested = pyqtSignal(int)
    quit_requested = pyqtSignal()

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config

        self.tray = QSystemTrayIcon(parent)
        icon_path = get_asset_path("icon.png")
        self.tray.setIcon(QIcon(icon_path))
        self.tray.activated.connect(self._on_tray_activated)

        self._build_menu()
        self.update_tooltip()
        self.tray.show()

    def _build_menu(self):
        self.menu = QMenu()
        self.menu.setStyleSheet("""
            QMenu {
                background-color: rgba(255, 255, 255, 0.96);
                border: 0.5px solid rgba(0, 0, 0, 0.12);
                border-radius: 10px;
                padding: 6px;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', sans-serif;
            }
            QMenu::item {
                padding: 6px 20px 6px 12px;
                border-radius: 6px;
                color: #1D1D1F;
                font-size: 13px;
                font-weight: 500;
            }
            QMenu::item:selected {
                background-color: #007AFF;
                color: #FFFFFF;
            }
            QMenu::item:disabled {
                color: #8E8E93;
                font-weight: 600;
                font-size: 11px;
            }
            QMenu::separator {
                height: 1px;
                background: #E5E5EA;
                margin: 4px 6px;
            }
        """)

        # App title header
        title_act = self.menu.addAction("PIXEL WATER BUDDY")
        title_act.setEnabled(False)

        self.menu.addSeparator()

        test_act = self.menu.addAction("🎬 Test Reminder Animation")
        test_act.triggered.connect(self.test_requested.emit)

        self.preview_3d_action = self.menu.addAction("Preview 3D Walk")
        self.preview_3d_action.triggered.connect(self.preview_3d_requested.emit)
        self.preview_3d_run_action = self.menu.addAction("Preview 3D Run")
        self.preview_3d_run_action.triggered.connect(self.preview_3d_run_requested.emit)
        toast_action = self.menu.addAction("Play WaterBuddy Toast")
        toast_action.triggered.connect(self.toast_requested.emit)

        drink_act = self.menu.addAction("💧 Drank Water (+1 Glass)")
        drink_act.triggered.connect(self.drink_requested.emit)

        stats_act = self.menu.addAction("📊 Settings & Habits...")
        stats_act.triggered.connect(self.settings_requested.emit)

        self.menu.addSeparator()

        # Pause Submenu
        pause_menu = self.menu.addMenu("⏸️ Pause Reminders")
        p30 = pause_menu.addAction("Pause 30 mins")
        p30.triggered.connect(lambda: self.pause_requested.emit(30))
        p60 = pause_menu.addAction("Pause 1 hour")
        p60.triggered.connect(lambda: self.pause_requested.emit(60))
        p120 = pause_menu.addAction("Pause 2 hours")
        p120.triggered.connect(lambda: self.pause_requested.emit(120))
        resume = pause_menu.addAction("▶️ Resume Normal Schedule")
        resume.triggered.connect(lambda: self.pause_requested.emit(0))

        self.menu.addSeparator()

        quit_act = self.menu.addAction("Quit Pixel Water Buddy")
        quit_act.triggered.connect(self.quit_requested.emit)

        self.tray.setContextMenu(self.menu)

    def update_tooltip(self):
        count = self.config.get_today_count()
        goal = self.config.daily_goal
        int_m = self.config.interval_minutes
        self.tray.setToolTip(f"Pixel Water Buddy 💧\nToday: {count}/{goal} glasses\nInterval: every {int_m}m")

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.settings_requested.emit()

    def show_message(self, title, msg):
        self.tray.showMessage(title, msg, QSystemTrayIcon.MessageIcon.Information, 3000)
