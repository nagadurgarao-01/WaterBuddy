from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient

from .run_motion import project_ground, sample_run


class RunScene:
    """Paint a directional running sprite and its ground plane on the overlay."""

    def __init__(self, frames):
        self.frames = frames
        self.floor = QPainterPath()
        def segment(a, b):
            self.floor.moveTo(*project_ground(*a)[:2])
            self.floor.lineTo(*project_ground(*b)[:2])

        for x in range(-320, 321, 160):
            segment((x, 0), (x, 480))
        for z in range(0, 481, 120):
            segment((-320, z), (320, z))

    def draw(self, painter, foot, progress, departing):
        pose = sample_run(progress, departing)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.translate(foot)

        # Fixed floor lines provide a depth reference on both light and dark desktops.
        fade = min(1.0, progress * 8, (1 - progress) * 8)
        painter.setOpacity(fade)
        painter.setPen(QPen(QColor(22, 66, 66, 65), 1.8))
        painter.drawPath(self.floor)
        painter.setPen(QPen(QColor(200, 249, 237, 120), 0.8))
        painter.drawPath(self.floor)

        distance_fade = 1 - progress if departing else progress
        painter.setOpacity(min(1.0, 10 * distance_fade))
        painter.translate(pose.x, pose.y)
        painter.scale(pose.scale, pose.scale)
        painter.save()
        painter.scale(1, 0.17)
        shadow = QRadialGradient(QPointF(0, 0), 44)
        shadow.setColorAt(0, QColor(16, 31, 41, 98))
        shadow.setColorAt(1, QColor(16, 31, 41, 0))
        painter.setBrush(shadow)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(0, 0), 44, 44)
        painter.restore()

        painter.rotate(pose.bank_degrees)
        sprite = self.frames[pose.view][pose.frame]
        painter.drawPixmap(QRectF(-sprite.width()/2, -sprite.height()+5, sprite.width(), sprite.height()),
                           sprite, QRectF(sprite.rect()))
        painter.restore()
