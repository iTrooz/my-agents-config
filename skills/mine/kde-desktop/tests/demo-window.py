"""Show a disposable GUI window that closes itself after a short placement test."""

import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QLabel

app = QApplication(sys.argv)
app.setApplicationName("other-screen-test")
label = QLabel("Other-screen launcher verification\nThis test window closes automatically.")
label.setWindowTitle("Other-screen launcher verification")
label.resize(640, 200)
label.show()
QTimer.singleShot(8000, app.quit)
sys.exit(app.exec())
