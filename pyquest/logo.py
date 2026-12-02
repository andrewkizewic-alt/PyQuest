"""The PyQuest snake: drawn here once, used for the logo and the app icon."""

from __future__ import annotations

import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap

from .theme import C

DARK = "#0f3d36"      # outline
BODY_TOP, BODY_BOTTOM = "#7ee8c0", "#2fae92"
SPOTS = "#1d8574"


def draw_snake(p: QPainter, box: QRectF) -> None:
    """Draw the snake to fill ``box``. Its own drawing space is 100 by 100."""
    p.save()
    p.translate(box.topLeft())
    p.scale(box.width() / 100, box.height() / 100)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    body = QPainterPath(QPointF(13, 73))
    body.cubicTo(QPointF(22, 94), QPointF(80, 96), QPointF(80, 75))
    body.cubicTo(QPointF(80, 56), QPointF(21, 66), QPointF(21, 43))
    body.cubicTo(QPointF(21, 22), QPointF(45, 20), QPointF(60, 24))
    shade = QLinearGradient(0, 10, 0, 92)
    shade.setColorAt(0, QColor(BODY_TOP))
    shade.setColorAt(1, QColor(BODY_BOTTOM))

    def stroke(brush, width):
        p.setPen(QPen(brush, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                      Qt.PenJoinStyle.RoundJoin))
        p.drawPath(body)

    # tongue, behind the head
    tongue = QPainterPath(QPointF(80, 33))
    tongue.lineTo(QPointF(90, 37))
    tongue.lineTo(QPointF(96, 35))
    tongue.moveTo(QPointF(90, 37))
    tongue.lineTo(QPointF(94, 43))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(C.RED), 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                  Qt.PenJoinStyle.RoundJoin))
    p.drawPath(tongue)

    stroke(QColor(DARK), 20)
    stroke(shade, 15)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(SPOTS))
    for t in (0.14, 0.27, 0.40, 0.53, 0.66, 0.79):
        p.drawEllipse(body.pointAtPercent(t), 3.0, 3.0)

    # head
    p.save()
    p.translate(66, 27)
    p.rotate(18)
    p.setPen(QPen(QColor(DARK), 2.5))
    p.setBrush(shade)
    p.drawEllipse(QPointF(0, 0), 18, 13.5)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("white"))
    p.drawEllipse(QPointF(4, -4), 5.2, 5.2)
    p.setBrush(QColor("#11131f"))
    p.drawEllipse(QPointF(5.4, -3.6), 2.9, 2.9)
    p.restore()
    p.restore()


def snake_pixmap(size: int, ratio: float = 1.0) -> QPixmap:
    """The snake on its own, for the logo in the app."""
    pm = QPixmap(round(size * ratio), round(size * ratio))
    pm.setDevicePixelRatio(ratio)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    draw_snake(p, QRectF(0, 0, size, size))
    p.end()
    return pm


def icon_pixmap(size: int, margin: float = 0.03) -> QPixmap:
    """The snake on a dark rounded square, for the app icon."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    side = size * (1 - 2 * margin)
    square = QRectF(size * margin, size * margin, side, side)
    back = QLinearGradient(square.topLeft(), square.bottomRight())
    back.setColorAt(0, QColor("#33406e"))
    back.setColorAt(1, QColor(C.BG))
    path = QPainterPath()
    path.addRoundedRect(square, side * 0.22, side * 0.22)
    p.fillPath(path, back)
    if size >= 48:
        p.setPen(QPen(QColor(C.ACCENT), side * 0.018))
        p.drawPath(path)
    inset = side * 0.14
    draw_snake(p, square.adjusted(inset, inset, -inset, -inset))
    p.end()
    return pm


def _png(pm: QPixmap) -> bytes:
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    pm.save(buffer, "PNG")
    return bytes(data.data())


def save_ico(path: Path) -> None:
    """A Windows icon with every size Windows uses."""
    sizes = (16, 24, 32, 48, 64, 128, 256)
    pictures = [_png(icon_pixmap(s)) for s in sizes]
    out = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    for size, png in zip(sizes, pictures):
        edge = 0 if size == 256 else size      # 0 means 256 in this file type
        out += struct.pack("<BBBBHHII", edge, edge, 0, 0, 1, 32, len(png), offset)
        offset += len(png)
    path.write_bytes(out + b"".join(pictures))


def save_icns(path: Path) -> None:
    """A Mac icon. Macs expect some empty space around the square."""
    kinds = ((b"icp4", 16), (b"icp5", 32), (b"icp6", 64), (b"ic07", 128), (b"ic08", 256),
             (b"ic09", 512), (b"ic10", 1024))
    body = b""
    for code, size in kinds:
        png = _png(icon_pixmap(size, margin=0.09))
        body += code + struct.pack(">I", len(png) + 8) + png
    path.write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)
