"""Friendly PC checkup illustration drawn at the device's pixel density."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget


class CheckupArt(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(155, 125)
        self.setAccessibleName("Illustration of a smiling computer in a garden")

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        scale = min(self.width() / 300, self.height() / 200)
        p.translate((self.width() - 300 * scale) / 2, (self.height() - 200 * scale) / 2)
        p.scale(scale, scale)
        ink = QColor("#20484b")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#ffe39b"))
        p.drawEllipse(QRectF(201, 18, 48, 48))
        p.setBrush(QColor("#91cdb9"))
        p.drawEllipse(QRectF(19, 149, 262, 31))
        p.setBrush(QColor("#387966"))
        for x, y, angle in [(41, 136, -35), (46, 123, 21), (248, 133, -30), (255, 119, 30)]:
            p.save()
            p.translate(x, y)
            p.rotate(angle)
            p.drawEllipse(QRectF(-7, -17, 14, 34))
            p.restore()
        p.setPen(QPen(ink, 3.5))
        p.setBrush(QColor("#ead9ab"))
        p.drawRoundedRect(QRectF(76, 55, 150, 106), 15, 15)
        p.setBrush(QColor("#fff3d3"))
        p.drawRoundedRect(QRectF(69, 49, 150, 106), 15, 15)
        p.setBrush(QColor("#aedac9"))
        p.drawRoundedRect(QRectF(80, 60, 128, 76), 9, 9)
        p.setBrush(ink)
        for x in (119, 163):
            p.drawEllipse(QRectF(x, 85, 6, 8))
        smile = QPainterPath(QPointF(136, 99))
        smile.quadTo(145, 110, 154, 99)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(smile)
        p.drawLine(143, 156, 143, 165)
        p.drawLine(124, 166, 163, 166)
        p.drawLine(86, 145, 102, 145)
        p.setBrush(QColor("#ffbe87"))
        p.drawEllipse(QRectF(192, 141, 7, 7))
        p.end()
