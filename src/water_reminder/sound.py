import os
import sys
from .config import get_asset_path

class SoundPlayer:
    def __init__(self, config):
        self.config = config

    def _play(self, filename):
        if not self.config.sound_enabled:
            return
        if sys.platform == 'win32':
            try:
                import winsound
                path = get_asset_path(filename)
                if os.path.exists(path):
                    winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            except Exception as e:
                print(f"Sound playback error: {e}")

    def play_enter(self):
        self._play('enter.wav')

    def play_drink(self):
        self._play('drink.wav')

    def play_snooze(self):
        self._play('snooze.wav')
