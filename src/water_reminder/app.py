import sys

# Ensure UTF-8 output on Windows terminals
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon

from .config import Config, get_asset_path
from .pet_window import PetWindow, PetState
from .tray import TrayManager
from .settings_dialog import SettingsDialog
from .waterbuddy_film import ToastWindow

class WaterReminderApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("Pixel Water Buddy")
        self.app.setQuitOnLastWindowClosed(False)

        # Set app icon
        icon_path = get_asset_path("icon.png")
        self.app.setWindowIcon(QIcon(icon_path))

        self.config = Config()
        self.pet = PetWindow(self.config)
        self.tray = TrayManager(self.config)
        self.settings_dialog = None
        self.toast_window = None

        self._connect_signals()

    def _connect_signals(self):
        # Tray connections
        self.tray.test_requested.connect(self._test_reminder)
        self.tray.preview_3d_requested.connect(lambda: self.pet.trigger_reminder(preview_3d=True))
        self.tray.preview_3d_run_requested.connect(lambda: self.pet.trigger_reminder(preview_3d_run=True))
        self.tray.toast_requested.connect(self._play_toast)
        self.tray.menu.aboutToShow.connect(self._update_preview_actions)
        self.tray.drink_requested.connect(self._manual_drink)
        self.tray.settings_requested.connect(self._open_settings)
        self.tray.pause_requested.connect(self._pause_reminders)
        self.tray.quit_requested.connect(self.app.quit)

        # Pet Window connections
        self.pet.stats_changed.connect(self.tray.update_tooltip)
        self.pet.reminder_finished.connect(self.tray.update_tooltip)

    def _play_toast(self):
        if self.toast_window is None:
            self.toast_window = ToastWindow()
        self.toast_window.play()

    def _update_preview_actions(self):
        ready = self.pet.state == PetState.WAITING
        self.tray.preview_3d_action.setEnabled(ready)
        self.tray.preview_3d_run_action.setEnabled(ready)

    def _test_reminder(self):
        self.pet.trigger_reminder()

    def _manual_drink(self):
        count = self.config.record_drink()
        self.tray.update_tooltip()
        self.tray.show_message("💧 Water Recorded!", f"Awesome! That's {count}/{self.config.daily_goal} glasses today!")

    def _open_settings(self):
        if self.settings_dialog is None or not self.settings_dialog.isVisible():
            self.settings_dialog = SettingsDialog(self.config)
            self.settings_dialog.test_reminder_requested.connect(self._test_reminder)
            self.settings_dialog.settings_saved.connect(self._on_settings_saved)
            self.settings_dialog.show()
        else:
            self.settings_dialog.raise_()
            self.settings_dialog.activateWindow()

    def _on_settings_saved(self):
        self.pet.walk_speed = self.config.walk_speed
        self.pet.reset_reminder_timer(self.config.interval_minutes)
        self.tray.update_tooltip()

    def _pause_reminders(self, minutes):
        if minutes == 0:
            self.pet.reset_reminder_timer(self.config.interval_minutes)
            self.tray.show_message("▶️ Reminders Resumed", f"Reminding you every {self.config.interval_minutes} minutes.")
        else:
            self.pet.reset_reminder_timer(minutes)
            self.tray.show_message("⏸️ Reminders Paused", f"Reminders paused for {minutes} minutes.")
        self.tray.update_tooltip()

    def run(self, trigger_startup_reminder=True):
        count = self.config.get_today_count()
        goal = self.config.daily_goal
        int_m = self.config.interval_minutes

        print("=" * 56, flush=True)
        print("  Pixel Water Buddy -- Desktop Hydration Companion", flush=True)
        print("=" * 56, flush=True)
        print(f"* Active in Windows System Tray (water bottle icon)", flush=True)
        print(f"* Today's Hydration: {count} / {goal} glasses", flush=True)
        print(f"* Reminder Frequency: Every {int_m} minutes", flush=True)
        print(f"* Companion walking in momentarily...", flush=True)
        print("* Right-click system tray icon for habits & settings.", flush=True)
        print("-" * 56, flush=True)
        print("[Press Ctrl+C or right-click tray icon -> 'Quit' to exit]", flush=True)

        if trigger_startup_reminder:
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(1200, self.pet.trigger_reminder)

        return self.app.exec()

def main():
    app = WaterReminderApp()
    sys.exit(app.run())

if __name__ == "__main__":
    main()
