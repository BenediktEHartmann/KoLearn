import ctypes
import os
import platform
import random
import sqlite3
import sys
from PyQt6.QtCore import Qt, QRect, QTimer
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class AddWordDialog(QDialog):
  """Secondary window to add new vocabulary."""

  def __init__(self, db_path, parent=None):
    super().__init__(parent)
    self.db_path = db_path
    self.init_ui()

  def init_ui(self):
    self.setWindowTitle("Add New Vocabulary")
    self.resize(350, 200)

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

    self.add_btn = QPushButton("add new word")
    self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.add_btn.clicked.connect(self.save_word)
    layout.addWidget(self.add_btn)

  def save_word(self):
    word = self.word_input.text().strip()
    translation = self.trans_input.text().strip()

    if not word or not translation:
      QMessageBox.warning(
          self, "Warning", "Please fill in both word and translation fields."
      )
      return

    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO vocabulary (word, translation) VALUES (?, ?)",
        (word, translation),
    )
    conn.commit()
    conn.close()

    self.accept()


class BulkAddDialog(QDialog):
  """Secondary window to add multiple vocabulary words in bulk."""

  def __init__(self, db_path, parent=None):
    super().__init__(parent)
    self.db_path = db_path
    self.init_ui()

  def init_ui(self):
    self.setWindowTitle("Bulk Add Vocabulary")
    self.resize(480, 380)

    layout = QVBoxLayout(self)
    layout.setContentsMargins(20, 20, 20, 20)
    layout.setSpacing(12)

    title = QLabel("Bulk Add Words")
    title.setStyleSheet("font-size: 16px; font-weight: bold;")
    layout.addWidget(title)

    instructions = QLabel(
        "Enter word and translation pairs, one per line.\n"
        "Supported formats: word,translation  OR  word - translation  OR  "
        "word\ttranslation"
    )
    instructions.setStyleSheet("font-size: 12px; color: gray;")
    layout.addWidget(instructions)

    self.text_edit = QTextEdit()
    self.text_edit.setPlaceholderText(
        "apple, apfel\nhouse - haus\ndog\tHund\ncat, katze"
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

      # Try different separators: comma, tab, hyphen surrounded by spaces
      parts = None
      for sep in [",", "\t", " - ", " – "]:
        if sep in line:
          parts = line.split(sep, 1)
          break
      if not parts and "-" in line:
        parts = line.split("-", 1)

      if parts and len(parts) == 2:
        word = parts[0].strip()
        translation = parts[1].strip()
        if word and translation:
          entries_to_insert.append((word, translation))

    if not entries_to_insert:
      QMessageBox.warning(
          self,
          "Warning",
          "No valid word pairs found. Please check your format (e.g."
          " word,translation).",
      )
      return

    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.executemany(
        "INSERT INTO vocabulary (word, translation) VALUES (?, ?)",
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


class DeleteDialog(QDialog):
  """Secondary window to handle single or total vocabulary deletion."""

  def __init__(self, db_path, parent=None):
    super().__init__(parent)
    self.db_path = db_path
    self.init_ui()

  def init_ui(self):
    self.setWindowTitle("Delete Vocabulary Options")
    self.resize(400, 300)

    layout = QVBoxLayout(self)
    layout.setContentsMargins(20, 20, 20, 20)
    layout.setSpacing(15)

    title = QLabel("Manage Deletion")
    title.setStyleSheet("font-size: 16px; font-weight: bold;")
    layout.addWidget(title)

    # Section 1: Delete Specific Word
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

    # Section 2: Delete All Entries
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
    cursor.execute("SELECT id, word, translation FROM vocabulary")
    self.words_data = cursor.fetchall()
    conn.close()

    for row_id, word, trans in self.words_data:
      self.word_combo.addItem(f"{word} — {trans}", row_id)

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


class KeyboardGraphicWidget(QWidget):
  """Custom graphical widget displaying keyboard key assignments."""

  def __init__(self, parent=None, is_dark_mode=False):
    super().__init__(parent)
    self.is_dark_mode = is_dark_mode
    self.lang_id = 0x0409  # Default US English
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

    # Determine keyboard layout based on language ID
    if self.lang_id == 0x0407:  # German
      row2 = ["Q", "W", "E", "R", "T", "Z", "U", "I", "O", "P", "Ü"]
      row3 = ["A", "S", "D", "F", "G", "H", "J", "K", "L", "Ö", "Ä"]
      row4 = ["Y", "X", "C", "V", "B", "N", "M"]
      layout_name = "German (QWERTZ Layout)"
    elif self.lang_id == 0x040C:  # French
      row2 = ["A", "Z", "E", "R", "T", "Y", "U", "I", "O", "P"]
      row3 = ["Q", "S", "D", "F", "G", "H", "J", "K", "L", "M"]
      row4 = ["W", "X", "C", "V", "B", "N"]
      layout_name = "French (AZERTY Layout)"
    elif self.lang_id == 0x0412:  # Korean (2-Beolsik Layout with Hangul characters)
      row2 = ["ㅂ", "ㅈ", "ㄷ", "ㄱ", "ㅅ", "ㅛ", "ㅕ", "ㅑ", "ㅐ", "ㅔ"]
      row3 = ["ㅁ", "ㄴ", "ㅇ", "ㄹ", "ㅎ", "ㅗ", "ㅓ", "ㅏ", "ㅣ"]
      row4 = ["ㅋ", "ㅌ", "ㅊ", "ㅍ", "ㅠ", "ㅜ", "ㅡ"]
      layout_name = "Korean (2-Beolsik Hangul Layout)"
    else:  # US / English / Default
      row2 = ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"]
      row3 = ["A", "S", "D", "F", "G", "H", "J", "K", "L"]
      row4 = ["Z", "X", "C", "V", "B", "N", "M"]
      layout_name = "English (QWERTY Layout)"

    # Title indicator
    painter.setPen(title_color)
    painter.setFont(QFont("Arial", 10, QFont.Weight.Bold))
    painter.drawText(
        10, 18, f"Active Keyboard Key Assignment: {layout_name}"
    )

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

        # Draw keycap background
        painter.setBrush(key_bg)
        painter.setPen(key_border)
        painter.drawRoundedRect(rect, 4, 4)

        # Draw key text
        painter.setPen(text_color)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, key)


class VocabApp(QWidget):

  def __init__(self):
    super().__init__()
    self.init_db()
    self.init_ui()
    self.load_quiz_question()

  def init_db(self):
    # Requirements 8 & 9: Create 'data' folder relative to execution path if missing
    data_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "data"
    )
    if not os.path.exists(data_dir):
      os.makedirs(data_dir)

    # Requirements 5 & 6: SQLite3 library and 'vocab.db' database name
    self.db_path = os.path.join(data_dir, "vocab.db")
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS vocabulary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT NOT NULL,
            translation TEXT NOT NULL
        )
    """
    )
    conn.commit()
    conn.close()

  def init_ui(self):
    self.setWindowTitle("KoLearn")
    self.resize(780, 620)

    main_layout = QVBoxLayout(self)
    main_layout.setContentsMargins(25, 25, 25, 25)
    main_layout.setSpacing(15)

    # Top Bar (Title & Theme Switcher Icon)
    top_layout = QHBoxLayout()
    title_label = QLabel("KoLearn")
    title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
    top_layout.addWidget(title_label)

    top_layout.addStretch()

    # Requirement 1: Moon/Sun icon toggle button
    self.theme_btn = QPushButton("🌙")
    self.theme_btn.setToolTip("Switch to Dark Mode")
    self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.theme_btn.setFixedSize(40, 40)
    self.theme_btn.setStyleSheet(
        "font-size: 18px; border-radius: 20px; border: 1px solid #ced4da;"
    )
    self.theme_btn.clicked.connect(self.toggle_theme)
    top_layout.addWidget(self.theme_btn)
    main_layout.addLayout(top_layout)

    # Action Buttons Bar
    action_layout = QHBoxLayout()

    self.open_add_btn = QPushButton("add new word")
    self.open_add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.open_add_btn.clicked.connect(self.open_add_window)

    self.open_bulk_btn = QPushButton("bulk add words")
    self.open_bulk_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.open_bulk_btn.clicked.connect(self.open_bulk_add_window)

    self.open_delete_btn = QPushButton("Delete Options")
    self.open_delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.open_delete_btn.clicked.connect(self.open_delete_window)

    # Requirement 12: "show words" button to display table
    self.show_words_btn = QPushButton("show words")
    self.show_words_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.show_words_btn.clicked.connect(self.show_words_view)

    # Requirement 13: Button to toggle quiz mode between "4-Words" and "free text"
    self.mode_btn = QPushButton("Mode: 4-Words")
    self.mode_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.mode_btn.clicked.connect(self.toggle_quiz_mode)

    action_layout.addWidget(self.open_add_btn)
    action_layout.addWidget(self.open_bulk_btn)
    action_layout.addWidget(self.open_delete_btn)
    action_layout.addWidget(self.show_words_btn)
    action_layout.addWidget(self.mode_btn)
    main_layout.addLayout(action_layout)

    # Central Stacked Widget (Page 0: Quiz View, Page 1: Table View)
    self.stack = QStackedWidget()
    main_layout.addWidget(self.stack)

    # --- Page 0: Quiz View ---
    self.quiz_page = QWidget()
    quiz_layout = QVBoxLayout(self.quiz_page)
    quiz_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
    quiz_layout.setSpacing(20)

    self.prompt_label = QLabel("Loading question...")
    self.prompt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    self.prompt_label.setStyleSheet("font-size: 24px; font-weight: bold;")
    quiz_layout.addWidget(self.prompt_label)

    # Sub-container for 4-Words buttons layout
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

    # Sub-container for Free Text layout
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

    # Back to Quiz button (visible when viewing table)
    self.back_quiz_btn = QPushButton("Back to Quiz")
    self.back_quiz_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.back_quiz_btn.clicked.connect(self.show_quiz_view)

    # --- Page 1: Table View ---
    self.table_page = QWidget()
    table_layout = QVBoxLayout(self.table_page)
    self.table = QTableWidget()
    self.table.setColumnCount(2)
    self.table.setHorizontalHeaderLabels(["Word", "Translation"])
    self.table.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )
    table_layout.addWidget(self.table)
    table_layout.addWidget(self.back_quiz_btn)

    self.stack.addWidget(self.quiz_page)  # Index 0
    self.stack.addWidget(self.table_page)  # Index 1

    # Keyboard graphic widget displayed at the bottom, below quiz
    self.kb_graphic_widget = KeyboardGraphicWidget(self)
    self.kb_graphic_widget.hide()
    main_layout.addWidget(self.kb_graphic_widget)

    # Button in the bottom right corner of the screen
    bottom_layout = QHBoxLayout()
    bottom_layout.addStretch()
    self.kb_toggle_btn = QPushButton("Keyboard Layout Graphic")
    self.kb_toggle_btn.setCheckable(True)
    self.kb_toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.kb_toggle_btn.clicked.connect(self.toggle_keyboard_layout_display)
    bottom_layout.addWidget(self.kb_toggle_btn)
    main_layout.addLayout(bottom_layout)

    # Timer for live tracking of keyboard layout via ctypes
    self.kb_timer = QTimer(self)
    self.kb_timer.setInterval(1000)
    self.kb_timer.timeout.connect(self.update_keyboard_layout_info)

    # Default State Settings (Requirement 13: Automatically start with "4-Words")
    self.current_mode = "4-Words"
    self.free_text_widget.hide()

    # Default Theme State (Light Mode)
    self.is_dark_mode = False
    self.apply_theme()

  def toggle_keyboard_layout_display(self, checked):
    """Toggles keyboard graphic display using ctypes."""
    if checked:
      self.kb_graphic_widget.show()
      self.update_keyboard_layout_info()
      self.kb_timer.start()
    else:
      self.kb_timer.stop()
      self.kb_graphic_widget.hide()

  def update_keyboard_layout_info(self):
    """Retrieves active keyboard language layout via ctypes."""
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
      return 0x0409  # Default fallback for non-Windows platforms

  def toggle_quiz_mode(self):
    """Switch between '4-Words' and 'free text' modes."""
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
    """Loads a random question from the database based on active mode."""
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT word, translation FROM vocabulary")
    self.all_vocab = cursor.fetchall()
    conn.close()

    if not self.all_vocab:
      self.prompt_label.setText(
          "No vocabulary found!\nPlease click 'add new word' or 'bulk add"
          " words'."
      )
      self.choices_widget.hide()
      self.free_text_widget.hide()
      return

    self.current_target = random.choice(self.all_vocab)
    word, translation = self.current_target

    if self.current_mode == "4-Words":
      if len(self.all_vocab) < 4:
        self.prompt_label.setText(
            "Please add at least 4 words\nto use 4-Words mode."
        )
        self.choices_widget.hide()
        return

      self.choices_widget.show()
      self.free_text_widget.hide()
      self.prompt_label.setText(f"Translate: {word}")

      incorrects = [
          t for w, t in self.all_vocab if t != translation
      ]  # noqa: E741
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
    """Checks answer for 4-Words and colors button green/red."""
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
    """Checks answer for free text and colors QLineEdit green/red."""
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
    """Displays the database entries in the table view."""
    self.table.setRowCount(0)
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT word, translation FROM vocabulary")
    rows = cursor.fetchall()
    conn.close()

    for row_idx, (word, translation) in enumerate(rows):
      self.table.insertRow(row_idx)
      self.table.setItem(row_idx, 0, QTableWidgetItem(word))
      self.table.setItem(row_idx, 1, QTableWidgetItem(translation))

    self.stack.setCurrentIndex(1)

  def show_quiz_view(self):
    """Switches back to the quiz view."""
    self.load_quiz_question()
    self.stack.setCurrentIndex(0)

  def open_add_window(self):
    dialog = AddWordDialog(self.db_path, self)
    if dialog.exec():
      self.load_quiz_question()

  def open_bulk_add_window(self):
    dialog = BulkAddDialog(self.db_path, self)
    if dialog.exec():
      self.load_quiz_question()

  def open_delete_window(self):
    dialog = DeleteDialog(self.db_path, self)
    if dialog.exec():
      self.load_quiz_question()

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
                    padding: 8px 16px;
                    border-radius: 6px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #0098ff;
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
                    padding: 8px 16px;
                    border-radius: 6px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #0077ed;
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
            """)


if __name__ == "__main__":
  app = QApplication(sys.argv)
  window = VocabApp()
  window.show()
  sys.exit(app.exec())