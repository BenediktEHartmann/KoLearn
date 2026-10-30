import ctypes
import os
import platform
import random
import sqlite3
import sys
from PyQt6.QtCore import Qt, QTimer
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
    self.setWindowTitle("Vocabulary Manager & Quiz")
    self.resize(750, 600)

    main_layout = QVBoxLayout(self)
    main_layout.setContentsMargins(25, 25, 25, 25)
    main_layout.setSpacing(15)

    # Top Bar (Title & Theme Switcher Icon)
    top_layout = QHBoxLayout()
    title_label = QLabel("Vocabulary Manager")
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

    # Requirement 15: Keyboard layout display at the bottom of the program, below the current quiz
    self.kb_layout_label = QLabel("")
    self.kb_layout_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    self.kb_layout_label.setStyleSheet(
        "font-size: 13px; font-weight: bold; color: #007acc; padding: 4px;"
    )
    self.kb_layout_label.hide()
    main_layout.addWidget(self.kb_layout_label)

    # Requirement 16: Button to activate this added in the bottom right corner of the screen
    bottom_layout = QHBoxLayout()
    bottom_layout.addStretch()
    self.kb_toggle_btn = QPushButton("Keyboard Layout")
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
    """Requirements 14, 15, 16: Toggles keyboard layout display using ctypes."""
    if checked:
      self.kb_layout_label.show()
      self.update_keyboard_layout_info()
      self.kb_timer.start()
    else:
      self.kb_timer.stop()
      self.kb_layout_label.hide()

  def update_keyboard_layout_info(self):
    """Requirement 14: Retrieves active keyboard language layout using ctypes."""
    if not self.kb_toggle_btn.isChecked():
      return
    layout_text = self.get_active_keyboard_layout_ctypes()
    self.kb_layout_label.setText(layout_text)

  def get_active_keyboard_layout_ctypes(self):
    if platform.system() == "Windows":
      try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        thread_id = user32.GetWindowThreadProcessId(hwnd, 0)
        hkl = user32.GetKeyboardLayout(thread_id)
        lang_id = hkl & 0xFFFF

        buf = ctypes.create_unicode_buffer(9)
        user32.GetKeyboardLayoutNameW(buf)
        klid = buf.value

        lang_map = {
            0x0407: "German (Germany)",
            0x0409: "English (United States)",
            0x0809: "English (United Kingdom)",
            0x040c: "French (France)",
            0x040a: "Spanish (Spain)",
            0x0410: "Italian (Italy)",
        }
        lang_name = lang_map.get(lang_id, f"Language ID: 0x{lang_id:04x}")
        return f"Active Keyboard Layout: {lang_name} [KLID: {klid}]"
      except Exception as e:
        return f"ctypes layout error: {e}"
    else:
      return (
          "Keyboard Layout via ctypes (Active / Non-Windows fallback"
          " simulation)"
      )

  def toggle_quiz_mode(self):
    """Requirement 13: Switch between '4-Words' and 'free text' modes."""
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
          "No vocabulary found!\nPlease click 'add new word' to add entries."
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
    """Requirement 11.1: Checks answer for 4-Words and colors button green/red."""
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
    """Requirement 11.2: Checks answer for free text and colors QLineEdit green/red."""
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
    """Requirement 12: Displays the database entries in the table view."""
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

  def open_delete_window(self):
    dialog = DeleteDialog(self.db_path, self)
    if dialog.exec():
      self.load_quiz_question()

  def toggle_theme(self):
    self.is_dark_mode = not self.is_dark_mode
    self.apply_theme()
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
                QLineEdit, QComboBox {
                    background-color: #2d2d2d;
                    color: #d4d4d4;
                    border: 1px solid #3f3f3f;
                    padding: 8px 12px;
                    border-radius: 6px;
                }
                QLineEdit:focus, QComboBox:focus {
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
                QLineEdit, QComboBox {
                    background-color: #ffffff;
                    color: #212529;
                    border: 1px solid #ced4da;
                    padding: 8px 12px;
                    border-radius: 6px;
                }
                QLineEdit:focus, QComboBox:focus {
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