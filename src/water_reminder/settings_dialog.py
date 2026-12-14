from PyQt6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QSpinBox, QPushButton, QProgressBar,
    QComboBox, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve, pyqtProperty, QRectF
from PyQt6.QtGui import QPainter, QColor, QFont, QPen, QBrush, QLinearGradient

class AppleSwitch(QWidget):
    """Authentic Apple UISwitch / macOS Toggle Switch."""
    toggled = pyqtSignal(bool)

    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self.setFixedSize(48, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._checked = checked
        self._thumb_position = 1.0 if checked else 0.0

        self._anim = QPropertyAnimation(self, b"thumb_position", self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)

    def get_thumb_position(self):
        return self._thumb_position

    def set_thumb_position(self, pos):
        self._thumb_position = pos
        self.update()

    thumb_position = pyqtProperty(float, get_thumb_position, set_thumb_position)

    def isChecked(self):
        return self._checked

    def setChecked(self, checked):
        if self._checked != checked:
            self._checked = checked
            self._anim.stop()
            self._anim.setEndValue(1.0 if checked else 0.0)
            self._anim.start()
            self.toggled.emit(self._checked)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked)
            event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = float(self.width())
        h = float(self.height())
        radius = h / 2.0

        # Background track color transition: #E9E9EA -> #34C759 (Apple Green)
        r = int(233 + (52 - 233) * self._thumb_position)
        g = int(233 + (199 - 233) * self._thumb_position)
        b = int(234 + (89 - 234) * self._thumb_position)
        track_color = QColor(r, g, b)

        # Draw rounded pill track
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(track_color))
        painter.drawRoundedRect(QRectF(0.0, 0.0, w, h), radius, radius)

        # Subtle track inner border when off
        if self._thumb_position < 0.99:
            border_alpha = int(40 * (1.0 - self._thumb_position))
            painter.setPen(QPen(QColor(0, 0, 0, border_alpha), 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0), radius, radius)

        # White thumb knob with shadow
        thumb_diameter = h - 4.0
        thumb_min_x = 2.0
        thumb_max_x = w - thumb_diameter - 2.0
        thumb_x = thumb_min_x + (thumb_max_x - thumb_min_x) * self._thumb_position
        thumb_y = 2.0

        # Knob shadow
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 35))
        painter.drawEllipse(QRectF(thumb_x, thumb_y + 1.0, thumb_diameter, thumb_diameter))

        # Knob body
        painter.setBrush(QColor(255, 255, 255))
        painter.drawEllipse(QRectF(thumb_x, thumb_y, thumb_diameter, thumb_diameter))


class AppleSegmentedBar(QWidget):
    """Top navigation segmented bar."""
    tabChanged = pyqtSignal(int)

    def __init__(self, labels, current_idx=0, parent=None):
        super().__init__(parent)
        self.labels = labels
        self.current_idx = current_idx
        self.buttons = []
        self.setFixedHeight(34)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        self.setStyleSheet("""
            QWidget {
                background-color: #E5E5EA;
                border-radius: 10px;
            }
        """)

        for i, text in enumerate(self.labels):
            btn = QPushButton(text)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(26)
            btn.clicked.connect(lambda checked, idx=i: self._on_clicked(idx))
            layout.addWidget(btn)
            self.buttons.append(btn)

        self._update_styles()

    def _on_clicked(self, idx):
        self.current_idx = idx
        self._update_styles()
        self.tabChanged.emit(idx)

    def _update_styles(self):
        for i, btn in enumerate(self.buttons):
            active = (i == self.current_idx)
            if active:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #FFFFFF;
                        color: #1D1D1F;
                        border-radius: 8px;
                        font-weight: 600;
                        font-size: 12px;
                        border: 0.5px solid rgba(0, 0, 0, 0.04);
                        font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', sans-serif;
                    }
                """)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        color: #636366;
                        border-radius: 8px;
                        font-weight: 500;
                        font-size: 12px;
                        border: none;
                        font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', sans-serif;
                    }
                    QPushButton:hover {
                        color: #1D1D1F;
                    }
                """)


