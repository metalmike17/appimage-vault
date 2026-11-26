"""Draw the PNG that AppImage tools look for (.DirIcon). Usage: python make_icon.py IN.svg OUT.png"""
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

renderer = QSvgRenderer(sys.argv[1])
image = QImage(256, 256, QImage.Format_ARGB32)
image.fill(Qt.transparent)
painter = QPainter(image)
painter.setRenderHint(QPainter.Antialiasing)
renderer.render(painter)
painter.end()
if not (renderer.isValid() and image.save(sys.argv[2], "PNG")):
    sys.exit("could not draw the icon")
