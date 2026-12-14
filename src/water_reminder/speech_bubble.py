from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, pyqtSignal, QPointF
from PyQt6.QtGui import QPainter, QColor, QPen, QPainterPath

class AppleSegmentedControl(QWidget):
    """Apple HIG Segmented Control with sliding/pill highlight."""
    valueChanged = pyqtSignal(int)

    def __init__(self, items, selected_id=60, parent=None):
        super().__init__(parent)
        self.items = items # list of (id, label)
        self.selected_id = selected_id
        self.buttons = []
        self.setFixedHeight(30)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(2)

        self.setStyleSheet("""
            QWidget {
                background-color: #E5E5EA;
                border-radius: 9px;
            }
        """)

        for item_id, label in self.items:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(24)
            btn.clicked.connect(lambda checked, i=item_id: self._on_clicked(i))
            layout.addWidget(btn)
            self.buttons.append((item_id, btn))

        self._update_styles()

    def _on_clicked(self, item_id):
        self.selected_id = item_id
        self._update_styles()
        self.valueChanged.emit(item_id)

    def _update_styles(self):
        for item_id, btn in self.buttons:
            is_active = (item_id == self.selected_id)
            btn.setChecked(is_active)
            if is_active:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #FFFFFF;
                        color: #1D1D1F;
                        border-radius: 7px;
                        font-size: 11px;
                        font-weight: 600;
                        border: 0.5px solid rgba(0, 0, 0, 0.04);
                        padding: 0 10px;
                    }
                """)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        color: #636366;
                        border-radius: 7px;
                        font-size: 11px;
                        font-weight: 500;
                        border: none;
                        padding: 0 10px;
                    }
                    QPushButton:hover {
                        color: #1D1D1F;
                    }
                """)