class AppleStatsChart(QWidget):
    """Apple Health style vertical pill bar chart."""
    def __init__(self, history, goal, parent=None):
        super().__init__(parent)
        self.history = history
        self.goal = goal
        self.setFixedHeight(150)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        n = max(1, len(self.history))
        col_w = 28
        total_bars_w = n * col_w
        gap = (w - total_bars_w) // (n + 1)
        max_val = max(self.goal, max((item["count"] for item in self.history), default=1))

        chart_bottom = h - 28
        chart_top = 22

        for i, item in enumerate(self.history):
            x = gap + i * (col_w + gap)
            count = item["count"]
            bar_h = int((count / max_val) * (chart_bottom - chart_top)) if max_val > 0 else 0
            y = chart_bottom - bar_h

            # Background pill track (Apple Health style)
            painter.setBrush(QColor(235, 235, 240))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(x, chart_top, col_w, chart_bottom - chart_top, 14, 14)

            # Active filled bar with Apple Blue/Cyan gradient
            if bar_h > 0:
                grad = QLinearGradient(x, y, x, chart_bottom)
                if count >= self.goal:
                    # Apple Green celebration
                    grad.setColorAt(0, QColor("#30D158"))
                    grad.setColorAt(1, QColor("#34C759"))
                else:
                    # Apple Cyan to Blue
                    grad.setColorAt(0, QColor("#32ADE6"))
                    grad.setColorAt(1, QColor("#007AFF"))
                
                painter.setBrush(QBrush(grad))
                painter.drawRoundedRect(x, y, col_w, bar_h, 14, 14)

            # Value label above
            if count > 0:
                painter.setPen(QColor("#1D1D1F"))
                painter.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
                painter.drawText(x - 6, y - 18, col_w + 12, 16, Qt.AlignmentFlag.AlignCenter, str(count))

            # Weekday label below
            painter.setPen(QColor("#8E8E93"))
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Medium))
            painter.drawText(x - 6, chart_bottom + 6, col_w + 12, 16, Qt.AlignmentFlag.AlignCenter, item["label"])


