"""WaterBuddy's short toast, shared by the tray player and movie exporter."""

from math import cos, exp, pi, sin, tau
from random import Random

from PyQt6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QApplication, QWidget

from .config import get_asset_path

DURATION = 11.7


def smooth(u):
    u = min(1., max(0., u))
    return u*u*(3-2*u)


class WaterBuddyFilm:
    def __init__(self):
        self.sheet = QPixmap(get_asset_path("waterbuddy_motion.webp"))
        if self.sheet.isNull():
            raise RuntimeError("Could not load the WaterBuddy animation atlas")
        rng = Random(73)
        self.motes = [(rng.random(), rng.random(), rng.uniform(.6, 2.8)) for _ in range(65)]

    def backdrop(self, p, w, h, t):
        wash = QLinearGradient(0, 0, 0, h)
        for pos, color in ((0, "#041522"), (.58, "#123d4e"), (.83, "#205566"), (1, "#0a2634")):
            wash.setColorAt(pos, QColor(color))
        p.fillRect(QRectF(0, 0, w, h), wash)
        p.save()
        p.scale(w, h)
        glow = QRadialGradient(QPointF(.52, .63), .62)
        glow.setColorAt(0, QColor(74, 192, 195, 72))
        glow.setColorAt(1, QColor(68, 170, 182, 0))
        p.fillRect(QRectF(0, 0, 1, 1), glow)
        p.restore()
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, r in self.motes:
            p.setBrush(QColor(156, 230, 235, round(20 + 16*cos(t*.7+x*20))))
            p.drawEllipse(QPointF(x*w + 5*sin(t*.5+y*10), (y*h-t*r*1.5) % h), r, r)

    def paint(self, p, width, height, t, studio=False):
        p.save()
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        if studio:
            self.backdrop(p, width, height, t)
        unit = min(width/960, height/540, 1.4)
        step = 0.
        tilt = 0.
        z = 1.
        x = width/2
        if t < 3.25 or t >= 8.65:
            entering = t < 3.25
            u = max(0., min(1., t/3.25 if entering else (t-8.65)/(DURATION-8.65)))
            travel = 1-(1-u)**1.45 if entering else u**1.4
            distance = 1-travel if entering else travel
            # A ground point at depth d projects at 1/(1+d). Its feet move
            # toward the horizon by the same amount that its silhouette shrinks.
            z = 1/(1+.82*distance)
            span = width/2 + 175*unit
            x += (-1 if entering else 1) * span * distance*z*1.82
            beats = travel*5
            row = int(beats*4) % 4
            mix = (beats*4) % 1
            step = (1-cos(beats*tau*2))/2
            tilt = 2*sin(beats*tau)
        elif t < 3.78:
            row, mix = 4, smooth((t-3.25)/.53)
        elif t < 4.64:
            row, mix = 5, smooth((t-3.78)/.86)
        elif t < 6.8:
            row = 6
            mix = exp(-((t-5.36)/.30)**2)
            tilt = 3.5*mix
        elif t < 7.32:
            row, mix = 7, smooth((t-6.8)/.52)
        elif t < 8.27:
            row, mix = 8, (1-cos(tau*2*(t-7.32)/.95))/2
        else:
            row, mix = 9, smooth((t-8.27)/.38)

        ground = .83*height - (1-z)*.51*height
        p.translate(x, ground)
        p.scale(unit*z, unit*z)
        p.save()
        p.scale(1, .16)
        shade = QRadialGradient(QPointF(0, 0), 94 - 8*step)
        shade.setColorAt(0, QColor(3, 20, 29, round(108 - 32*step)))
        shade.setColorAt(1, QColor(3, 20, 29, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(shade)
        p.drawEllipse(QPointF(0, 0), 95, 95)
        p.restore()
        p.translate(0, -12*step)
        p.rotate(tilt)
        breath = .005*sin(t*3)
        stretch = 1+breath+.054*step-.012*(1-step)
        p.scale(1/stretch, stretch)
        tile = self.sheet.width()//8
        frame = round(mix*7)
        p.drawPixmap(QRectF(-147, -286, 294, 294), self.sheet, QRectF(frame*tile, row*tile, tile, tile))
        if 4.62 < t < 6.8:
            for delay, sx, sy in ((4.74,-88,-193), (5.32,-92,-178), (5.99,-100,-192)):
                radius = 8 * exp(-((t-delay)/.11)**2)
                if radius < .2:
                    continue
                shine = QPainterPath()
                for i in range(8):
                    length = radius if i % 2 == 0 else radius*.19
                    point = QPointF(sx+length*cos(pi*i/4), sy+length*sin(pi*i/4))
                    if i == 0:
                        shine.moveTo(point)
                    else:
                        shine.lineTo(point)
                shine.closeSubpath()
                p.fillPath(shine, QColor("#e7ffff"))
        p.restore()


class ToastWindow(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowTransparentForInput |
                         Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.film = WaterBuddyFilm()
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.advance)

    def play(self):
        self.setGeometry(QApplication.primaryScreen().availableGeometry())
        self.clock.start()
        self.show()
        self.update()
        self.timer.start(16)

    def advance(self):
        if self.clock.elapsed() >= 1000*DURATION:
            self.timer.stop()
            self.hide()
        else:
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        self.film.paint(painter, self.width(), self.height(), self.clock.elapsed()/1000)