class TalkTail(QWidget):
    """Clean pointer tail on independent paint device."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(14, 24)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        path = QPainterPath()
        path.moveTo(0, 2)
        path.lineTo(12, 12)
        path.lineTo(0, 22)
        path.closeSubpath()

        # Fill matching card
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 248))
        painter.drawPath(path)

        # Subtle border outline
        painter.setPen(QPen(QColor(0, 0, 0, 22), 1))
        painter.drawLine(QPointF(0, 2), QPointF(12, 12))
        painter.drawLine(QPointF(12, 12), QPointF(0, 22))

class SpeechBubble(QWidget):
    drank_clicked = pyqtSignal()
    snooze_clicked = pyqtSignal()
    interval_changed = pyqtSignal(int)

    BUBBLE_W = 280
    BUBBLE_H = 240
    CARD_W = 264
    CARD_H = 224

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(self.BUBBLE_W, self.BUBBLE_H)

        # Main Card Container
        self.container = QWidget(self)
        self.container.setGeometry(0, 4, self.CARD_W, self.CARD_H)
        self.container.setObjectName("appleCard")
        self.container.setStyleSheet("""
            QWidget#appleCard {
                background-color: rgba(255, 255, 255, 0.96);
                border: 1px solid rgba(0, 0, 0, 0.08);
                border-radius: 20px;
            }
            QLabel#titleLabel {
                color: #007AFF;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.4px;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', sans-serif;
            }
            QLabel#badgeLabel {
                color: #8E8E93;
                font-size: 11px;
                font-weight: 600;
                background-color: #F2F2F7;
                border-radius: 6px;
                padding: 2px 7px;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', sans-serif;
            }
            QLabel#msgLabel {
                color: #1D1D1F;
                font-size: 13px;
                font-weight: 500;
                line-height: 1.35;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', sans-serif;
            }
            QPushButton#drinkBtn {
                background-color: #34C759;
                color: #FFFFFF;
                border-radius: 10px;
                padding: 7px 12px;
                font-size: 12px;
                font-weight: 600;
                border: none;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', sans-serif;
            }
            QPushButton#drinkBtn:hover {
                background-color: #30B752;
            }
            QPushButton#drinkBtn:pressed {
                background-color: #289A45;
            }
            QPushButton#snoozeBtn {
                background-color: rgba(142, 142, 147, 0.12);
                color: #3C3C43;
                border-radius: 10px;
                padding: 7px 10px;
                font-size: 12px;
                font-weight: 600;
                border: none;
                font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', sans-serif;
            }
            QPushButton#snoozeBtn:hover {
                background-color: rgba(142, 142, 147, 0.22);
                color: #1D1D1F;
            }
            QPushButton#snoozeBtn:pressed {
                background-color: rgba(142, 142, 147, 0.30);
            }
        """)

        # Soft, diffused Apple HIG shadow on container only
        shadow = QGraphicsDropShadowEffect(self.container)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 4)
        self.container.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        # Header: SF Category Title & Pill Badge
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        self.title_label = QLabel("HYDRATION BREAK")
        self.title_label.setObjectName("titleLabel")
        header_layout.addWidget(self.title_label)

        header_layout.addStretch()

        self.badge_label = QLabel("0/8 💧")
        self.badge_label.setObjectName("badgeLabel")
        header_layout.addWidget(self.badge_label)
        layout.addLayout(header_layout)

        # Body Message
        self.msg_label = QLabel("Hey! 💧\nIt's time to drink some water!")
        self.msg_label.setObjectName("msgLabel")
        self.msg_label.setWordWrap(True)
        layout.addWidget(self.msg_label)

        # Apple Segmented Control for interval selection
        self.interval_container = QWidget()
        int_layout = QVBoxLayout(self.interval_container)
        int_layout.setContentsMargins(0, 2, 0, 2)
        int_layout.setSpacing(4)

        int_header = QLabel("REMIND EVERY")
        int_header.setStyleSheet("color: #8E8E93; font-size: 10px; font-weight: 600; letter-spacing: 0.3px;")
        int_layout.addWidget(int_header)

        self.segmented = AppleSegmentedControl(
            [(30, "30m"), (60, "1 hr"), (90, "90m")],
            selected_id=self.config.interval_minutes,
            parent=self.interval_container
        )
        self.segmented.valueChanged.connect(self._on_interval_selected)
        int_layout.addWidget(self.segmented)
        layout.addWidget(self.interval_container)

        # Action Buttons
        self.btn_container = QWidget()
        btn_layout = QHBoxLayout(self.btn_container)
        btn_layout.setContentsMargins(0, 4, 0, 0)
        btn_layout.setSpacing(8)

        self.drink_btn = QPushButton("I'll drink now")
        self.drink_btn.setObjectName("drinkBtn")
        self.drink_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.drink_btn.clicked.connect(self.drank_clicked.emit)
        btn_layout.addWidget(self.drink_btn)

        self.snooze_btn = QPushButton("Drink later")
        self.snooze_btn.setObjectName("snoozeBtn")
        self.snooze_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.snooze_btn.clicked.connect(self.snooze_clicked.emit)
        btn_layout.addWidget(self.snooze_btn)

        layout.addWidget(self.btn_container)

        # Talk pointer as separate clean child widget
        self.tail = TalkTail(self)
        self.tail.move(self.CARD_W - 1, 95)
        self.tail.raise_()

    def _on_interval_selected(self, interval_id):
        self.config.interval_minutes = interval_id
        self.interval_changed.emit(interval_id)

    def update_badge(self):
        count = self.config.get_today_count()
        goal = self.config.daily_goal
        self.badge_label.setText(f"{count}/{goal} 💧")

    def set_remind_state(self):
        self.update_badge()
        self.title_label.setText("HYDRATION BREAK")
        self.title_label.setStyleSheet("color: #007AFF; font-size: 11px; font-weight: 700; letter-spacing: 0.5px;")
        self.msg_label.setText("Hey! 💧\nIt's time to drink some water!")
        self.interval_container.show()
        self.btn_container.show()
        self.drink_btn.setEnabled(True)
        self.snooze_btn.setEnabled(True)
        self.show()
        self.update()

    def set_happy_state(self, current_count):
        goal = self.config.daily_goal
        self.badge_label.setText(f"{current_count}/{goal} 💧")
        self.title_label.setText("WELL DONE")
        self.title_label.setStyleSheet("color: #34C759; font-size: 11px; font-weight: 700; letter-spacing: 0.5px;")
        self.msg_label.setText(
            f"Yay! You drank water! 🎉\n"
            f"Keep taking care of yourself!\n"
            f"Today: {current_count} of {goal} glasses completed."
        )
        self.interval_container.hide()
        self.btn_container.hide()
        self.update()

    def set_sad_state(self):
        snooze_m = self.config.snooze_minutes
        self.title_label.setText("POSTPONED")
        self.title_label.setStyleSheet("color: #FF9500; font-size: 11px; font-weight: 700; letter-spacing: 0.5px;")
        self.msg_label.setText(
            f"Aww, okay! 🥺\n"
            f"I'll come back to check on you in {snooze_m} minutes."
        )
        self.interval_container.hide()
        self.btn_container.hide()
        self.update()
