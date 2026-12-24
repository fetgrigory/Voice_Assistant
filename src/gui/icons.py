from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

STROKE = 1.9
SCALE = 3  # keeps icons sharp on HiDPI screens

# Drawn in code, so one shape can take any theme color
LINES = {
    "home": [[(3, 11), (12, 3.5), (21, 11)],
             [(5.5, 9.5), (5.5, 20.5), (18.5, 20.5), (18.5, 9.5)],
             [(10, 20.5), (10, 14.5), (14, 14.5), (14, 20.5)]],
    "chat": [[(21, 15), (20.41, 16.41), (19, 17), (7, 17), (3, 21), (3, 5), (3.59, 3.59),
              (5, 3), (19, 3), (20.41, 3.59), (21, 5), (21, 15)]],
    "terminal": [[(5, 7), (11, 12), (5, 17)], [(13, 17.5), (19, 17.5)]],
    "mic": [[(12, 19.5), (12, 22)], [(9, 22), (15, 22)]],
    "brain": [[(12, 5.5), (12, 19)], [(4.8, 12), (8, 12)], [(16, 12), (19.2, 12)]],
    "sliders": [[(4, 7), (20, 7)], [(4, 12), (20, 12)], [(4, 17), (20, 17)]],
    "grid": [],
    "send": [[(12, 19), (12, 5.5)], [(6.5, 11), (12, 5.5), (17.5, 11)]],
    "plus": [[(12, 5), (12, 19)], [(5, 12), (19, 12)]],
    "check": [[(5, 12.5), (10, 17.5), (19, 7)]],
    "document": [[(8.5, 9), (15.5, 9)], [(8.5, 13), (15.5, 13)], [(8.5, 17), (12.5, 17)]],
    "sidebar": [[(9.5, 4.8), (9.5, 19.2)]],
}

RECTS = {
    "mic": [(9, 3, 15, 14.5, 3)],
    "grid": [(x, y, x + 6.5, y + 6.5, 1.6) for x in (4, 13.5) for y in (4, 13.5)],
    "document": [(5, 3, 19, 21, 2.5)],
    "sidebar": [(3.5, 4.5, 20.5, 19.5, 3.2)],
}


def _box(x1, y1, x2, y2):
    half = STROKE / 2
    return QRectF(x1, y1, x2 - x1, y2 - y1).adjusted(half, half, -half, -half)


@lru_cache(maxsize=None)
def icon(name, color, size=20):
    if name not in LINES:
        raise ValueError(f"Unknown icon: {name}")

    pixmap = QPixmap(size * SCALE, size * SCALE)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size * SCALE / 24, size * SCALE / 24)
    painter.setPen(QPen(QColor(color), STROKE, Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))

    for points in LINES[name]:
        painter.drawPolyline([QPointF(x, y) for x, y in points])
    for *box, radius in RECTS.get(name, []):
        painter.drawRoundedRect(_box(*box), radius, radius)

    if name == "brain":
        path = QPainterPath(QPointF(12, 5.5))
        path.cubicTo(11, 2.8, 6.8, 3.2, 6.8, 6.3)
        path.cubicTo(3.8, 6.5, 2.8, 10.2, 4.8, 12)
        path.cubicTo(2.8, 14, 4, 17.8, 7, 17.8)
        path.cubicTo(7.2, 21, 11, 21.5, 12, 19)
        path.cubicTo(13, 21.5, 16.8, 21, 17, 17.8)
        path.cubicTo(20, 17.8, 21.2, 14, 19.2, 12)
        path.cubicTo(21.2, 10.2, 20.2, 6.5, 17.2, 6.3)
        path.cubicTo(17.2, 3.2, 13, 2.8, 12, 5.5)
        painter.drawPath(path)
    if name == "mic":
        painter.drawArc(_box(5.5, 7.5, 18.5, 19.5), 0, -180 * 16)
    if name == "sliders":
        painter.setBrush(QColor(color))
        painter.setPen(Qt.PenStyle.NoPen)
        for x, y in ((9, 7), (15, 12), (8, 17)):
            painter.drawEllipse(QPointF(x, y), 2.3, 2.3)

    painter.end()
    return QIcon(pixmap)