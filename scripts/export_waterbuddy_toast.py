"""Export the tray animation as a 720p studio-lit movie (requires ffmpeg on PATH)."""

import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtWidgets import QApplication
from water_reminder.waterbuddy_film import DURATION, WaterBuddyFilm


def main():
    app = QApplication([])
    film = WaterBuddyFilm()
    target = ROOT / "media" / "WaterBuddy-toast.mp4"
    target.parent.mkdir(exist_ok=True)
    fps = 30
    image = QImage(1280, 720, QImage.Format.Format_RGBA8888)
    command = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgba",
               "-video_size", "1280x720", "-framerate", str(fps), "-i", "-", "-an",
               "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for i in range(round(DURATION*fps)):
            painter = QPainter(image)
            film.paint(painter, image.width(), image.height(), i/fps, studio=True)
            painter.end()
            encoder.stdin.write(image.constBits().asstring(image.sizeInBytes()))
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Movie export failed")
    print(target)


if __name__ == "__main__":
    main()
