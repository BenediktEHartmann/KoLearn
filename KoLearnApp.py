"""KoLearn - a small vocabulary trainer (PyQt6 + SQLite)."""

import ctypes
import json
import os
import random
import sqlite3
import sys
from functools import partial
from string import Template

from PyQt6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    QRect,
    QSequentialAnimationGroup,
    Qt,
    QTimer,
)
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QGraphicsOpacityEffect,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

# ----------------------------------------------------------------- constants
BASE_PATH = os.path.dirname(
    sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
)
DATA_DIR = os.path.join(BASE_PATH, "data")
DB_PATH = os.path.join(DATA_DIR, "vocab.db")

INSERT_SQL = "INSERT INTO vocabulary (word, translation, tag) VALUES (?, ?, ?)"
YES_NO = QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
YES = QMessageBox.StandardButton.Yes
GOOD, BAD = "#28a745", "#dc3545"
HEADING_QSS = "font-size: 16px; font-weight: bold;"
INPUT_PAD = "padding: 5px 10px; "

# One palette per theme (False = light, True = dark); shared by all widgets.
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

# Windows language id -> (name, row 2, row 3, row 4); the number row is shared.
KB_LAYOUTS = {
    0x0407: ("German", "QWERTZUIOPÜ", "ASDFGHJKLÖÄ", "YXCVBNM"),
    0x040C: ("French", "AZERTYUIOP", "QSDFGHJKLM", "WXCVBN"),
    0x0412: ("Korean", "ㅂㅈㄷㄱㅅㅛㅕㅑㅐㅔ", "ㅁㄴㅇㄹㅎㅗㅓㅏㅣ", "ㅋㅌㅊㅍㅠㅜㅡ"),
}
KB_DEFAULT = ("English", "QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")


# ------------------------------------------------------------------- helpers
def open_db():
  """Opens (and if needed creates/migrates) the vocabulary database."""
  os.makedirs(DATA_DIR, exist_ok=True)
  conn = sqlite3.connect(DB_PATH)
  with conn:
    conn.execute(
        """CREATE TABLE IF NOT EXISTS vocabulary (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               word TEXT NOT NULL,
               translation TEXT NOT NULL,
               tag TEXT DEFAULT 'General')"""
    )
    if "tag" not in [c[1] for c in conn.execute("PRAGMA table_info(vocabulary)")]:
      conn.execute("ALTER TABLE vocabulary ADD COLUMN tag TEXT DEFAULT 'General'")
  return conn


def make_button(text, slot=None, height=None):
  btn = QPushButton(text)
  btn.setCursor(Qt.CursorShape.PointingHandCursor)
  if slot:
    btn.clicked.connect(slot)
  if height:
    btn.setMinimumHeight(height)
  return btn


def field_style(bg, fg, border, bold=False, extra=""):
  return (
      f"font-size: 16px; {extra}background-color: {bg}; color: {fg};"
      f" border: {border}; border-radius: 6px;"
      + (" font-weight: bold;" if bold else "")
  )


def parse_line(line):
  """Parses 'word, translation[, tag]' (separators: , tab ' - ' ' – ' -)."""
  line = line.strip()
  for sep in (",", "\t", " - ", " – ", "-"):
    if sep in line:
      parts = [p.strip() for p in line.split(sep) if p.strip()]
      if len(parts) < 2:
        return None
      return parts[0], parts[1], parts[2] if len(parts) > 2 else "General"
  return None


def get_keyboard_lang_id():
  """Language id of the foreground window's keyboard layout (Windows only)."""
  try:
    user32 = ctypes.windll.user32
    thread_id = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), 0)
    return user32.GetKeyboardLayout(thread_id) & 0xFFFF
  except Exception:  # not Windows, or the call failed -> assume English
    return 0x0409


# ------------------------------------------------------------------- dialogs
class BaseDialog(QDialog):
  """Dialog with a bold heading, a vertical layout and the shared DB connection."""

  def __init__(self, conn, parent, title, heading, size, spacing=12):
    super().__init__(parent)
    self.conn = conn
    self.setWindowTitle(title)
    self.resize(*size)
    self.vbox = QVBoxLayout(self)
    self.vbox.setContentsMargins(20, 20, 20, 20)
    self.vbox.setSpacing(spacing)
    label = QLabel(heading)
    label.setStyleSheet(HEADING_QSS)
    self.vbox.addWidget(label)


