import ctypes
import json
import os
import platform
import random
import sqlite3
import sys
from PyQt6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPropertyAnimation,
    QRect,
    QSequentialAnimationGroup,
    Qt,
    QTimer,
)
from PyQt6.QtGui import QBrush, QColor, QFont, QIcon, QPainter, QPen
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


class AddWordDialog(QDialog):
  """Secondary window to add new vocabulary with a Tag."""

  def __init__(self, db_path, parent=None):
    super().__init__(parent)
    self.db_path = db_path
    self.init_ui()

  def init_ui(self):
    self.setWindowTitle("Add New Vocabulary")
    self.resize(350, 240)

    layout = QVBoxLayout(self)
    layout.setContentsMargins(20, 20, 20, 20)
    layout.setSpacing(12)

    title = QLabel("Add New Word")
    title.setStyleSheet("font-size: 16px; font-weight: bold;")
    layout.addWidget(title)

    self.word_input = QLineEdit()
    self.word_input.setPlaceholderText("Enter word...")
    layout.addWidget(self.word_input)

    self.trans_input = QLineEdit()
    self.trans_input.setPlaceholderText("Enter translation...")
    layout.addWidget(self.trans_input)

    self.tag_input = QLineEdit()
    self.tag_input.setPlaceholderText("Enter tag (optional, e.g., Lesson 1)...")
    layout.addWidget(self.tag_input)

    self.add_btn = QPushButton("add new word")
    self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.add_btn.clicked.connect(self.save_word)
    layout.addWidget(self.add_btn)

  def save_word(self):
    word = self.word_input.text().strip()
    translation = self.trans_input.text().strip()
    tag = self.tag_input.text().strip() or "General"

    if not word or not translation:
      QMessageBox.warning(
          self, "Warning", "Please fill in both word and translation fields."
      )
      return

    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO vocabulary (word, translation, tag) VALUES (?, ?, ?)",
        (word, translation, tag),
    )
    conn.commit()
    conn.close()

    self.accept()


class BulkAddDialog(QDialog):
  """Secondary window to add multiple vocabulary words in bulk with tags."""

  def __init__(self, db_path, parent=None):
    super().__init__(parent)
    self.db_path = db_path
    self.init_ui()

  def init_ui(self):
    self.setWindowTitle("Bulk Add Vocabulary")
    self.resize(480, 420)

    layout = QVBoxLayout(self)
    layout.setContentsMargins(20, 20, 20, 20)
    layout.setSpacing(12)

    title = QLabel("Bulk Add Words")
    title.setStyleSheet("font-size: 16px; font-weight: bold;")
    layout.addWidget(title)

    instructions = QLabel(
        "Enter word, translation, and optional tag per line.\n"
        "Formats: word,translation,tag  OR  word - translation - tag\n"
        "(If no tag is given, defaults to 'General')"
    )
    instructions.setStyleSheet("font-size: 12px; color: gray;")
    layout.addWidget(instructions)

    self.text_edit = QTextEdit()
    self.text_edit.setPlaceholderText(
        "apple, apfel, Food\nhouse - haus - Living\ndog\tHund\tAnimals"
    )
    layout.addWidget(self.text_edit)

    self.save_btn = QPushButton("Save Bulk Words")
    self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.save_btn.clicked.connect(self.save_bulk_words)
    layout.addWidget(self.save_btn)

  def save_bulk_words(self):
    text = self.text_edit.toPlainText().strip()
    if not text:
      QMessageBox.warning(
          self, "Warning", "Please enter some vocabulary entries."
      )
      return

    lines = text.split("\n")
    entries_to_insert = []

    for line in lines:
      line = line.strip()
      if not line:
        continue

      parts = None
      for sep in [",", "\t", " - ", " – "]:
        if sep in line:
          parts = line.split(sep)
          break
      if not parts and "-" in line:
        parts = line.split("-")

      if parts:
        parts = [p.strip() for p in parts if p.strip()]
        if len(parts) >= 2:
          word = parts[0]
          translation = parts[1]
          tag = parts[2] if len(parts) >= 3 else "General"
          entries_to_insert.append((word, translation, tag))

    if not entries_to_insert:
      QMessageBox.warning(
          self,
          "Warning",
          "No valid word pairs found. Please check your format.",
      )
      return

    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.executemany(
        "INSERT INTO vocabulary (word, translation, tag) VALUES (?, ?, ?)",
        entries_to_insert,
    )
    conn.commit()
    conn.close()

    QMessageBox.information(
        self,
        "Success",
        f"Successfully added {len(entries_to_insert)} new words in bulk!",
    )
    self.accept()


