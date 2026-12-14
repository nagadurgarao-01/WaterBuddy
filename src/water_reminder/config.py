import json
import os
import sys
from datetime import date, datetime

def get_app_dir():
    appdata = os.getenv('APPDATA')
    if appdata:
        path = os.path.join(appdata, 'PixelWaterBuddy')
    else:
        path = os.path.join(os.path.expanduser('~'), '.pixel_water_buddy')
    os.makedirs(path, exist_ok=True)
    return path

def get_asset_path(filename):
    if hasattr(sys, '_MEIPASS'):
        bundle_path = os.path.join(sys._MEIPASS, 'assets', filename)
        if os.path.exists(bundle_path):
            return bundle_path

    exe_dir = os.path.dirname(sys.executable)
    exe_path = os.path.join(exe_dir, 'assets', filename)
    if os.path.exists(exe_path):
        return exe_path

    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    local_path = os.path.join(base_dir, 'assets', filename)
    if os.path.exists(local_path):
        return local_path

    cwd_path = os.path.join(os.getcwd(), 'assets', filename)
    if os.path.exists(cwd_path):
        return cwd_path

    return local_path

class Config:
    DEFAULT_CONFIG = {
        "interval_minutes": 60,
        "snooze_minutes": 10,
        "daily_goal": 8,
        "sound_enabled": True,
        "launch_at_startup": False,
        "walk_speed": 2.0
    }

    def __init__(self):
        self.config_file = os.path.join(get_app_dir(), 'settings.json')
        self.stats_file = os.path.join(get_app_dir(), 'stats.json')
        self.data = dict(self.DEFAULT_CONFIG)
        self.stats = {
            "records": {},  # "YYYY-MM-DD": count
            "streak": 0,
            "last_active_date": ""
        }
        self.load()

    def load(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    self.data.update(saved)
                    # Automatically upgrade to uniform 2.0 px pace for flawless sub-pixel rendering
                    if self.data.get("walk_speed", 2.0) > 2.5 or self.data.get("walk_speed") == 1.8:
                        self.data["walk_speed"] = 2.0
                        self.save()
            except Exception as e:
                print(f"Error loading config: {e}")
        
        if os.path.exists(self.stats_file):
            try:
                with open(self.stats_file, 'r', encoding='utf-8') as f:
                    self.stats.update(json.load(f))
            except Exception as e:
                print(f"Error loading stats: {e}")

    def save(self):
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2)
            with open(self.stats_file, 'w', encoding='utf-8') as f:
                json.dump(self.stats, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")

    # Settings getters / setters
    @property
    def interval_minutes(self):
        return self.data.get("interval_minutes", 60)

    @interval_minutes.setter
    def interval_minutes(self, val):
        self.data["interval_minutes"] = max(1, int(val))
        self.save()

    @property
    def snooze_minutes(self):
        return self.data.get("snooze_minutes", 10)

    @snooze_minutes.setter
    def snooze_minutes(self, val):
        self.data["snooze_minutes"] = max(1, int(val))
        self.save()

    @property
    def daily_goal(self):
        return self.data.get("daily_goal", 8)

    @daily_goal.setter
    def daily_goal(self, val):
        self.data["daily_goal"] = max(1, int(val))
        self.save()

    @property
    def sound_enabled(self):
        return self.data.get("sound_enabled", True)

    @sound_enabled.setter
    def sound_enabled(self, val):
        self.data["sound_enabled"] = bool(val)
        self.save()

    @property
    def walk_speed(self):
        return float(self.data.get("walk_speed", 1.8))

    @walk_speed.setter
    def walk_speed(self, val):
        self.data["walk_speed"] = max(0.5, min(6.0, float(val)))
        self.save()

    @property
    def launch_at_startup(self):
        return self.data.get("launch_at_startup", False)

    @launch_at_startup.setter
    def launch_at_startup(self, val):
        self.data["launch_at_startup"] = bool(val)
        self.save()
        self._update_windows_startup(self.data["launch_at_startup"])

    def _update_windows_startup(self, enable):
        if sys.platform != 'win32':
            return
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE
            )
            app_name = "PixelWaterBuddy"
            if enable:
                python_exe = sys.executable
                if "python.exe" in python_exe.lower() and os.path.exists(python_exe.replace("python.exe", "pythonw.exe")):
                    python_exe = python_exe.replace("python.exe", "pythonw.exe")
                script_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "water_reminder.py")
                cmd = f'"{python_exe}" "{script_path}"'
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, app_name)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except Exception as e:
            print(f"Failed to update startup registry: {e}")

    # Stats tracking
    def get_today_count(self):
        today_str = date.today().isoformat()
        return self.stats["records"].get(today_str, 0)

    def record_drink(self):
        today_str = date.today().isoformat()
        current = self.stats["records"].get(today_str, 0)
        self.stats["records"][today_str] = current + 1
        
        last_date_str = self.stats.get("last_active_date", "")
        if last_date_str != today_str:
            if last_date_str:
                try:
                    last_date = datetime.strptime(last_date_str, "%Y-%m-%d").date()
                    delta = (date.today() - last_date).days
                    if delta == 1:
                        self.stats["streak"] = self.stats.get("streak", 0) + 1
                    elif delta > 1:
                        self.stats["streak"] = 1
                except Exception:
                    self.stats["streak"] = 1
            else:
                self.stats["streak"] = 1
            self.stats["last_active_date"] = today_str
            
        self.save()
        return self.stats["records"][today_str]

    def get_recent_history(self, days=7):
        from datetime import timedelta
        history = []
        today = date.today()
        for i in range(days - 1, -1, -1):
            day = today - timedelta(days=i)
            day_str = day.isoformat()
            history.append({
                "date": day_str,
                "label": day.strftime("%a"),
                "count": self.stats["records"].get(day_str, 0)
            })
        return history