class AddWordDialog(BaseDialog):

  def __init__(self, conn, parent=None):
    super().__init__(conn, parent, "Add New Vocabulary", "Add New Word", (350, 240))
    self.inputs = []
    for placeholder in (
        "Enter word...",
        "Enter translation...",
        "Enter tag (optional, e.g., Lesson 1)...",
    ):
      edit = QLineEdit()
      edit.setPlaceholderText(placeholder)
      self.vbox.addWidget(edit)
      self.inputs.append(edit)
    self.vbox.addWidget(make_button("add new word", self.save_word))

  def save_word(self):
    word, translation, tag = (e.text().strip() for e in self.inputs)
    if not word or not translation:
      QMessageBox.warning(
          self, "Warning", "Please fill in both word and translation fields."
      )
      return
    with self.conn:
      self.conn.execute(INSERT_SQL, (word, translation, tag or "General"))
    self.accept()


class BulkAddDialog(BaseDialog):

  def __init__(self, conn, parent=None):
    super().__init__(conn, parent, "Bulk Add Vocabulary", "Bulk Add Words", (480, 420))
    info = QLabel(
        "Enter word, translation, and optional tag per line.\n"
        "Formats: word,translation,tag  OR  word - translation - tag\n"
        "(If no tag is given, defaults to 'General')"
    )
    info.setStyleSheet("font-size: 12px; color: gray;")
    self.text_edit = QTextEdit()
    self.text_edit.setPlaceholderText(
        "apple, apfel, Food\nhouse - haus - Living\ndog\tHund\tAnimals"
    )
    for widget in (
        info, self.text_edit, make_button("Save Bulk Words", self.save_bulk_words)
    ):
      self.vbox.addWidget(widget)

  def save_bulk_words(self):
    text = self.text_edit.toPlainText().strip()
    entries = [e for e in map(parse_line, text.splitlines()) if e]
    if not entries:
      QMessageBox.warning(
          self,
          "Warning",
          "No valid word pairs found. Please check your format."
          if text
          else "Please enter some vocabulary entries.",
      )
      return
    with self.conn:
      self.conn.executemany(INSERT_SQL, entries)
    QMessageBox.information(
        self, "Success", f"Successfully added {len(entries)} new words in bulk!"
    )
    self.accept()


class TagFilterDialog(BaseDialog):
  """Activate/deactivate tags for the quiz."""

  def __init__(self, conn, active_tags, parent=None):
    super().__init__(conn, parent, "Filter Quiz Tags", "Select Active Quiz Tags", (350, 400))
    self.active_tags = set(active_tags)

    content = QWidget()
    content_layout = QVBoxLayout(content)
    tags = sorted(r[0] for r in conn.execute("SELECT DISTINCT tag FROM vocabulary"))
    self.checkboxes = {}
    if not tags:
      content_layout.addWidget(QLabel("No tags found in database."))
    for tag in tags:
      cb = QCheckBox(tag)
      cb.setChecked(tag in self.active_tags)
      self.checkboxes[tag] = cb
      content_layout.addWidget(cb)
    content_layout.addStretch()

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(content)
    self.vbox.addWidget(scroll)

    row = QHBoxLayout()
    row.addWidget(make_button("Select All", lambda: self.set_all(True)))
    row.addWidget(make_button("Deselect All", lambda: self.set_all(False)))
    self.vbox.addLayout(row)
    self.vbox.addWidget(make_button("Apply Filters", self.save_filters))

  def set_all(self, checked):
    for cb in self.checkboxes.values():
      cb.setChecked(checked)

  def save_filters(self):
    self.active_tags = [t for t, cb in self.checkboxes.items() if cb.isChecked()]
    self.accept()


