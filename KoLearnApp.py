import os
import sqlite3
import sys
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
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
    self.load_vocab()

  def init_db(self):
    data_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "data"
    )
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
            translation TEXT NOT NULL
        )
    """
    )
    conn.commit()
    conn.close()

  def init_ui(self):
    self.setWindowTitle("Vocabulary Manager")
    self.resize(700, 500)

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

    # Action Buttons Layout (Requirement 2 & Requirement 3)
    action_layout = QHBoxLayout()

    self.open_add_btn = QPushButton("add new word")
    self.open_add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.open_add_btn.clicked.connect(self.open_add_window)

    self.open_delete_btn = QPushButton("Delete Options")
    self.open_delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.open_delete_btn.clicked.connect(self.open_delete_window)

    action_layout.addWidget(self.open_add_btn)
    action_layout.addWidget(self.open_delete_btn)
    main_layout.addLayout(action_layout)

    # Vocabulary Table View
    self.table = QTableWidget()
    self.table.setColumnCount(2)
    self.table.setHorizontalHeaderLabels(["Word", "Translation"])
    self.table.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )
    main_layout.addWidget(self.table)

    # Default Theme State (Light Mode)
    self.is_dark_mode = False
    self.apply_theme()

  def load_vocab(self):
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

  def open_add_window(self):
    """Requirement 2: Opens a separate window to add new vocabulary."""
    dialog = AddWordDialog(self.db_path, self)
    if dialog.exec():
      self.load_vocab()

  def open_delete_window(self):
    """Requirement 3: Opens a separate window to choose deletion type."""
    dialog = DeleteDialog(self.db_path, self)
    if dialog.exec():
      self.load_vocab()

  def toggle_theme(self):
    """Requirement 1: Toggles mode and updates icon symbol."""
    self.is_dark_mode = not self.is_dark_mode
    self.apply_theme()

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