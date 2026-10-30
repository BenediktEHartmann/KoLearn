import os
import sqlite3
import sys
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class VocabApp(QWidget):

  def __init__(self):
    super().__init__()
    self.init_db()
    self.init_ui()
    self.load_vocab()

  def init_db(self):
    """Initializes the SQLite database inside the './data' relative folder."""
    # Requirements 8 & 9: Create 'data' folder relative to execution path if missing
    data_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "data"
    )
    if not os.path.exists(data_dir):
      os.makedirs(data_dir)

    # Requirements 5 & 6: SQLite3 library and 'vocab.db' database name
    db_path = os.path.join(data_dir, "vocab.db")
    self.conn = sqlite3.connect(db_path)
    self.cursor = self.conn.cursor()

    # Create table if it doesn't exist
    self.cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS vocabulary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT NOT NULL,
            translation TEXT NOT NULL
        )
        """
    )
    self.conn.commit()

  def init_ui(self):
    """Builds the modern user interface."""
    self.setWindowTitle("Vocabulary Manager")
    self.resize(650, 500)

    main_layout = QVBoxLayout(self)
    main_layout.setContentsMargins(25, 25, 25, 25)
    main_layout.setSpacing(15)

    # Top Bar (Title & Theme Switcher)
    top_layout = QHBoxLayout()
    title_label = QLabel("Vocabulary Manager")
    title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
    top_layout.addWidget(title_label)

    top_layout.addStretch()

    # Requirement 2: Option to choose between dark and light mode
    self.theme_btn = QPushButton("Switch to Dark Mode")
    self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.theme_btn.clicked.connect(self.toggle_theme)
    top_layout.addWidget(self.theme_btn)
    main_layout.addLayout(top_layout)

    # Requirement 3 & 4: Manual vocabulary addition via button saying "add new word"
    form_layout = QHBoxLayout()
    self.word_input = QLineEdit()
    self.word_input.setPlaceholderText("Enter word...")
    self.trans_input = QLineEdit()
    self.trans_input.setPlaceholderText("Enter translation...")

    self.add_btn = QPushButton("add new word")
    self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    self.add_btn.clicked.connect(self.add_word)

    form_layout.addWidget(self.word_input)
    form_layout.addWidget(self.trans_input)
    form_layout.addWidget(self.add_btn)
    main_layout.addLayout(form_layout)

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
    """Requirement 7: Automatically reads 'vocab.db' on startup."""
    self.table.setRowCount(0)
    self.cursor.execute("SELECT word, translation FROM vocabulary")
    rows = self.cursor.fetchall()
    for row_idx, (word, translation) in enumerate(rows):
      self.table.insertRow(row_idx)
      self.table.setItem(row_idx, 0, QTableWidgetItem(word))
      self.table.setItem(row_idx, 1, QTableWidgetItem(translation))

  def add_word(self):
    """Inserts a new vocabulary entry into the database and refreshes the table."""
    word = self.word_input.text().strip()
    translation = self.trans_input.text().strip()

    if word and translation:
      self.cursor.execute(
          "INSERT INTO vocabulary (word, translation) VALUES (?, ?)",
          (word, translation),
      )
      self.conn.commit()
      self.word_input.clear()
      self.trans_input.clear()
      self.load_vocab()

  def toggle_theme(self):
    """Switches between modern light and dark style sheets."""
    self.is_dark_mode = not self.is_dark_mode
    self.apply_theme()

  def apply_theme(self):
    """Applies modern QSS styling for light or dark mode."""
    if self.is_dark_mode:
      self.theme_btn.setText("Switch to Light Mode")
      self.setStyleSheet("""
                QWidget {
                    background-color: #1e1e1e;
                    color: #d4d4d4;
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                }
                QLineEdit {
                    background-color: #2d2d2d;
                    color: #d4d4d4;
                    border: 1px solid #3f3f3f;
                    padding: 8px 12px;
                    border-radius: 6px;
                }
                QLineEdit:focus {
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
      self.theme_btn.setText("Switch to Dark Mode")
      self.setStyleSheet("""
                QWidget {
                    background-color: #f8f9fa;
                    color: #212529;
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                }
                QLineEdit {
                    background-color: #ffffff;
                    color: #212529;
                    border: 1px solid #ced4da;
                    padding: 8px 12px;
                    border-radius: 6px;
                }
                QLineEdit:focus {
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

  def closeEvent(self, event):
    """Ensures database connection closes cleanly on exit."""
    self.conn.close()
    event.accept()


if __name__ == "__main__":
  app = QApplication(sys.argv)
  window = VocabApp()
  window.show()
  sys.exit(app.exec())