class DeleteDialog(BaseDialog):
  """Delete a single word or the whole vocabulary."""

  def __init__(self, conn, parent=None):
    super().__init__(conn, parent, "Delete Words", "Manage Deletion", (400, 300), 15)

    self.word_combo = QComboBox()
    for row_id, word, trans, tag in conn.execute(
        "SELECT id, word, translation, tag FROM vocabulary"
    ):
      self.word_combo.addItem(f"[{tag}] {word} — {trans}", row_id)

    single = QGroupBox("Delete a Specific Word")
    single_layout = QVBoxLayout(single)
    single_layout.addWidget(self.word_combo)
    single_layout.addWidget(make_button("Delete Selected Word", self.delete_single_word))

    everything = QGroupBox("Delete All Entries")
    all_btn = make_button("Delete Entire Database", self.delete_all_entries)
    all_btn.setStyleSheet("background-color: #d9534f; color: white;")
    QVBoxLayout(everything).addWidget(all_btn)

    self.vbox.addWidget(single)
    self.vbox.addWidget(everything)

  def confirm_delete(self, ask, title, text, sql, params, done_msg):
    if ask(self, title, text, YES_NO) == YES:
      with self.conn:
        self.conn.execute(sql, params)
      QMessageBox.information(self, "Success", done_msg)
      self.accept()

  def delete_single_word(self):
    if not self.word_combo.count():
      QMessageBox.information(self, "Info", "No vocabulary available to delete.")
      return
    self.confirm_delete(
        QMessageBox.question,
        "Confirm Deletion",
        f"Are you sure you want to delete '{self.word_combo.currentText()}'?",
        "DELETE FROM vocabulary WHERE id = ?",
        (self.word_combo.currentData(),),
        "Word deleted successfully.",
    )

  def delete_all_entries(self):
    self.confirm_delete(
        QMessageBox.warning,
        "Warning",
        "Are you sure you want to delete ALL vocabulary entries?\n"
        "This action cannot be undone.",
        "DELETE FROM vocabulary",
        (),
        "All entries deleted successfully.",
    )


# ------------------------------------------------------------- custom widgets
class FloatingCloudMenu(QWidget):
  """Transparent popup menu whose buttons fade in one after another."""

  def __init__(self, actions, parent, on_hide):
    super().__init__(parent)
    self.setWindowFlags(
        Qt.WindowType.Popup
        | Qt.WindowType.FramelessWindowHint
        | Qt.WindowType.NoDropShadowWindowHint
    )
    self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    self.on_hide = on_hide

    layout = QVBoxLayout(self)
    layout.setContentsMargins(4, 4, 4, 4)
    layout.setSpacing(6)

    self.buttons, self.effects = [], []
    self.anim_group = QSequentialAnimationGroup(self)
    for text, callback in actions:
      btn = make_button(text, lambda _, cb=callback: (self.close(), cb()))
      effect = QGraphicsOpacityEffect(btn)
      btn.setGraphicsEffect(effect)
      anim = QPropertyAnimation(effect, b"opacity")
      anim.setDuration(80)
      anim.setStartValue(0.0)
      anim.setEndValue(1.0)
      self.anim_group.addAnimation(anim)
      layout.addWidget(btn)
      self.buttons.append(btn)
      self.effects.append(effect)

  def apply_theme(self, theme):
    qss = MENU_BTN_QSS.substitute(theme)
    for btn in self.buttons:
      btn.setStyleSheet(qss)
    self.adjustSize()

  def showEvent(self, event):
    super().showEvent(event)
    self.anim_group.stop()
    for effect in self.effects:
      effect.setOpacity(0.0)
    self.anim_group.start()

  def hideEvent(self, event):
    super().hideEvent(event)
    self.on_hide()


