"""Exercise both reminder choices with disposable settings and hydration history."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PyQt6.QtWidgets import QApplication
from water_reminder.config import Config
from water_reminder.pet_window import PetWindow, PetState


def run_simulation():
    app = QApplication.instance() or QApplication(sys.argv)
    with TemporaryDirectory() as directory, patch("water_reminder.config.get_app_dir", return_value=directory):
        cfg = Config()
        cfg.sound_enabled = False
        pet = PetWindow(cfg)
        pet.walk_speed = 30

        def advance_to(state):
            for _ in range(200):
                if pet.state == state:
                    break
                pet._on_movement_tick()
                app.processEvents()
            assert pet.state == state, f"Expected {state}, got {pet.state}"

        for drink in (True, False):
            assert pet.state == PetState.WAITING
            pet.trigger_reminder()
            assert pet.state == PetState.WALKING_IN
            advance_to(PetState.REMINDING)
            assert pet.bubble.isVisible()

            before = cfg.get_today_count()
            if drink:
                pet._on_drank_clicked()
                assert pet.state == PetState.HAPPY
            else:
                pet._on_snooze_clicked()
                assert pet.state == PetState.SAD
            assert cfg.get_today_count() == before + int(drink)

            pet._start_walking_out()
            assert pet.state == PetState.WALKING_OUT
            if not drink:
                assert pet.exit_animation == "sad_walk_out"
            advance_to(PetState.WAITING)
            minutes = cfg.interval_minutes if drink else cfg.snooze_minutes
            assert pet.reminder_timer.interval() == minutes * 60_000

        pet.close()
    print("Both reminder paths passed.")


if __name__ == "__main__":
    run_simulation()
