"""Vocabulary management and tag-filter dialogs."""

from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QScrollArea, QTextEdit, QVBoxLayout, QWidget,
)

from .config import HEADING_QSS, INSERT_SQL, YES, YES_NO
from .helpers import make_button, parse_line

class BaseDialog(QDialog):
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
    entries = list(filter(None, map(parse_line, text.splitlines())))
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
  def __init__(self, conn, active_tags, parent=None):
    super().__init__(conn, parent, "Filter Quiz Tags", "Select Active Quiz Tags", (350, 400))
    self.active_tags = active_tags
    active = set(active_tags)

    content = QWidget()
    content_layout = QVBoxLayout(content)
    tags = [r[0] for r in conn.execute("SELECT DISTINCT tag FROM vocabulary ORDER BY tag")]
    if not tags:
      content_layout.addWidget(QLabel("No tags found in database."))
    self.checkboxes = {}
    for tag in tags:
      cb = self.checkboxes[tag] = QCheckBox(tag)
      cb.setChecked(tag in active)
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