class KeyboardGraphicWidget(QWidget):
  """Draws the keyboard layout of the active input language."""

  def __init__(self, theme):
    super().__init__()
    self.theme = theme
    self.lang_id = 0x0409
    self.title_font = QFont("Arial", 10, QFont.Weight.Bold)
    self.key_font = QFont("Arial", 9, QFont.Weight.Bold)
    self.setMinimumHeight(150)

  def set_language(self, lang_id):
    if lang_id != self.lang_id:  # avoid needless repaints from the 1s timer
      self.lang_id = lang_id
      self.update()

  def set_theme(self, theme):
    self.theme = theme
    self.update()

  def paintEvent(self, event):
    t = self.theme
    bg, key_bg, border, text, accent = (
        QColor(t[k]) for k in ("panel", "input", "border", "fg", "accent")
    )
    name, *letter_rows = KB_LAYOUTS.get(self.lang_id, KB_DEFAULT)

    p = QPainter(self)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.fillRect(self.rect(), bg)
    p.setPen(accent)
    p.setFont(self.title_font)
    p.drawText(10, 18, f"Keyboard layout: {name}")

    p.setFont(self.key_font)
    p.setBrush(key_bg)
    key_w, key_h, gap = 32, 28, 4
    for r, row in enumerate(("1234567890", *letter_rows)):
      x0 = (self.width() - len(row) * (key_w + gap)) // 2
      y = 30 + r * (key_h + gap)
      for c, key in enumerate(row):
        rect = QRect(x0 + c * (key_w + gap), y, key_w, key_h)
        p.setPen(border)
        p.drawRoundedRect(rect, 4, 4)
        p.setPen(text)
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, key)


