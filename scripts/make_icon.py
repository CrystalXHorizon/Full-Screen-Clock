"""Create the app icon from vector geometry at native icon resolutions."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QPainter, QColor, QPen
from PySide6.QtCore import Qt, QRectF, QPointF

app = QApplication([])
image = QImage(256, 256, QImage.Format.Format_ARGB32)
image.fill(Qt.GlobalColor.transparent)
p = QPainter(image)
p.setRenderHint(QPainter.RenderHint.Antialiasing)
p.setBrush(QColor('#191C23'))
p.setPen(QPen(QColor('#3A424F'), 3))
p.drawRoundedRect(QRectF(6, 6, 244, 244), 54, 54)
p.setBrush(Qt.BrushStyle.NoBrush)
p.setPen(QPen(QColor('#C5D5F0'), 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
p.drawEllipse(QRectF(55, 55, 146, 146))
p.drawLine(QPointF(128, 81), QPointF(128, 128))
p.drawLine(QPointF(128, 128), QPointF(162, 148))
p.end()
path = Path(__file__).resolve().parents[1]/'assets'/'moment.ico'
if not image.save(str(path), 'ICO'):
    raise RuntimeError('ICO export failed')
print(path)