class SettingsDialog(QDialog):
    test_reminder_requested = pyqtSignal()
    settings_saved = pyqtSignal()

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Pixel Water Buddy")
        self.setFixedSize(480, 560)
        self.setStyleSheet("""
            QDialog {
                background-color: #F2F2F7;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', sans-serif;
            }
            QFrame.appleCard {
                background-color: #FFFFFF;
                border: 0.5px solid rgba(0, 0, 0, 0.08);
                border-radius: 12px;
            }
            QLabel.sectionHeader {
                color: #6D6D72;
                font-size: 11px;
                font-weight: 600;
                letter-spacing: 0.5px;
                padding-left: 6px;
            }
            QLabel.rowLabel {
                color: #1D1D1F;
                font-size: 13px;
                font-weight: 500;
            }
            QLabel.rowDesc {
                color: #8E8E93;
                font-size: 11px;
            }
            QSpinBox, QComboBox {
                background-color: #F2F2F7;
                color: #1D1D1F;
                border: none;
                border-radius: 8px;
                padding: 5px 10px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton.primaryBtn {
                background-color: #007AFF;
                color: #FFFFFF;
                font-weight: 600;
                font-size: 13px;
                padding: 9px 18px;
                border-radius: 10px;
                border: none;
            }
            QPushButton.primaryBtn:hover {
                background-color: #0062CC;
            }
            QPushButton.secondaryBtn {
                background-color: rgba(142, 142, 147, 0.12);
                color: #007AFF;
                font-weight: 600;
                font-size: 13px;
                padding: 9px 16px;
                border-radius: 10px;
                border: none;
            }
            QPushButton.secondaryBtn:hover {
                background-color: rgba(142, 142, 147, 0.20);
            }
            QFrame.divider {
                background-color: #E5E5EA;
                max-height: 1px;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 16, 20, 18)
        main_layout.setSpacing(12)

        # Top Segmented Navigation
        self.nav_bar = AppleSegmentedBar(["General", "Hydration Habits"], current_idx=0)
        self.nav_bar.tabChanged.connect(self._on_tab_changed)
        main_layout.addWidget(self.nav_bar)

        # Container for pages
        self.page_prefs = QWidget()
        self._build_preferences_page(self.page_prefs)
        main_layout.addWidget(self.page_prefs)

        self.page_stats = QWidget()
        self._build_stats_page(self.page_stats)
        self.page_stats.hide()
        main_layout.addWidget(self.page_stats)

        main_layout.addStretch()

        # Bottom Actions
        bottom_layout = QHBoxLayout()
        self.test_btn = QPushButton("🎬 Test Reminder")
        self.test_btn.setProperty("class", "secondaryBtn")
        self.test_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.test_btn.clicked.connect(self._on_test_reminder)
        bottom_layout.addWidget(self.test_btn)

        bottom_layout.addStretch()

        self.save_btn = QPushButton("Done")
        self.save_btn.setProperty("class", "primaryBtn")
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.clicked.connect(self._on_save)
        bottom_layout.addWidget(self.save_btn)

        main_layout.addLayout(bottom_layout)

    def _on_tab_changed(self, idx):
        if idx == 0:
            self.page_stats.hide()
            self.page_prefs.show()
        else:
            self.page_prefs.hide()
            self.page_stats.show()

    def _build_preferences_page(self, container):
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(14)

        # Section 1: SCHEDULE
        sec1_lbl = QLabel("SCHEDULE")
        sec1_lbl.setProperty("class", "sectionHeader")
        layout.addWidget(sec1_lbl)

        card1 = QFrame()
        card1.setProperty("class", "appleCard")
        c1_layout = QVBoxLayout(card1)
        c1_layout.setContentsMargins(16, 8, 16, 8)
        c1_layout.setSpacing(8)

        # Row 1: Reminder Interval
        r1 = QHBoxLayout()
        r1_lbl = QLabel("Reminder Interval")
        r1_lbl.setProperty("class", "rowLabel")
        r1.addWidget(r1_lbl)
        r1.addStretch()
        self.spin_interval = QSpinBox()
        self.spin_interval.setRange(1, 240)
        self.spin_interval.setSuffix(" min")
        self.spin_interval.setValue(self.config.interval_minutes)
        r1.addWidget(self.spin_interval)
        c1_layout.addLayout(r1)

        c1_layout.addWidget(self._make_divider())

        # Row 2: Snooze Duration
        r2 = QHBoxLayout()
        r2_lbl = QLabel("Snooze Duration ('Drink Later')")
        r2_lbl.setProperty("class", "rowLabel")
        r2.addWidget(r2_lbl)
        r2.addStretch()
        self.spin_snooze = QSpinBox()
        self.spin_snooze.setRange(1, 60)
        self.spin_snooze.setSuffix(" min")
        self.spin_snooze.setValue(self.config.snooze_minutes)
        r2.addWidget(self.spin_snooze)
        c1_layout.addLayout(r2)

        c1_layout.addWidget(self._make_divider())

        # Row 3: Daily Target
        r3 = QHBoxLayout()
        r3_lbl = QLabel("Daily Target")
        r3_lbl.setProperty("class", "rowLabel")
        r3.addWidget(r3_lbl)
        r3.addStretch()
        self.spin_goal = QSpinBox()
        self.spin_goal.setRange(1, 30)
        self.spin_goal.setSuffix(" glasses")
        self.spin_goal.setValue(self.config.daily_goal)
        r3.addWidget(self.spin_goal)
        c1_layout.addLayout(r3)

        layout.addWidget(card1)

        # Section 2: COMPANION & SOUND
        sec2_lbl = QLabel("COMPANION & SOUND")
        sec2_lbl.setProperty("class", "sectionHeader")
        layout.addWidget(sec2_lbl)

        card2 = QFrame()
        card2.setProperty("class", "appleCard")
        c2_layout = QVBoxLayout(card2)
        c2_layout.setContentsMargins(16, 8, 16, 8)
        c2_layout.setSpacing(8)

        # Row: Walking Pace
        rw_pace = QHBoxLayout()
        rw_lbl = QLabel("Walking Pace")
        rw_lbl.setProperty("class", "rowLabel")
        rw_pace.addWidget(rw_lbl)
        rw_pace.addStretch()

        self.combo_speed = QComboBox()
        self.combo_speed.addItem("Natural (2.0 px)", 2.0)
        self.combo_speed.addItem("Brisk (2.5 px)", 2.5)
        self.combo_speed.addItem("Fast (3.8 px)", 3.8)
        cur_speed = self.config.walk_speed
        if cur_speed <= 2.0:
            self.combo_speed.setCurrentIndex(0)
        elif cur_speed <= 3.0:
            self.combo_speed.setCurrentIndex(1)
        else:
            self.combo_speed.setCurrentIndex(2)
        rw_pace.addWidget(self.combo_speed)
        c2_layout.addLayout(rw_pace)

        c2_layout.addWidget(self._make_divider())

        # Row: Sound Effects with Apple Switch
        rw_sound = QHBoxLayout()
        sound_text_box = QVBoxLayout()
        sound_text_box.setSpacing(1)
        s_title = QLabel("Sound Effects")
        s_title.setProperty("class", "rowLabel")
        s_desc = QLabel("Play chimes on arrival and drink confirmation")
        s_desc.setProperty("class", "rowDesc")
        sound_text_box.addWidget(s_title)
        sound_text_box.addWidget(s_desc)
        rw_sound.addLayout(sound_text_box)
        rw_sound.addStretch()

        self.switch_sound = AppleSwitch(checked=self.config.sound_enabled)
        rw_sound.addWidget(self.switch_sound)
        c2_layout.addLayout(rw_sound)

        c2_layout.addWidget(self._make_divider())

        # Row: Launch on Windows Startup with Apple Switch
        rw_boot = QHBoxLayout()
        boot_text_box = QVBoxLayout()
        boot_text_box.setSpacing(1)
        b_title = QLabel("Start at Login")
        b_title.setProperty("class", "rowLabel")
        b_desc = QLabel("Launch Pixel Water Buddy automatically")
        b_desc.setProperty("class", "rowDesc")
        boot_text_box.addWidget(b_title)
        boot_text_box.addWidget(b_desc)
        rw_boot.addLayout(boot_text_box)
        rw_boot.addStretch()

        self.switch_startup = AppleSwitch(checked=self.config.launch_at_startup)
        rw_boot.addWidget(self.switch_startup)
        c2_layout.addLayout(rw_boot)

        layout.addWidget(card2)

    def _build_stats_page(self, container):
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(14)

        sec_today = QLabel("TODAY'S ACTIVITY")
        sec_today.setProperty("class", "sectionHeader")
        layout.addWidget(sec_today)

        card_today = QFrame()
        card_today.setProperty("class", "appleCard")
        t_layout = QVBoxLayout(card_today)
        t_layout.setContentsMargins(18, 16, 18, 16)
        t_layout.setSpacing(12)

        today_count = self.config.get_today_count()
        goal = self.config.daily_goal
        streak = self.config.stats.get("streak", 0)

        # Big Apple Health stats header
        header_row = QHBoxLayout()
        count_box = QVBoxLayout()
        count_box.setSpacing(2)

        glasses_num = QLabel(f"{today_count}")
        glasses_num.setStyleSheet("font-size: 32px; font-weight: 700; color: #007AFF;")
        glasses_sub = QLabel(f"of {goal} glasses target")
        glasses_sub.setStyleSheet("font-size: 12px; color: #8E8E93; font-weight: 500;")
        count_box.addWidget(glasses_num)
        count_box.addWidget(glasses_sub)
        header_row.addLayout(count_box)

        header_row.addStretch()

        streak_pill = QLabel(f"🔥 {streak} Day Streak")
        streak_pill.setStyleSheet("""
            background-color: #FFF2E8;
            color: #FF9500;
            border-radius: 12px;
            padding: 6px 12px;
            font-weight: 600;
            font-size: 12px;
        """)
        header_row.addWidget(streak_pill)
        t_layout.addLayout(header_row)

        # Modern Apple pill progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, goal)
        self.progress_bar.setValue(min(today_count, goal))
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #E5E5EA;
                border-radius: 4px;
                border: none;
            }
            QProgressBar::chunk {
                background-color: #007AFF;
                border-radius: 4px;
            }
        """)
        t_layout.addWidget(self.progress_bar)

        # Quick Log button
        log_btn = QPushButton("💧 Log a Glass (+1)")
        log_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        log_btn.setStyleSheet("""
            background-color: #F2F2F7;
            color: #007AFF;
            font-weight: 600;
            font-size: 12px;
            border-radius: 8px;
            padding: 7px;
            border: none;
        """)
        log_btn.clicked.connect(self._on_quick_drink)
        t_layout.addWidget(log_btn)

        layout.addWidget(card_today)

        # Section: 7 Days
        sec_hist = QLabel("PAST 7 DAYS")
        sec_hist.setProperty("class", "sectionHeader")
        layout.addWidget(sec_hist)

        card_hist = QFrame()
        card_hist.setProperty("class", "appleCard")
        h_layout = QVBoxLayout(card_hist)
        h_layout.setContentsMargins(14, 14, 14, 10)
        history = self.config.get_recent_history(7)
        self.chart = AppleStatsChart(history, goal)
        h_layout.addWidget(self.chart)
        layout.addWidget(card_hist)

    def _make_divider(self):
        divider = QFrame()
        divider.setProperty("class", "divider")
        divider.setFrameShape(QFrame.Shape.HLine)
        return divider

    def _on_quick_drink(self):
        new_count = self.config.record_drink()
        self.progress_bar.setValue(min(new_count, self.config.daily_goal))
        self.settings_saved.emit()
        self.accept()

    def _on_save(self):
        self.config.interval_minutes = self.spin_interval.value()
        self.config.snooze_minutes = self.spin_snooze.value()
        self.config.daily_goal = self.spin_goal.value()
        self.config.walk_speed = self.combo_speed.currentData()
        self.config.sound_enabled = self.switch_sound.isChecked()
        self.config.launch_at_startup = self.switch_startup.isChecked()
        self.config.save()
        self.settings_saved.emit()
        self.accept()

    def _on_test_reminder(self):
        self._on_save()
        self.test_reminder_requested.emit()