class TagFilterDialog(QDialog):
  """Window to activate and deactivate tags for quizzes."""

  def __init__(self, db_path, active_tags, parent=None):
    super().__init__(parent)
    self.db_path = db_path
    self.active_tags = set(active_tags)
    self.init_ui()

  def init_ui(self):
    self.setWindowTitle("Filter Quiz Tags")
    self.resize(350, 400)

    layout = QVBoxLayout(self)
    layout.setContentsMargins(20, 20, 20, 20)
    layout.setSpacing(12)

    title = QLabel("Select Active Quiz Tags")
    title.setStyleSheet("font-size: 16px; font-weight: bold;")
    layout.addWidget(title)

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll_content = QWidget()
    self.scroll_layout = QVBoxLayout(scroll_content)

    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT tag FROM vocabulary")
    all_tags = [row[0] for row in cursor.fetchall()]
    conn.close()

    self.checkboxes = {}
    if not all_tags:
      self.scroll_layout.addWidget(QLabel("No tags found in database."))
    else:
      for tag in sorted(all_tags):
        cb = QCheckBox(tag)
        cb.setChecked(tag in self.active_tags)
        self.checkboxes[tag] = cb
        self.scroll_layout.addWidget(cb)

    self.scroll_layout.addStretch()
    scroll.setWidget(scroll_content)
    layout.addWidget(scroll)

    btn_layout = QHBoxLayout()
    self.select_all_btn = QPushButton("Select All")
    self.select_all_btn.clicked.connect(self.select_all)
    self.deselect_all_btn = QPushButton("Deselect All")
    self.deselect_all_btn.clicked.connect(self.deselect_all)
    btn_layout.addWidget(self.select_all_btn)
    btn_layout.addWidget(self.deselect_all_btn)
    layout.addLayout(btn_layout)

    self.apply_btn = QPushButton("Apply Filters")
    self.apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.apply_btn.clicked.connect(self.save_filters)
    layout.addWidget(self.apply_btn)

  def select_all(self):
    for cb in self.checkboxes.values():
      cb.setChecked(True)

  def deselect_all(self):
    for cb in self.checkboxes.values():
      cb.setChecked(False)

  def save_filters(self):
    self.active_tags = [
        tag for tag, cb in self.checkboxes.items() if cb.isChecked()
    ]
    self.accept()