# ------------------------------------------------------------------ main app
class VocabApp(QWidget):

  def __init__(self):
    super().__init__()
    self.conn = open_db()
    self.active_tags = self.get_all_tags()
    self.free_text = False  # False = "4-Words" mode, True = "Free Text" mode
    self.is_dark_mode = False
    self.menu_just_closed = False
    self.menu_icon = "▼"
    self.answer = None
    self.init_ui()
    self.load_quiz_question()

  def get_all_tags(self):
    rows = self.conn.execute("SELECT DISTINCT tag FROM vocabulary")
    return [r[0] for r in rows] or ["General"]

  # ---------------------------------------------------------------- UI setup
  def init_ui(self):
    self.setWindowTitle("KoLearn")
    self.resize(780, 620)
    icon_path = os.path.join(BASE_PATH, "icon.ico")
    if os.path.exists(icon_path):
      self.setWindowIcon(QIcon(icon_path))

    main = QVBoxLayout(self)
    main.setContentsMargins(25, 25, 25, 25)
    main.setSpacing(15)

    # Header: title + theme toggle
    title = QLabel("KoLearn")
    title.setStyleSheet("font-size: 20px; font-weight: bold;")
    self.theme_btn = make_button("🌙", self.toggle_theme)
    self.theme_btn.setFixedSize(40, 40)
    self.theme_btn.setStyleSheet(THEME_BTN_QSS)
    header = QHBoxLayout()
    header.addWidget(title)
    header.addStretch()
    header.addWidget(self.theme_btn)
    main.addLayout(header)

    # Toolbar: filter, quiz mode, dropdown menu
    self.mode_btn = make_button("Mode: 4-Words", self.toggle_quiz_mode, 42)
    self.menu_btn = make_button("▼", self.toggle_floating_menu, 42)
    self.menu_btn.setToolTip("Vocabulary Menu")
    self.menu_btn.setMinimumWidth(50)
    self.menu_btn.setObjectName("MenuButton")
    toolbar = QHBoxLayout()
    toolbar.setSpacing(12)
    for widget in (
        make_button("Filter Tags", self.open_tag_filter_window, 42),
        self.mode_btn,
        self.menu_btn,
    ):
      toolbar.addWidget(widget)
    toolbar.addStretch()
    main.addLayout(toolbar)

    # Dropdown menu + fade animation of its arrow icon (created once, reused)
    self.cloud_menu = FloatingCloudMenu(
        [
            ("add new word", partial(self.open_dialog, AddWordDialog)),
            ("bulk add words", partial(self.open_dialog, BulkAddDialog)),
            ("delete words", partial(self.open_dialog, DeleteDialog)),
            ("show words", self.show_words_view),
            ("export database", self.export_database),
        ],
        self,
        self.on_menu_closed,
    )
    fx = QGraphicsOpacityEffect(self.menu_btn)
    self.menu_btn.setGraphicsEffect(fx)
    self.fade_out = self.make_fade(fx, 1.0, 0.0, QEasingCurve.Type.InExpo)
    self.fade_in = self.make_fade(fx, 0.0, 1.0, QEasingCurve.Type.OutExpo)
    self.fade_out.finished.connect(self.swap_menu_icon)

    # Page 0: quiz
    quiz_page = QWidget()
    quiz_layout = QVBoxLayout(quiz_page)
    quiz_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
    quiz_layout.setSpacing(20)

    self.prompt_label = QLabel("Loading question...")
    self.prompt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    self.prompt_label.setStyleSheet("font-size: 24px; font-weight: bold;")
    quiz_layout.addWidget(self.prompt_label)

    self.choices_widget = QWidget()
    grid = QGridLayout(self.choices_widget)
    self.choice_buttons = []
    for i in range(4):
      btn = make_button("", height=50)
      btn.clicked.connect(lambda _, b=btn: self.check_4_words_answer(b))
      self.choice_buttons.append(btn)
      grid.addWidget(btn, i // 2, i % 2)
    quiz_layout.addWidget(self.choices_widget)

    self.free_text_widget = QWidget()
    free_layout = QHBoxLayout(self.free_text_widget)
    self.free_input = QLineEdit()
    self.free_input.setPlaceholderText("Type translation here...")
    self.free_input.setMinimumHeight(45)
    self.free_input.returnPressed.connect(self.check_free_text_answer)
    free_layout.addWidget(self.free_input)
    free_layout.addWidget(make_button("Submit", self.check_free_text_answer, 45))
    quiz_layout.addWidget(self.free_text_widget)
    self.free_text_widget.hide()

    # Page 1: editable word table + live search bar
    table_page = QWidget()
    table_layout = QVBoxLayout(table_page)

    self.search_input = QLineEdit()
    self.search_input.setPlaceholderText("Search words, translations, or tags...")
    self.search_input.textChanged.connect(self.filter_words_table)
    table_layout.addWidget(self.search_input)

    self.table = QTableWidget(0, 3)
    self.table.setHorizontalHeaderLabels(["Word", "Translation", "Tag"])
    self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    self.table.itemChanged.connect(self.on_table_item_changed)
    table_layout.addWidget(self.table)
    table_layout.addWidget(make_button("Back to Quiz", self.show_quiz_view))

    self.stack = QStackedWidget()
    self.stack.addWidget(quiz_page)
    self.stack.addWidget(table_page)
    main.addWidget(self.stack)

    # Keyboard layout graphic (polled once per second while visible)
    self.kb_graphic_widget = KeyboardGraphicWidget(THEMES[False])
    self.kb_graphic_widget.hide()
    main.addWidget(self.kb_graphic_widget)

    self.kb_toggle_btn = make_button(
        "Keyboard Layout Graphic", self.toggle_keyboard_layout_display
    )
    self.kb_toggle_btn.setCheckable(True)
    bottom = QHBoxLayout()
    bottom.addStretch()
    bottom.addWidget(self.kb_toggle_btn)
    main.addLayout(bottom)

    self.kb_timer = QTimer(
        self, interval=1000, timeout=self.update_keyboard_layout_info
    )
    self.apply_theme()

  @staticmethod
  def make_fade(effect, start, end, curve):
    anim = QPropertyAnimation(effect, b"opacity")
    anim.setDuration(90)
    anim.setStartValue(start)
    anim.setEndValue(end)
    anim.setEasingCurve(curve)
    return anim

  def keyPressEvent(self, event):
    """ESC leaves the words table and returns to the quiz."""
    if event.key() == Qt.Key.Key_Escape and self.stack.currentIndex() == 1:
      self.show_quiz_view()
    else:
      super().keyPressEvent(event)

  # ------------------------------------------------------------ dropdown menu
  def toggle_floating_menu(self):
    if self.menu_just_closed:  # the click that dismissed the popup
      self.menu_just_closed = False
      return
    if self.cloud_menu.isVisible():
      self.cloud_menu.close()
      return
    self.animate_menu_icon("▲")
    pos = self.menu_btn.mapToGlobal(self.menu_btn.rect().bottomLeft())
    self.cloud_menu.move(pos.x(), pos.y() + 6)
    self.cloud_menu.show()

  def on_menu_closed(self):
    self.menu_just_closed = True
    QTimer.singleShot(150, lambda: setattr(self, "menu_just_closed", False))
    self.animate_menu_icon("▼")

  def animate_menu_icon(self, text):
    """Fade the arrow out, swap its glyph, fade it back in."""
    self.menu_icon = text
    self.fade_in.stop()
    self.fade_out.start()

  def swap_menu_icon(self):
    self.menu_btn.setText(self.menu_icon)
    self.fade_in.start()

  # ------------------------------------------------------------------ dialogs
  def open_dialog(self, dialog_cls):
    if dialog_cls(self.conn, self).exec():
      self.active_tags = self.get_all_tags()
      self.load_quiz_question()

  def open_tag_filter_window(self):
    dialog = TagFilterDialog(self.conn, self.active_tags, self)
    if dialog.exec():
      self.active_tags = dialog.active_tags
      self.load_quiz_question()

  # ------------------------------------------------------------- words table
  def show_words_view(self):
    self.search_input.clear()
    self.load_table_data()
    self.stack.setCurrentIndex(1)

  def load_table_data(self):
    rows = self.conn.execute(
        "SELECT id, word, translation, tag FROM vocabulary"
    ).fetchall()
    self.table.blockSignals(True)  # don't fire itemChanged while filling
    self.table.setRowCount(len(rows))
    for r, (row_id, *values) in enumerate(rows):
      for c, value in enumerate(values):
        item = QTableWidgetItem(value)
        if c == 0:
          item.setData(Qt.ItemDataRole.UserRole, row_id)
        self.table.setItem(r, c, item)
    self.table.blockSignals(False)

  def filter_words_table(self, text):
    query = text.strip().lower()
    for row in range(self.table.rowCount()):
      match = False
      for col in range(3):
        item = self.table.item(row, col)
        if item and query in item.text().lower():
          match = True
          break
      self.table.setRowHidden(row, not match)

  def on_table_item_changed(self, item):
    cells = [self.table.item(item.row(), c) for c in range(3)]
    if not all(cells):
      return
    row_id = cells[0].data(Qt.ItemDataRole.UserRole)
    word, translation, tag = (c.text().strip() for c in cells)
    if row_id is None or not word or not translation:
      return
    try:
      with self.conn:
        self.conn.execute(
            "UPDATE vocabulary SET word = ?, translation = ?, tag = ? WHERE id = ?",
            (word, translation, tag or "General", row_id),
        )
      self.active_tags = self.get_all_tags()
    except Exception as e:
      QMessageBox.critical(self, "Database Error", f"Failed to update entry: {e}")

  def show_quiz_view(self):
    self.load_quiz_question()
    self.stack.setCurrentIndex(0)

  # ----------------------------------------------------------------- keyboard
  def toggle_keyboard_layout_display(self, checked):
    self.kb_graphic_widget.setVisible(checked)
    if checked:
      self.update_keyboard_layout_info()
      self.kb_timer.start()
    else:
      self.kb_timer.stop()

  def update_keyboard_layout_info(self):
    self.kb_graphic_widget.set_language(get_keyboard_lang_id())

  # --------------------------------------------------------------------- quiz
  def toggle_quiz_mode(self):
    self.free_text = not self.free_text
    self.mode_btn.setText("Mode: Free Text" if self.free_text else "Mode: 4-Words")
    self.choices_widget.setVisible(not self.free_text)
    self.free_text_widget.setVisible(self.free_text)
    self.load_quiz_question()

  def load_quiz_question(self):
    tags = tuple(self.active_tags)
    placeholders = ",".join("?" for _ in tags) if tags else ""
    where = f"WHERE tag IN ({placeholders})" if tags else ""

    count_query = f"SELECT COUNT(*) FROM vocabulary {where}"
    count = self.conn.execute(count_query, tags).fetchone()[0]

    self.answer = None
    if not count or (count < 4 and not self.free_text):
      self.prompt_label.setText(
          "No vocabulary found for active tags!\n"
          "Please check 'Filter Tags' or add words."
          if not count
          else "Please add at least 4 words\n"
          "matching active tags to use 4-Words mode."
      )
      self.choices_widget.hide()
      self.free_text_widget.hide()
      return

    word, self.answer = self.conn.execute(
        f"SELECT word, translation FROM vocabulary {where}"
        " ORDER BY RANDOM() LIMIT 1",
        tags,
    ).fetchone()
    self.prompt_label.setText(f"Translate: {word}")
    self.choices_widget.setVisible(not self.free_text)
    self.free_text_widget.setVisible(self.free_text)

    t = self.theme
    normal = field_style(t["input"], t["fg"], f"1px solid {t['border']}")
    if self.free_text:
      self.free_input.clear()
      self.free_input.setEnabled(True)
      self.free_input.setStyleSheet(
          field_style(t["input"], t["fg"], f"1px solid {t['border']}", extra=INPUT_PAD)
      )
      self.free_input.setFocus()
      return

    wrong = self.conn.execute(
        f"SELECT translation FROM vocabulary {where} AND translation != ?"
        " GROUP BY translation ORDER BY RANDOM() LIMIT 3",
        (*tags, self.answer),
    ).fetchall()
    choices = [r[0] for r in wrong] + [self.answer]
    random.shuffle(choices)
    for i, btn in enumerate(self.choice_buttons):
      btn.setVisible(i < len(choices))
      if i < len(choices):
        btn.setText(choices[i])
        btn.setEnabled(True)
        btn.setStyleSheet(normal)

  def check_4_words_answer(self, clicked):
    for btn in self.choice_buttons:
      btn.setEnabled(False)
      if btn.text() == self.answer:
        btn.setStyleSheet(field_style(GOOD, "white", "none", True))
    if clicked.text() != self.answer:
      clicked.setStyleSheet(field_style(BAD, "white", "none", True))
    QTimer.singleShot(1200, self.load_quiz_question)

  def check_free_text_answer(self):
    if self.answer is None or not self.free_input.isEnabled():
      return  # no question loaded, or already answered
    given = self.free_input.text()
    correct = given.strip().lower() == self.answer.strip().lower()
    bg, fg, border = (
        ("#d4edda", "#155724", GOOD) if correct else ("#f8d7da", "#721c24", BAD)
    )
    self.free_input.setEnabled(False)
    self.free_input.setStyleSheet(
        field_style(bg, fg, f"1px solid {border}", True, INPUT_PAD)
    )
    if not correct:
      self.free_input.setText(f"{given} (Correct: {self.answer})")
    QTimer.singleShot(1500, self.load_quiz_question)

  # ------------------------------------------------------------------- export
  def export_database(self):
    path, _ = QFileDialog.getSaveFileName(
        self,
        "Export Database as JSON",
        os.path.join(DATA_DIR, "kolearn_vocab_export.json"),
        "JSON Files (*.json);;All Files (*)",
    )
    if not path:
      return
    try:
      rows = self.conn.execute("SELECT word, translation, tag FROM vocabulary")
      vocab = [dict(zip(("word", "translation", "tag"), r)) for r in rows]
      with open(path, "w", encoding="utf-8") as f:
        json.dump(
            {"total_entries": len(vocab), "vocabulary": vocab},
            f,
            ensure_ascii=False,
            indent=4,
        )
      QMessageBox.information(
          self, "Success", f"Successfully exported {len(vocab)} entries to:\n{path}"
      )
    except Exception as e:
      QMessageBox.critical(self, "Export Error", f"Failed to export database: {e}")

  # -------------------------------------------------------------------- theme
  def toggle_theme(self):
    self.is_dark_mode = not self.is_dark_mode
    self.apply_theme()
    if self.stack.currentIndex() == 0:
      self.load_quiz_question()

  def apply_theme(self):
    dark = self.is_dark_mode
    self.theme = THEMES[dark]
    self.theme_btn.setText("☀️" if dark else "🌙")
    self.theme_btn.setToolTip("Switch to Light Mode" if dark else "Switch to Dark Mode")
    self.setStyleSheet(APP_QSS.substitute(self.theme))
    self.cloud_menu.apply_theme(self.theme)
    self.kb_graphic_widget.set_theme(self.theme)


if __name__ == "__main__":
  app = QApplication(sys.argv)
  window = VocabApp()
  window.show()
  app.aboutToQuit.connect(window.conn.close)
  sys.exit(app.exec())