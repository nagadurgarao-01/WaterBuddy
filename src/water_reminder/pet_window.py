import random
from enum import Enum, auto

from PyQt6.QtWidgets import QWidget, QLabel, QApplication
from PyQt6.QtCore import Qt, QTimer, QPoint, pyqtSignal
from PyQt6.QtGui import QPixmap, QPainter, QColor, QBrush, QTransform

from .config import get_asset_path
from .speech_bubble import SpeechBubble
from .sound import SoundPlayer
from .run_scene import RunScene

class PetState(Enum):
    WAITING = auto()
    WALKING_IN = auto()
    REMINDING = auto()
    HAPPY = auto()
    SAD = auto()
    WALKING_OUT = auto()

class Particle:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = random.uniform(-1.8, 1.8)
        self.vy = random.uniform(-3.8, -1.2)
        self.size = random.uniform(3, 7)
        self.life = 1.0
        self.decay = random.uniform(0.016, 0.030)
        colors = [
            QColor(46, 204, 113),  # emerald
            QColor(52, 152, 219),  # water blue
            QColor(241, 196, 15),  # gold star
            QColor(155, 89, 182),  # violet
            QColor(255, 255, 255)  # white sparkle
        ]
        self.color = random.choice(colors)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= self.decay
        return self.life > 0