class DeleteDialog(QDialog):
  """Secondary window to handle single or total vocabulary deletion."""

  def __init__(self, db_path, parent=None):
    super().__init__(parent)
    self.db_path = db_path
    self.init_ui()

  def init_ui(self):
    self.setWindowTitle("Delete Words")
    self.resize(400, 300)

    layout = QVBoxLayout(self)
    layout.setContentsMargins(20, 20, 20, 20)
    layout.setSpacing(15)

    title = QLabel("Manage Deletion")
    title.setStyleSheet("font-size: 16px; font-weight: bold;")
    layout.addWidget(title)

    single_group = QGroupBox("Delete a Specific Word")
    single_layout = QVBoxLayout(single_group)

    self.word_combo = QComboBox()
    self.populate_word_combo()
    single_layout.addWidget(self.word_combo)

    self.delete_single_btn = QPushButton("Delete Selected Word")
    self.delete_single_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.delete_single_btn.clicked.connect(self.delete_single_word)
    single_layout.addWidget(self.delete_single_btn)

    layout.addWidget(single_group)

    all_group = QGroupBox("Delete All Entries")
    all_layout = QVBoxLayout(all_group)

    self.delete_all_btn = QPushButton("Delete Entire Database")
    self.delete_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.delete_all_btn.setStyleSheet(
        "background-color: #d9534f; color: white;"
    )
    self.delete_all_btn.clicked.connect(self.delete_all_entries)
    all_layout.addWidget(self.delete_all_btn)

    layout.addWidget(all_group)

  def populate_word_combo(self):
    self.word_combo.clear()
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT id, word, translation, tag FROM vocabulary")
    self.words_data = cursor.fetchall()
    conn.close()

    for row_id, word, trans, tag in self.words_data:
      self.word_combo.addItem(f"[{tag}] {word} — {trans}", row_id)

  def delete_single_word(self):
    if self.word_combo.count() == 0:
      QMessageBox.information(self, "Info", "No vocabulary available to delete.")
      return

    row_id = self.word_combo.currentData()
    word_text = self.word_combo.currentText()

    confirm = QMessageBox.question(
        self,
        "Confirm Deletion",
        f"Are you sure you want to delete '{word_text}'?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    )

    if confirm == QMessageBox.StandardButton.Yes:
      conn = sqlite3.connect(self.db_path)
      cursor = conn.cursor()
      cursor.execute("DELETE FROM vocabulary WHERE id = ?", (row_id,))
      conn.commit()
      conn.close()
      QMessageBox.information(self, "Success", "Word deleted successfully.")
      self.populate_word_combo()
      self.accept()

  def delete_all_entries(self):
    confirm = QMessageBox.warning(
        self,
        "Warning",
        (
            "Are you sure you want to delete ALL vocabulary entries?\nThis"
            " action cannot be undone."
        ),
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    )

    if confirm == QMessageBox.StandardButton.Yes:
      conn = sqlite3.connect(self.db_path)
      cursor = conn.cursor()
      cursor.execute("DELETE FROM vocabulary")
      conn.commit()
      conn.close()
      QMessageBox.information(self, "Success", "All entries deleted successfully.")
      self.accept()


class FloatingCloudMenu(QWidget):
  """Custom transparent popup menu with sequential stagger animation."""

  def __init__(self, actions, parent=None, is_dark_mode=False, on_close=None):
    super().__init__(parent)
    self.setWindowFlags(
        Qt.WindowType.Popup
        | Qt.WindowType.FramelessWindowHint
        | Qt.WindowType.NoDropShadowWindowHint
    )
    self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    self.is_dark_mode = is_dark_mode
    self.on_close_callback = on_close

    layout = QVBoxLayout(self)
    layout.setContentsMargins(4, 4, 4, 4)
    layout.setSpacing(6)

    self.effects = []
    for text, callback in actions:
      btn = QPushButton(text, self)
      btn.setCursor(Qt.CursorShape.PointingHandCursor)
      btn.clicked.connect(
          lambda checked, cb=callback: [self.close(), cb()]
      )
      self.style_button(btn)

      effect = QGraphicsOpacityEffect(btn)
      effect.setOpacity(0.0)
      btn.setGraphicsEffect(effect)
      self.effects.append(effect)

      layout.addWidget(btn)

    self.adjustSize()

  def style_button(self, btn):
    if self.is_dark_mode:
      btn.setStyleSheet(
          "QPushButton {"
          "  background-color: #2d2d2d;"
          "  color: #d4d4d4;"
          "  padding: 10px 22px;"
          "  border-radius: 10px;"
          "  border: 1px solid #3f3f3f;"
          "  font-weight: 500;"
          "  text-align: left;"
          "}"
          "QPushButton:hover {"
          "  background-color: #007acc;"
          "  color: white;"
          "  border: 1px solid #007acc;"
          "}"
      )
    else:
      btn.setStyleSheet(
          "QPushButton {"
          "  background-color: #ffffff;"
          "  color: #212529;"
          "  padding: 10px 22px;"
          "  border-radius: 10px;"
          "  border: 1px solid #ced4da;"
          "  font-weight: 500;"
          "  text-align: left;"
          "}"
          "QPushButton:hover {"
          "  background-color: #0071e3;"
          "  color: white;"
          "  border: 1px solid #0071e3;"
          "}"
      )

  def showEvent(self, event):
    super().showEvent(event)
    self.anim_group = QSequentialAnimationGroup(self)
    for effect in self.effects:
      anim = QPropertyAnimation(effect, b"opacity")
      anim.setDuration(80)
      anim.setStartValue(0.0)
      anim.setEndValue(1.0)
      self.anim_group.addAnimation(anim)
    self.anim_group.start()

  def closeEvent(self, event):
    if self.on_close_callback:
      self.on_close_callback()
    super().closeEvent(event)


class KeyboardGraphicWidget(QWidget):
  """Custom graphical widget displaying keyboard key assignments."""

  def __init__(self, parent=None, is_dark_mode=False):
    super().__init__(parent)
    self.is_dark_mode = is_dark_mode
    self.lang_id = 0x0409
    self.setMinimumHeight(150)

  def set_language(self, lang_id):
    self.lang_id = lang_id
    self.update()

  def set_dark_mode(self, is_dark):
    self.is_dark_mode = is_dark
    self.update()

  def paintEvent(self, event):
    painter = QPainter(self)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    if self.is_dark_mode:
      bg_color = QColor("#252526")
      key_bg = QColor("#2d2d2d")
      key_border = QColor("#3f3f3f")
      text_color = QColor("#d4d4d4")
      title_color = QColor("#007acc")
    else:
      bg_color = QColor("#f8f9fa")
      key_bg = QColor("#ffffff")
      key_border = QColor("#ced4da")
      text_color = QColor("#212529")
      title_color = QColor("#0071e3")

    painter.fillRect(self.rect(), bg_color)

    if self.lang_id == 0x0407:
      row2 = ["Q", "W", "E", "R", "T", "Z", "U", "I", "O", "P", "Ü"]
      row3 = ["A", "S", "D", "F", "G", "H", "J", "K", "L", "Ö", "Ä"]
      row4 = ["Y", "X", "C", "V", "B", "N", "M"]
      lang_name = "German"
    elif self.lang_id == 0x040C:
      row2 = ["A", "Z", "E", "R", "T", "Y", "U", "I", "O", "P"]
      row3 = ["Q", "S", "D", "F", "G", "H", "J", "K", "L", "M"]
      row4 = ["W", "X", "C", "V", "B", "N"]
      lang_name = "French"
    elif self.lang_id == 0x0412:
      row2 = ["ㅂ", "ㅈ", "ㄷ", "ㄱ", "ㅅ", "ㅛ", "ㅕ", "ㅑ", "ㅐ", "ㅔ"]
      row3 = ["ㅁ", "ㄴ", "ㅇ", "ㄹ", "ㅎ", "ㅗ", "ㅓ", "ㅏ", "ㅣ"]
      row4 = ["ㅋ", "ㅌ", "ㅊ", "ㅍ", "ㅠ", "ㅜ", "ㅡ"]
      lang_name = "Korean"
    else:
      row2 = ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"]
      row3 = ["A", "S", "D", "F", "G", "H", "J", "K", "L"]
      row4 = ["Z", "X", "C", "V", "B", "N", "M"]
      lang_name = "English"

    painter.setPen(title_color)
    painter.setFont(QFont("Arial", 10, QFont.Weight.Bold))
    painter.drawText(10, 18, f"Keyboard layout: {lang_name}")

    rows = [["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"], row2, row3, row4]

    start_y = 30
    key_w, key_h = 32, 28
    spacing = 4

    painter.setFont(QFont("Arial", 9, QFont.Weight.Bold))

    for r_idx, row in enumerate(rows):
      row_w = len(row) * (key_w + spacing)
      start_x = (self.width() - row_w) // 2
      y = start_y + r_idx * (key_h + spacing)

      for c_idx, key in enumerate(row):
        x = start_x + c_idx * (key_w + spacing)
        rect = QRect(x, y, key_w, key_h)

        painter.setBrush(key_bg)
        painter.setPen(key_border)
        painter.drawRoundedRect(rect, 4, 4)

        painter.setPen(text_color)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, key)


