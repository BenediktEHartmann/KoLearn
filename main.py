"""Start the KoLearn desktop application."""

import sys

from PyQt6.QtWidgets import QApplication

from kolearn.window import VocabApp


def main():
    app = QApplication(sys.argv)
    window = VocabApp()
    window.show()
    app.aboutToQuit.connect(window.conn.close)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
