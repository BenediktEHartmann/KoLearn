"""Application paths, quiz settings, and visual theme definitions."""

import os
import sys
from string import Template

from PyQt6.QtWidgets import QMessageBox

BASE_PATH = (
    os.path.dirname(sys.executable)
    if getattr(sys, "frozen", False)
    else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
DATA_DIR = os.path.join(BASE_PATH, "data")
DB_PATH = os.path.join(DATA_DIR, "vocab.db")

INSERT_SQL = "INSERT INTO vocabulary (word, translation, tag) VALUES (?, ?, ?)"
YES_NO = QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
YES = QMessageBox.StandardButton.Yes
GOOD, BAD = "#28a745", "#dc3545"
HEADING_QSS = "font-size: 16px; font-weight: bold;"
INPUT_PAD = "padding: 5px 10px; "
SEPARATORS = (",", "\t", " - ", " – ", "-")

# Index = quiz mode: 0 = 4-Words, 1 = Reverse 4-Words, 2 = Free Text
QUIZ_MODES = ("4-Words", "Reverse 4-Words", "Free Text")
REVERSE, FREE_TEXT = 1, 2

_KEYS = "bg fg border input accent hover table grid header corner panel".split()
THEMES = {
    False: dict(zip(_KEYS, "#f8f9fa #212529 #ced4da #ffffff #0071e3 #0077ed"
                           " #ffffff #dee2e6 #e9ecef #6c757d #f8f9fa".split())),
    True: dict(zip(_KEYS, "#1e1e1e #d4d4d4 #3f3f3f #2d2d2d #007acc #0098ff"
                          " #252526 #3f3f3f #2d2d2d #888888 #252526".split())),
}

APP_QSS = Template("""
  QWidget { background-color: $bg; color: $fg; font-family: -apple-system,
    BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
  QGroupBox { border: 1px solid $border; border-radius: 6px; margin-top: 10px;
    padding-top: 10px; font-weight: bold; }
  QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 3px; }
  QLineEdit, QComboBox, QTextEdit { background-color: $input; color: $fg;
    border: 1px solid $border; padding: 8px 12px; border-radius: 6px; }
  QLineEdit:focus, QComboBox:focus, QTextEdit:focus { border: 1px solid $accent; }
  QPushButton { background-color: $accent; color: white; border: none;
    padding: 8px 18px; border-radius: 6px; font-weight: bold; font-size: 14px; }
  QPushButton:hover { background-color: $hover; }
  QPushButton#MenuButton { font-size: 16px; font-weight: bold;
    text-align: center; padding: 0px; }
  QTableWidget { background-color: $table; color: $fg; gridline-color: $grid;
    border: 1px solid $border; border-radius: 6px; }
  QHeaderView::section { background-color: $header; color: $fg; padding: 8px;
    border: 1px solid $border; font-weight: bold; }
  QTableCornerButton::section { background-color: $header;
    border: 1px solid $border; qproperty-text: "◢"; color: $corner; }
""")

MENU_BTN_QSS = Template("""
  QPushButton { background-color: $input; color: $fg; padding: 10px 22px;
    border-radius: 10px; border: 1px solid $border; font-weight: 500;
    text-align: left; }
  QPushButton:hover { background-color: $accent; color: white;
    border: 1px solid $accent; }
""")

THEME_BTN_QSS = (
    "QPushButton { font-size: 18px; border-radius: 20px; border: 1px solid"
    " #ced4da; background-color: transparent; padding: 0px; text-align: center; }"
    "QPushButton:hover { background-color: rgba(128, 128, 128, 40); }"
)

KB_LAYOUTS = {
    0x0407: ("German", "QWERTZUIOPÜ", "ASDFGHJKLÖÄ", "YXCVBNM"),
    0x040C: ("French", "AZERTYUIOP", "QSDFGHJKLM", "WXCVBN"),
    0x0412: ("Korean", "ㅂㅈㄷㄱㅅㅛㅕㅑㅐㅔ", "ㅁㄴㅇㄹㅎㅗㅓㅏㅣ", "ㅋㅌㅊㅍㅠㅜㅡ"),
}
KB_DEFAULT = ("English", "QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")