class VocabApp(QWidget):

  def __init__(self):
    super().__init__()
    self.init_db()
    self.active_tags = self.get_all_tags()
    self.cloud_menu = None
    self.menu_just_closed = False
    self.init_ui()
    self.load_quiz_question()

  def init_db(self):
    """Initializes the SQLite database inside the './data' relative to the .exe or script."""
    if getattr(sys, "frozen", False):
      base_path = os.path.dirname(sys.executable)
    else:
      base_path = os.path.dirname(os.path.abspath(__file__))

    data_dir = os.path.join(base_path, "data")
    if not os.path.exists(data_dir):
      os.makedirs(data_dir)

    self.db_path = os.path.join(data_dir, "vocab.db")
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS vocabulary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT NOT NULL,
            translation TEXT NOT NULL,
            tag TEXT DEFAULT 'General'
        )
    """
    )
    cursor.execute("PRAGMA table_info(vocabulary)")
    columns = [col[1] for col in cursor.fetchall()]
    if "tag" not in columns:
      cursor.execute("ALTER TABLE vocabulary ADD COLUMN tag TEXT DEFAULT 'General'")

    conn.commit()
    conn.close()

  def get_all_tags(self):
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT tag FROM vocabulary")
    tags = [row[0] for row in cursor.fetchall()]
    conn.close()
    return tags if tags else ["General"]

  def init_ui(self):
    self.setWindowTitle("KoLearn")
    self.resize(780, 620)

    # Robust application icon setup compatible across platforms and machines
    if getattr(sys, "frozen", False):
      base_path = os.path.dirname(sys.executable)
    else:
      base_path = os.path.dirname(os.path.abspath(__file__))
    icon_path = os.path.join(base_path, "icon.ico")
    if os.path.exists(icon_path):
      self.setWindowIcon(QIcon(icon_path))

    main_layout = QVBoxLayout(self)
    main_layout.setContentsMargins(25, 25, 25, 25)
    main_layout.setSpacing(15)

    top_layout = QHBoxLayout()
    title_label = QLabel("KoLearn")
    title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
    top_layout.addWidget(title_label)

    top_layout.addStretch()

    self.theme_btn = QPushButton("🌙")
    self.theme_btn.setToolTip("Switch to Dark Mode")
    self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.theme_btn.setFixedSize(40, 40)
    self.theme_btn.setStyleSheet(
        "QPushButton {"
        "  font-size: 18px;"
        "  border-radius: 20px;"
        "  border: 1px solid #ced4da;"
        "  background-color: transparent;"
        "  padding: 0px;"
        "  text-align: center;"
        "}"
        "QPushButton:hover {"
        "  background-color: rgba(128, 128, 128, 40);"
        "}"
    )
    self.theme_btn.clicked.connect(self.toggle_theme)
    top_layout.addWidget(self.theme_btn)
    main_layout.addLayout(top_layout)

    # Action Toolbar Layout (Left-Aligned, Reordered & Enlarged)
    action_layout = QHBoxLayout()
    action_layout.setSpacing(12)

    # 1st Button: Filter Tags
    self.open_filter_btn = QPushButton("Filter Tags")
    self.open_filter_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.open_filter_btn.setMinimumHeight(42)
    self.open_filter_btn.clicked.connect(self.open_tag_filter_window)

    # 2nd Button: Quiz Selection (Mode)
    self.mode_btn = QPushButton("Mode: 4-Words")
    self.mode_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.mode_btn.setMinimumHeight(42)
    self.mode_btn.clicked.connect(self.toggle_quiz_mode)

    # 3rd Button: Dropdown Menu Button ("▼" down arrow pointing downwards, centered)
    self.menu_btn = QPushButton("▼")
    self.menu_btn.setToolTip("Vocabulary Menu")
    self.menu_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.menu_btn.setMinimumHeight(42)
    self.menu_btn.setMinimumWidth(50)
    self.menu_btn.setObjectName("MenuButton")
    self.menu_btn.clicked.connect(self.toggle_floating_menu)

    action_layout.addWidget(self.open_filter_btn)
    action_layout.addWidget(self.mode_btn)
    action_layout.addWidget(self.menu_btn)
    action_layout.addStretch()
    main_layout.addLayout(action_layout)

    self.stack = QStackedWidget()
    main_layout.addWidget(self.stack)

    self.quiz_page = QWidget()
    quiz_layout = QVBoxLayout(self.quiz_page)
    quiz_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
    quiz_layout.setSpacing(20)

    self.prompt_label = QLabel("Loading question...")
    self.prompt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    self.prompt_label.setStyleSheet("font-size: 24px; font-weight: bold;")
    quiz_layout.addWidget(self.prompt_label)

    self.choices_widget = QWidget()
    self.choices_layout = QGridLayout(self.choices_widget)
    self.choice_buttons = []
    for i in range(4):
      btn = QPushButton()
      btn.setCursor(Qt.CursorShape.PointingHandCursor)
      btn.setMinimumHeight(50)
      btn.setStyleSheet("font-size: 16px;")
      btn.clicked.connect(lambda checked, b=btn: self.check_4_words_answer(b))
      self.choice_buttons.append(btn)
      self.choices_layout.addWidget(btn, i // 2, i % 2)
    quiz_layout.addWidget(self.choices_widget)

    self.free_text_widget = QWidget()
    free_text_layout = QHBoxLayout(self.free_text_widget)
    self.free_input = QLineEdit()
    self.free_input.setPlaceholderText("Type translation here...")
    self.free_input.setMinimumHeight(45)
    self.free_input.setStyleSheet("font-size: 16px; padding: 5px 10px;")
    self.free_input.returnPressed.connect(self.check_free_text_answer)

    self.submit_btn = QPushButton("Submit")
    self.submit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.submit_btn.setMinimumHeight(45)
    self.submit_btn.clicked.connect(self.check_free_text_answer)

    free_text_layout.addWidget(self.free_input)
    free_text_layout.addWidget(self.submit_btn)
    quiz_layout.addWidget(self.free_text_widget)

    self.back_quiz_btn = QPushButton("Back to Quiz")
    self.back_quiz_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.back_quiz_btn.clicked.connect(self.show_quiz_view)

    # --- Page 1: Table View (Editable for live database updates) ---
    self.table_page = QWidget()
    table_layout = QVBoxLayout(self.table_page)
    self.table = QTableWidget()
    self.table.setColumnCount(3)
    self.table.setHorizontalHeaderLabels(["Word", "Translation", "Tag"])
    self.table.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )

    self.is_updating_table = False
    self.table.itemChanged.connect(self.on_table_item_changed)

    table_layout.addWidget(self.table)
    table_layout.addWidget(self.back_quiz_btn)

    self.stack.addWidget(self.quiz_page)
    self.stack.addWidget(self.table_page)

    self.kb_graphic_widget = KeyboardGraphicWidget(self)
    self.kb_graphic_widget.hide()
    main_layout.addWidget(self.kb_graphic_widget)

    bottom_layout = QHBoxLayout()
    bottom_layout.addStretch()
    self.kb_toggle_btn = QPushButton("Keyboard Layout Graphic")
    self.kb_toggle_btn.setCheckable(True)
    self.kb_toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.kb_toggle_btn.clicked.connect(self.toggle_keyboard_layout_display)
    bottom_layout.addWidget(self.kb_toggle_btn)
    main_layout.addLayout(bottom_layout)

    self.kb_timer = QTimer(self)
    self.kb_timer.setInterval(1000)
    self.kb_timer.timeout.connect(self.update_keyboard_layout_info)

    self.current_mode = "4-Words"
    self.free_text_widget.hide()

    self.is_dark_mode = False
    self.apply_theme()

  def keyPressEvent(self, event):
    """Listens for the ESC key when the words table view is displayed."""
    if event.key() == Qt.Key.Key_Escape and self.stack.currentIndex() == 1:
      self.show_quiz_view()
    else:
      super().keyPressEvent(event)

  def toggle_floating_menu(self):
    if self.menu_just_closed:
      self.menu_just_closed = False
      return

    if self.cloud_menu and self.cloud_menu.isVisible():
      self.cloud_menu.close()
      return

    actions = [
        ("add new word", self.open_add_window),
        ("bulk add words", self.open_bulk_add_window),
        ("delete words", self.open_delete_window),
        ("show words", self.show_words_view),
        ("export database", self.export_database),
    ]
    self.cloud_menu = FloatingCloudMenu(
        actions,
        self,
        is_dark_mode=self.is_dark_mode,
        on_close=self.on_menu_closed_callback,
    )

    self.animate_menu_icon("▲")

    btn_pos = self.menu_btn.mapToGlobal(self.menu_btn.rect().bottomLeft())
    self.cloud_menu.move(btn_pos.x(), btn_pos.y() + 6)
    self.cloud_menu.show()

  def on_menu_closed_callback(self):
    self.menu_just_closed = True
    QTimer.singleShot(150, lambda: setattr(self, "menu_just_closed", False))
    self.animate_menu_icon("▼")

  def animate_menu_icon(self, target_text):
    self.menu_anim_effect = QGraphicsOpacityEffect(self.menu_btn)
    self.menu_btn.setGraphicsEffect(self.menu_anim_effect)

    self.anim_fade_out = QPropertyAnimation(
        self.menu_anim_effect, b"opacity"
    )
    self.anim_fade_out.setDuration(90)
    self.anim_fade_out.setStartValue(1.0)
    self.anim_fade_out.setEndValue(0.0)
    self.anim_fade_out.setEasingCurve(QEasingCurve.Type.InExpo)

    def swap_text_and_fade_in():
      self.menu_btn.setText(target_text)
      self.anim_fade_in.start()

    self.anim_fade_out.finished.connect(swap_text_and_fade_in)

    self.anim_fade_in = QPropertyAnimation(
        self.menu_anim_effect, b"opacity"
    )
    self.anim_fade_in.setDuration(90)
    self.anim_fade_in.setStartValue(0.0)
    self.anim_fade_in.setEndValue(1.0)
    self.anim_fade_in.setEasingCurve(QEasingCurve.Type.OutExpo)

    self.anim_fade_out.start()

  def on_table_item_changed(self, item):
    if self.is_updating_table:
      return

    row = item.row()
    word_item = self.table.item(row, 0)
    trans_item = self.table.item(row, 1)
    tag_item = self.table.item(row, 2)

    if not word_item or not trans_item or not tag_item:
      return

    row_id = word_item.data(Qt.ItemDataRole.UserRole)
    if row_id is None:
      return

    word = word_item.text().strip()
    translation = trans_item.text().strip()
    tag = tag_item.text().strip() or "General"

    if not word or not translation:
      return

    try:
      conn = sqlite3.connect(self.db_path)
      cursor = conn.cursor()
      cursor.execute(
          "UPDATE vocabulary SET word = ?, translation = ?, tag = ? WHERE id ="
          " ?",
          (word, translation, tag, row_id),
      )
      conn.commit()
      conn.close()
      self.active_tags = self.get_all_tags()
    except Exception as e:
      QMessageBox.critical(
          self, "Database Error", f"Failed to update entry: {e}"
      )

  def toggle_keyboard_layout_display(self, checked):
    if checked:
      self.kb_graphic_widget.show()
      self.update_keyboard_layout_info()
      self.kb_timer.start()
    else:
      self.kb_timer.stop()
      self.kb_graphic_widget.hide()

  def update_keyboard_layout_info(self):
    if not self.kb_toggle_btn.isChecked():
      return
    lang_id = self.get_active_language_id_ctypes()
    self.kb_graphic_widget.set_language(lang_id)

  def get_active_language_id_ctypes(self):
    if platform.system() == "Windows":
      try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        thread_id = user32.GetWindowThreadProcessId(hwnd, 0)
        hkl = user32.GetKeyboardLayout(thread_id)
        return hkl & 0xFFFF
      except Exception:
        return 0x0409
    else:
      return 0x0409

  def toggle_quiz_mode(self):
    if self.current_mode == "4-Words":
      self.current_mode = "free text"
      self.mode_btn.setText("Mode: Free Text")
      self.choices_widget.hide()
      self.free_text_widget.show()
    else:
      self.current_mode = "4-Words"
      self.mode_btn.setText("Mode: 4-Words")
      self.free_text_widget.hide()
      self.choices_widget.show()
    self.load_quiz_question()

  def load_quiz_question(self):
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()

    if self.active_tags:
      placeholders = ",".join(["?"] * len(self.active_tags))
      cursor.execute(
          f"SELECT word, translation, tag FROM vocabulary WHERE tag IN"
          f" ({placeholders})",
          tuple(self.active_tags),
      )
    else:
      cursor.execute("SELECT word, translation, tag FROM vocabulary WHERE 1=0")

    self.all_vocab = cursor.fetchall()
    conn.close()

    if not self.all_vocab:
      self.prompt_label.setText(
          "No vocabulary found for active tags!\nPlease check 'Filter Tags' or"
          " add words."
      )
      self.choices_widget.hide()
      self.free_text_widget.hide()
      return

    self.current_target = random.choice(self.all_vocab)
    word, translation, tag = self.current_target

    if self.current_mode == "4-Words":
      if len(self.all_vocab) < 4:
        self.prompt_label.setText(
            "Please add at least 4 words\nmatching active tags to use 4-Words"
            " mode."
        )
        self.choices_widget.hide()
        return

      self.choices_widget.show()
      self.free_text_widget.hide()
      self.prompt_label.setText(f"Translate: {word}")

      incorrects = [t for w, t, g in self.all_vocab if t != translation]
      sampled_incorrects = random.sample(
          incorrects, min(3, len(incorrects))
      )
      choices = sampled_incorrects + [translation]
      random.shuffle(choices)

      for i, btn in enumerate(self.choice_buttons):
        btn.setText(choices[i])
        btn.setEnabled(True)
        if self.is_dark_mode:
          btn.setStyleSheet(
              "font-size: 16px; background-color: #2d2d2d; color: #d4d4d4;"
              " border: 1px solid #3f3f3f; border-radius: 6px;"
          )
        else:
          btn.setStyleSheet(
              "font-size: 16px; background-color: #ffffff; color: #212529;"
              " border: 1px solid #ced4da; border-radius: 6px;"
          )

    else:
      self.free_text_widget.show()
      self.choices_widget.hide()
      self.prompt_label.setText(f"Translate: {word}")
      self.free_input.clear()
      self.free_input.setEnabled(True)
      if self.is_dark_mode:
        self.free_input.setStyleSheet(
            "font-size: 16px; padding: 5px 10px; background-color: #2d2d2d;"
            " color: #d4d4d4; border: 1px solid #3f3f3f; border-radius: 6px;"
        )
      else:
        self.free_input.setStyleSheet(
            "font-size: 16px; padding: 5px 10px; background-color: #ffffff;"
            " color: #212529; border: 1px solid #ced4da; border-radius: 6px;"
        )
      self.free_input.setFocus()

  def check_4_words_answer(self, clicked_btn):
    correct_translation = self.current_target[1]
    chosen_text = clicked_btn.text()

    for btn in self.choice_buttons:
      btn.setEnabled(False)

    if chosen_text == correct_translation:
      clicked_btn.setStyleSheet(
          "font-size: 16px; background-color: #28a745; color: white; border:"
          " none; border-radius: 6px; font-weight: bold;"
      )
    else:
      clicked_btn.setStyleSheet(
          "font-size: 16px; background-color: #dc3545; color: white; border:"
          " none; border-radius: 6px; font-weight: bold;"
      )
      for btn in self.choice_buttons:
        if btn.text() == correct_translation:
          btn.setStyleSheet(
              "font-size: 16px; background-color: #28a745; color: white;"
              " border: none; border-radius: 6px; font-weight: bold;"
          )

    QTimer.singleShot(1200, self.load_quiz_question)

  def check_free_text_answer(self):
    if not self.all_vocab:
      return

    user_ans = self.free_input.text().strip().lower()
    correct_ans = self.current_target[1].strip().lower()

    self.free_input.setEnabled(False)

    if user_ans == correct_ans:
      self.free_input.setStyleSheet(
          "font-size: 16px; padding: 5px 10px; background-color: #d4edda; color:"
          " #155724; border: 1px solid #28a745; border-radius: 6px;"
          " font-weight: bold;"
      )
    else:
      self.free_input.setStyleSheet(
          "font-size: 16px; padding: 5px 10px; background-color: #f8d7da; color:"
          " #721c24; border: 1px solid #dc3545; border-radius: 6px;"
          " font-weight: bold;"
      )
      self.free_input.setText(
          f"{self.free_input.text()} (Correct: {self.current_target[1]})"
      )

    QTimer.singleShot(1500, self.load_quiz_question)

  def show_words_view(self):
    self.is_updating_table = True
    self.table.setRowCount(0)
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT id, word, translation, tag FROM vocabulary")
    rows = cursor.fetchall()
    conn.close()

    for row_idx, (row_id, word, translation, tag) in enumerate(rows):
      self.table.insertRow(row_idx)

      item_word = QTableWidgetItem(word)
      item_word.setData(Qt.ItemDataRole.UserRole, row_id)
      item_trans = QTableWidgetItem(translation)
      item_tag = QTableWidgetItem(tag)

      self.table.setItem(row_idx, 0, item_word)
      self.table.setItem(row_idx, 1, item_trans)
      self.table.setItem(row_idx, 2, item_tag)

    self.is_updating_table = False
    self.stack.setCurrentIndex(1)

  def show_quiz_view(self):
    self.load_quiz_question()
    self.stack.setCurrentIndex(0)

  def open_add_window(self):
    dialog = AddWordDialog(self.db_path, self)
    if dialog.exec():
      self.active_tags = self.get_all_tags()
      self.load_quiz_question()

  def open_bulk_add_window(self):
    dialog = BulkAddDialog(self.db_path, self)
    if dialog.exec():
      self.active_tags = self.get_all_tags()
      self.load_quiz_question()

  def open_tag_filter_window(self):
    dialog = TagFilterDialog(self.db_path, self.active_tags, self)
    if dialog.exec():
      self.active_tags = dialog.active_tags
      self.load_quiz_question()

  def open_delete_window(self):
    dialog = DeleteDialog(self.db_path, self)
    if dialog.exec():
      self.active_tags = self.get_all_tags()
      self.load_quiz_question()

  def export_database(self):
    file_path, _ = QFileDialog.getSaveFileName(
        self,
        "Export Database as JSON",
        os.path.join(
            os.path.dirname(self.db_path), "kolearn_vocab_export.json"
        ),
        "JSON Files (*.json);;All Files (*)",
    )
    if not file_path:
      return

    try:
      conn = sqlite3.connect(self.db_path)
      cursor = conn.cursor()
      cursor.execute("SELECT word, translation, tag FROM vocabulary")
      rows = cursor.fetchall()
      conn.close()

      vocab_list = [{"word": w, "translation": t, "tag": g} for w, t, g in rows]
      export_data = {
          "total_entries": len(vocab_list),
          "vocabulary": vocab_list,
      }

      with open(file_path, "w", encoding="utf-8") as f:
        json.dump(export_data, f, ensure_ascii=False, indent=4)

      QMessageBox.information(
          self,
          "Success",
          f"Successfully exported {len(vocab_list)} entries to:\n{file_path}",
      )
    except Exception as e:
      QMessageBox.critical(
          self, "Export Error", f"Failed to export database: {e}"
      )

  def toggle_theme(self):
    self.is_dark_mode = not self.is_dark_mode
    self.apply_theme()
    self.kb_graphic_widget.set_dark_mode(self.is_dark_mode)
    if self.stack.currentIndex() == 0:
      self.load_quiz_question()

  def apply_theme(self):
    if self.is_dark_mode:
      self.theme_btn.setText("☀️")
      self.theme_btn.setToolTip("Switch to Light Mode")
      self.setStyleSheet("""
                QWidget {
                    background-color: #1e1e1e;
                    color: #d4d4d4;
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                }
                QGroupBox {
                    border: 1px solid #3f3f3f;
                    border-radius: 6px;
                    margin-top: 10px;
                    padding-top: 10px;
                    font-weight: bold;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 3px;
                }
                QLineEdit, QComboBox, QTextEdit {
                    background-color: #2d2d2d;
                    color: #d4d4d4;
                    border: 1px solid #3f3f3f;
                    padding: 8px 12px;
                    border-radius: 6px;
                }
                QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
                    border: 1px solid #007acc;
                }
                QPushButton {
                    background-color: #007acc;
                    color: white;
                    border: none;
                    padding: 8px 18px;
                    border-radius: 6px;
                    font-weight: bold;
                    font-size: 14px;
                }
                QPushButton:hover {
                    background-color: #0098ff;
                }
                QPushButton#MenuButton {
                    font-size: 16px;
                    font-weight: bold;
                    text-align: center;
                    padding: 0px;
                }
                QTableWidget {
                    background-color: #252526;
                    color: #d4d4d4;
                    gridline-color: #3f3f3f;
                    border: 1px solid #3f3f3f;
                    border-radius: 6px;
                }
                QHeaderView::section {
                    background-color: #2d2d2d;
                    color: #d4d4d4;
                    padding: 8px;
                    border: 1px solid #3f3f3f;
                    font-weight: bold;
                }
                QTableCornerButton::section {
                    background-color: #2d2d2d;
                    border: 1px solid #3f3f3f;
                    qproperty-text: "◢";
                    color: #888888;
                }
            """)
    else:
      self.theme_btn.setText("🌙")
      self.theme_btn.setToolTip("Switch to Dark Mode")
      self.setStyleSheet("""
                QWidget {
                    background-color: #f8f9fa;
                    color: #212529;
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                }
                QGroupBox {
                    border: 1px solid #ced4da;
                    border-radius: 6px;
                    margin-top: 10px;
                    padding-top: 10px;
                    font-weight: bold;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 3px;
                }
                QLineEdit, QComboBox, QTextEdit {
                    background-color: #ffffff;
                    color: #212529;
                    border: 1px solid #ced4da;
                    padding: 8px 12px;
                    border-radius: 6px;
                }
                QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
                    border: 1px solid #0071e3;
                }
                QPushButton {
                    background-color: #0071e3;
                    color: white;
                    border: none;
                    padding: 8px 18px;
                    border-radius: 6px;
                    font-weight: bold;
                    font-size: 14px;
                }
                QPushButton:hover {
                    background-color: #0077ed;
                }
                QPushButton#MenuButton {
                    font-size: 16px;
                    font-weight: bold;
                    text-align: center;
                    padding: 0px;
                }
                QTableWidget {
                    background-color: #ffffff;
                    color: #212529;
                    gridline-color: #dee2e6;
                    border: 1px solid #ced4da;
                    border-radius: 6px;
                }
                QHeaderView::section {
                    background-color: #e9ecef;
                    color: #212529;
                    padding: 8px;
                    border: 1px solid #ced4da;
                    font-weight: bold;
                }
                QTableCornerButton::section {
                    background-color: #e9ecef;
                    border: 1px solid #ced4da;
                    qproperty-text: "◢";
                    color: #6c757d;
                }
            """)


if __name__ == "__main__":
  app = QApplication(sys.argv)
  window = VocabApp()
  window.show()
  sys.exit(app.exec())