class PetWindow(QWidget):
    reminder_finished = pyqtSignal()
    stats_changed = pyqtSignal()

    WINDOW_W = 508
    WINDOW_H = 320
    CHAR_X = 290
    CHAR_Y = 92
    CHAR_W = 208
    CHAR_H = 208
    DEPTH_WALKS = ("walk_3d_in", "walk_3d_out")

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.sound = SoundPlayer(config)
        self.state = PetState.WAITING
        self.current_anim = None
        self.particles = []
        self._last_was_snooze = False
        self.entrance_animation = "walk_left"
        self._last_entrance_animation = None
        self.exit_animation = "walk_right"
        self._last_exit_animation = None
        self._preview_exit = None
        self.run_scene = None
        self.run_progress = 0.0

        # Window settings for floating desktop overlay
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(self.WINDOW_W, self.WINDOW_H)

        self.animations = self._load_animations()
        self.animation_index = 0
        self.animation_loop = True
        self.animation_timer = QTimer(self)
        self.animation_timer.timeout.connect(self._on_animation_tick)

        # Timers with high-resolution Windows multimedia precision
        self.reminder_timer = QTimer(self)
        self.reminder_timer.timeout.connect(self.trigger_reminder)

        self.move_timer = QTimer(self)
        self.move_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.move_timer.setInterval(16) # ~60 FPS high-precision tick
        self.move_timer.timeout.connect(self._on_movement_tick)

        self.particle_timer = QTimer(self)
        self.particle_timer.setInterval(25)
        self.particle_timer.timeout.connect(self._on_particle_tick)

        self.reaction_timer = QTimer(self)
        self.reaction_timer.setSingleShot(True)
        self.reaction_timer.timeout.connect(self._start_walking_out)

        # Movement tracking
        self.start_x = 0.0
        self.current_x = 0.0
        self.target_x = 0.0
        self.fixed_y = 0.0
        self.walk_speed = self.config.walk_speed

        # Dragging support
        self.is_dragging = False
        self.drag_start_pos = QPoint()

        self._init_ui()
        self.reset_reminder_timer(self.config.interval_minutes)

    def _load_animations(self):
        atlas = QPixmap(get_asset_path("waterbuddy_reminder.webp"))
        if atlas.width() != 16*self.CHAR_W or atlas.height() != 5*self.CHAR_H:
            raise RuntimeError("Missing or invalid WaterBuddy reminder artwork")
        def frames(row):
            return [atlas.copy(i*self.CHAR_W, row*self.CHAR_H, self.CHAR_W, self.CHAR_H) for i in range(16)]

        def mirrored(sequence):
            flip = QTransform().scale(-1, 1)
            return [frame.transformed(flip) for frame in sequence]

        walk, toast, sad, march, rear = (frames(row) for row in range(5))
        walk_left, march_left = mirrored(walk), mirrored(march)
        # Raise the glass once, hold, nod, and return to the raised-glass pose.
        toast = toast[:8] + [toast[7]] * 6 + toast[8:] + toast[8:][::-1]

        return {
            "walk_left": (walk_left, 43, True),
            "walk_right": (walk, 43, True),
            "moonwalk": (walk[::-1], 51, True),
            "moonwalk_out": (walk_left[::-1], 51, True),
            "funny_walk": (march_left, 35, True),
            "funny_walk_out": (march, 35, True),
            "walk_3d_in": (march_left, 0, True),
            "walk_3d_out": (rear, 0, True),
            "idle": ([toast[0]], 0, False),
            "happy": (toast, 76, False),
            "sad": ([sad[0]], 0, False),
            "sad_walk_out": (sad, 78, True),
        }

    def _init_ui(self):
        # Character label fixed at right side of overlay window
        self.char_label = QLabel(self)
        self.char_label.setGeometry(self.CHAR_X, self.CHAR_Y, self.CHAR_W, self.CHAR_H)
        self.char_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Speech bubble fixed at left side of character
        self.bubble = SpeechBubble(self.config, self)
        self.bubble.setGeometry(5, 45, 280, 240)
        self.bubble.drank_clicked.connect(self._on_drank_clicked)
        self.bubble.snooze_clicked.connect(self._on_snooze_clicked)
        self.bubble.interval_changed.connect(self._on_interval_changed)
        self.bubble.hide()

        self.hide()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.current_anim == "run_3d":
            painter = QPainter(self)
            self.run_scene.draw(painter, QPoint(self.CHAR_X + self.CHAR_W // 2, self.CHAR_Y + self.CHAR_H),
                                self.run_progress, self.state == PetState.WALKING_OUT)
            painter.end()
        if self.particles:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            for p in self.particles:
                c = QColor(p.color)
                c.setAlpha(int(max(0, min(255, p.life * 255))))
                painter.setBrush(QBrush(c))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(int(p.x), int(p.y), int(p.size), int(p.size))

    def _play_animation(self, anim_name):
        if self.current_anim == anim_name:
            return
        self.current_anim = anim_name
        self.animation_timer.stop()
        if anim_name == "run_3d":
            if self.run_scene is None:
                front = self.animations["funny_walk_out"][0][::2]
                left = self.animations["funny_walk"][0][::2]
                back = self.animations["walk_3d_out"][0][::2]
                back_left = [frame.transformed(QTransform().scale(-1, 1)) for frame in back]
                self.run_scene = RunScene((front, left, left, back_left, back, back, front, front))
            self.run_progress = 0.0
            self.char_label.hide()
            self.setFixedSize(self.WINDOW_W + 250, self.WINDOW_H)
            self.update()
            return
        self.setFixedSize(self.WINDOW_W, self.WINDOW_H)
        self.char_label.show()
        self.char_label.setGeometry(self.CHAR_X, self.CHAR_Y, self.CHAR_W, self.CHAR_H)
        self.char_label.setScaledContents(anim_name in self.DEPTH_WALKS)
        frames, interval, loop = self.animations.get(anim_name, ([], 0, False))
        if not frames or frames[0].isNull():
            self.char_label.setText("💧")
            return

        self.char_label.setText("")
        self.animation_index = 0
        self.animation_loop = loop
        self.char_label.setPixmap(frames[0])
        if interval:
            self.animation_timer.start(interval)

    def _update_depth_walk(self, travelled, remaining):
        """Project the 3D walk onto the desktop and advance its gait by distance."""
        travelled = max(0.0, travelled)
        remaining = max(0.0, remaining)
        progress = travelled / max(1.0, travelled + remaining)
        distance_from_viewer = 1.0 - progress if self.current_anim == "walk_3d_in" else progress
        scale = 1.0 - 0.45 * distance_from_viewer
        width = round(self.CHAR_W * scale)
        height = round(self.CHAR_H * scale)
        ground_y = self.CHAR_Y + self.CHAR_H - round(56 * distance_from_viewer)
        self.char_label.setGeometry(self.CHAR_X + (self.CHAR_W - width) // 2, ground_y - height, width, height)

        frames, _, _ = self.animations[self.current_anim]
        index = int(travelled / 12) % len(frames)
        if index != self.animation_index:
            self.animation_index = index
            self.char_label.setPixmap(frames[index])

    def _on_animation_tick(self):
        frames, _, _ = self.animations.get(self.current_anim, ([], 0, False))
        if not frames:
            self.animation_timer.stop()
            return

        if self.animation_index < len(frames) - 1:
            self.animation_index += 1
        elif self.animation_loop:
            self.animation_index = 0
        else:
            self.animation_timer.stop()
            return
        self.char_label.setPixmap(frames[self.animation_index])

    def reset_reminder_timer(self, minutes):
        self.reminder_timer.stop()
        interval_ms = int(minutes * 60 * 1000)
        self.reminder_timer.start(interval_ms)
        print(f"[Timer] Next reminder scheduled in {minutes} minutes.", flush=True)

    def trigger_reminder(self, *, preview_3d=False, preview_3d_run=False):
        if self.state != PetState.WAITING:
            return

        entrance_options = ("walk_left", "moonwalk", "funny_walk", "walk_3d_in", "run_3d")
        choices = [option for option in entrance_options if option != self._last_entrance_animation]
        self._preview_exit = None
        if preview_3d_run:
            self.entrance_animation, self._preview_exit = "run_3d", "run_3d"
        elif preview_3d:
            self.entrance_animation, self._preview_exit = "walk_3d_in", "walk_3d_out"
        else:
            self.entrance_animation = random.choice(choices)
        self._last_entrance_animation = self.entrance_animation

        screen = QApplication.primaryScreen().availableGeometry()

        # Fixed Y coordinate near bottom of the screen
        self.fixed_y = float(screen.bottom() - self.WINDOW_H - 20)

        # Character starts off-screen at the right edge
        self.current_x = float(screen.right() + 15 - self.CHAR_X)
        # Resting position: character's right edge is 40px from screen right
        self.target_x = float(screen.right() - (self.CHAR_X + self.CHAR_W) - 40)
        self.start_x = self.current_x
        if self.entrance_animation == "run_3d":
            self.current_x = self.target_x
        entrance_name = self.entrance_animation.replace("_", " ")
        print(f"[Companion] Entering with {entrance_name} (speed: {self.walk_speed:.1f})...", flush=True)

        self.move(int(round(self.current_x)), int(round(self.fixed_y)))
        self.bubble.hide()
        self.show()

        # Set walking in state
        self.state = PetState.WALKING_IN
        self._play_animation(self.entrance_animation)
        if self.entrance_animation == "walk_3d_in":
            self._update_depth_walk(0.0, self.start_x - self.target_x)
        self.sound.play_enter()
        self.move_timer.start()

    def _on_movement_tick(self):
        if self.current_anim == "run_3d":
            self.run_progress = min(1.0, self.run_progress + self.walk_speed * self.move_timer.interval() / 5600)
            self.update()
            if self.run_progress == 1:
                self.move_timer.stop()
                if self.state == PetState.WALKING_IN:
                    self._enter_reminding_state()
                else:
                    self._finish_and_hide()
            return
        if self.state == PetState.WALKING_IN:
            if self.current_x > self.target_x:
                rem = self.current_x - self.target_x
                trav = self.start_x - self.current_x

                # Smooth ease-in at screen edge, smooth ease-out before stopping
                if rem < 22.0:
                    ease = max(0.40, rem / 22.0)
                elif trav < 16.0:
                    ease = max(0.45, trav / 16.0)
                else:
                    ease = 1.0

                step = self.walk_speed * ease
                self.current_x -= step
                if self.current_x < self.target_x:
                    self.current_x = self.target_x

                self.move(int(round(self.current_x)), int(round(self.fixed_y)))
                if self.entrance_animation == "walk_3d_in":
                    self._update_depth_walk(self.start_x - self.current_x, self.current_x - self.target_x)
            else:
                self.move_timer.stop()
                self._enter_reminding_state()

        elif self.state == PetState.WALKING_OUT:
            screen = QApplication.primaryScreen().availableGeometry()
            exit_x = float(screen.right() + 15 - self.CHAR_X)
            if self.current_x < exit_x:
                trav = self.current_x - self.target_x
                # Smooth ease-in as character turns and begins walking away
                if trav < 18.0:
                    ease = max(0.45, trav / 18.0)
                else:
                    ease = 1.0

                pace = 0.60 if self.exit_animation == "sad_walk_out" else 1.0
                self.current_x += self.walk_speed * ease * pace
                self.move(int(round(self.current_x)), int(round(self.fixed_y)))
                if self.exit_animation == "walk_3d_out":
                    self._update_depth_walk(self.current_x - self.start_x, exit_x - self.current_x)
            else:
                self.move_timer.stop()
                self._finish_and_hide()

    def _enter_reminding_state(self):
        self.state = PetState.REMINDING
        # Ensure grounded at exact resting coordinates
        self.move(int(round(self.current_x)), int(round(self.fixed_y)))
        print("[Companion] Arrived! Asking you to drink water...", flush=True)
        self._play_animation("idle")
        self.bubble.set_remind_state()
        self.bubble.show()

    def _on_drank_clicked(self):
        if self.state != PetState.REMINDING:
            return

        self._last_was_snooze = False
        count = self.config.record_drink()
        self.stats_changed.emit()
        print(f"[Action] You drank water! Total today: {count}/{self.config.daily_goal} glasses", flush=True)

        # State transition to HAPPY
        self.state = PetState.HAPPY
        self._play_animation("happy")
        self.sound.play_drink()
        self.bubble.set_happy_state(count)

        # Celebratory sparkles centered around character
        cx = self.CHAR_X + self.CHAR_W // 2
        cy = self.CHAR_Y + 120
        self.particles = [Particle(cx + random.uniform(-40, 40), cy + random.uniform(-20, 20)) for _ in range(45)]
        self.particle_timer.start()

        # Leave time for the toast and its final hold.
        self.reaction_timer.start(2700)

    def _on_snooze_clicked(self):
        if self.state != PetState.REMINDING:
            return

        self._last_was_snooze = True
        print(f"[Action] Postponed! Snoozing for {self.config.snooze_minutes} minutes", flush=True)

        # State transition to SAD
        self.state = PetState.SAD
        self._play_animation("sad")
        self.sound.play_snooze()
        self.bubble.set_sad_state()

        # A short, gentle reaction avoids lingering on a negative state.
        self.reaction_timer.start(1800)

    def _on_interval_changed(self, new_interval):
        print(f"[Settings] Interval updated to {new_interval} minutes.", flush=True)

    def _on_particle_tick(self):
        self.particles = [p for p in self.particles if p.update()]
        self.update()
        if not self.particles:
            self.particle_timer.stop()

    def _start_walking_out(self):
        if self.state not in (PetState.HAPPY, PetState.SAD):
            return
        self.reaction_timer.stop()
        if self._last_was_snooze:
            self.exit_animation = "sad_walk_out"
        else:
            exit_options = ("walk_right", "moonwalk_out", "funny_walk_out", "walk_3d_out", "run_3d")
            choices = [option for option in exit_options if option != self._last_exit_animation]
            self.exit_animation = self._preview_exit or random.choice(choices)
            self._last_exit_animation = self.exit_animation
        exit_name = self.exit_animation.replace("_out", "").replace("_", " ")

        print(f"[Companion] Leaving with {exit_name}...", flush=True)
        self.bubble.hide()
        self.state = PetState.WALKING_OUT
        self.start_x = self.current_x
        self._play_animation(self.exit_animation)
        self.move_timer.start()

    def _finish_and_hide(self):
        self.hide()
        self.current_anim = None
        self.setFixedSize(self.WINDOW_W, self.WINDOW_H)
        self.animation_timer.stop()
        self.char_label.clear()

        # Schedule next reminder
        if self._last_was_snooze:
            self.reset_reminder_timer(self.config.snooze_minutes)
            self._last_was_snooze = False
        else:
            self.reset_reminder_timer(self.config.interval_minutes)

        self.state = PetState.WAITING
        self.reminder_finished.emit()

    # Dragging window support
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging = True
            self.drag_start_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.is_dragging and event.buttons() == Qt.MouseButton.LeftButton:
            new_pos = event.globalPosition().toPoint() - self.drag_start_pos
            self.move(new_pos)
            self.current_x = float(new_pos.x())
            self.fixed_y = float(new_pos.y())
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging = False
            event.accept()
