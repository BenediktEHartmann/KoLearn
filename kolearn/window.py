"""Main KoLearn application window and quiz behavior."""

import json
import os
import random
from functools import partial
from itertools import zip_longest

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QFileDialog, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMessageBox, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .config import (
    APP_QSS, BASE_PATH, DATA_DIR, FREE_TEXT, GOOD, HEADING_QSS, INPUT_PAD, QUIZ_MODES,
    REVERSE, THEMES, THEME_BTN_QSS,
)
from .database import open_db
from .dialogs import AddWordDialog, BulkAddDialog, DeleteDialog, TagFilterDialog
from .helpers import RIGHT_STYLE, WRONG_STYLE, field_style, make_button
from .widgets import CloudMenuButton, KeyboardGraphicWidget


class VocabApp(QWidget):
  def __init__(self):
    super().__init__()
    self.conn = open_db()
    self.active_tags = self.get_all_tags()
    self.quiz_mode = 0  # index into QUIZ_MODES
    self.is_dark_mode = False
    self.answer = None
    self.init_ui()
    self.load_quiz_question()

  def get_all_tags(self):
    rows = self.conn.execute("SELECT DISTINCT tag FROM vocabulary")
    return [r[0] for r in rows] or ["General"]

  def init_ui(self):
    self.setWindowTitle("KoLearn")
    self.resize(780, 620)
    icon_path = os.path.join(BASE_PATH, "icon.ico")
    if os.path.exists(icon_path):
      self.setWindowIcon(QIcon(icon_path))

    main = QVBoxLayout(self)
    main.setContentsMargins(25, 25, 25, 25)
    main.setSpacing(15)

    title = QLabel("KoLearn")
    title.setStyleSheet("font-size: 20px; font-weight: bold;")
    self.quiz_label = QLabel(f"Current quiz: {QUIZ_MODES[self.quiz_mode]}")
    self.quiz_label.setStyleSheet(HEADING_QSS)
    self.theme_btn = make_button("🌙", self.toggle_theme)
    self.theme_btn.setFixedSize(40, 40)
    self.theme_btn.setStyleSheet(THEME_BTN_QSS)

    # Three equally stretched columns keep the quiz label centered.
    header = QGridLayout()
    header.addWidget(title, 0, 0, Qt.AlignmentFlag.AlignLeft)
    header.addWidget(self.quiz_label, 0, 1, Qt.AlignmentFlag.AlignCenter)
    header.addWidget(self.theme_btn, 0, 2, Qt.AlignmentFlag.AlignRight)
    for col in range(3):
      header.setColumnStretch(col, 1)
    main.addLayout(header)

    self.mode_btn = CloudMenuButton(
        "Choose Quiz",
        [(name, partial(self.set_quiz_mode, m)) for m, name in enumerate(QUIZ_MODES)],
        self,
        height=42,
    )
    self.menu_btn = CloudMenuButton(
        "▼",
        [
            ("add new word", partial(self.open_dialog, AddWordDialog)),
            ("bulk add words", partial(self.open_dialog, BulkAddDialog)),
            ("delete words", partial(self.open_dialog, DeleteDialog)),
            ("show words", self.show_words_view),
            ("export database", self.export_database),
        ],
        self,
        open_text="▲",
        height=42,
    )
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

    # --- quiz page (visibility of the two answer widgets is set per question)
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

    # --- table page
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

  def keyPressEvent(self, event):
    if event.key() == Qt.Key.Key_Escape and self.stack.currentIndex() == 1:
      self.show_quiz_view()
    else:
      super().keyPressEvent(event)

  def open_dialog(self, dialog_cls):
    if dialog_cls(self.conn, self).exec():
      self.active_tags = self.get_all_tags()
      self.load_quiz_question()

  def open_tag_filter_window(self):
    dialog = TagFilterDialog(self.conn, self.active_tags, self)
    if dialog.exec():
      self.active_tags = dialog.active_tags
      self.load_quiz_question()

  def show_words_view(self):
    self.search_input.clear()
    self.load_table_data()
    self.stack.setCurrentIndex(1)

  def load_table_data(self):
    rows = self.conn.execute(
        "SELECT id, word, translation, tag FROM vocabulary"
    ).fetchall()
    self.table.blockSignals(True)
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
    table = self.table
    for row in range(table.rowCount()):
      items = (table.item(row, c) for c in range(3))
      table.setRowHidden(
          row, not any(i and query in i.text().lower() for i in items)
      )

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

  def toggle_keyboard_layout_display(self, checked):
    self.kb_graphic_widget.setVisible(checked)
    if checked:
      self.update_keyboard_layout_info()
      self.kb_timer.start()
    else:
      self.kb_timer.stop()

  def update_keyboard_layout_info(self):
    self.kb_graphic_widget.set_language(get_keyboard_lang_id())

  def set_quiz_mode(self, mode):
    self.quiz_mode = mode
    self.quiz_label.setText(f"Current quiz: {QUIZ_MODES[mode]}")
    # The quiz page is always rebuilt via load_quiz_question() when it is shown.
    if self.stack.currentIndex() == 0:
      self.load_quiz_question()

  def load_quiz_question(self):
    tags = tuple(self.active_tags)
    cond = f"tag IN ({','.join('?' * len(tags))})" if tags else "1"
    is_free = self.quiz_mode == FREE_TEXT

    # One query returns a random row plus the number of matching rows.
    row = self.conn.execute(
        "SELECT word, translation, COUNT(*) OVER () FROM vocabulary"
        f" WHERE {cond} ORDER BY RANDOM() LIMIT 1",
        tags,
    ).fetchone()

    self.answer = None
    if row is None or (row[2] < 4 and not is_free):
      self.prompt_label.setText(
          "No vocabulary found for active tags!\n"
          "Please check 'Filter Tags' or add words."
          if row is None
          else "Please add at least 4 words\n"
          "matching active tags to use choice modes."
      )
      self.choices_widget.hide()
      self.free_text_widget.hide()
      return

    word, translation, _ = row
    reverse = self.quiz_mode == REVERSE
    question, self.answer = (translation, word) if reverse else (word, translation)
    self.prompt_label.setText(f"{'Find word for' if reverse else 'Translate'}: {question}")
    self.choices_widget.setVisible(not is_free)
    self.free_text_widget.setVisible(is_free)

    t = self.theme
    normal = field_style(
        t["input"], t["fg"], f"1px solid {t['border']}",
        extra=INPUT_PAD if is_free else "",
    )
    if is_free:
      self.free_input.clear()
      self.free_input.setEnabled(True)
      self.free_input.setStyleSheet(normal)
      self.free_input.setFocus()
      return

    col = "word" if reverse else "translation"
    wrong = self.conn.execute(
        f"SELECT {col} FROM vocabulary WHERE {cond} AND {col} != ?"
        f" GROUP BY {col} ORDER BY RANDOM() LIMIT 3",
        (*tags, self.answer),
    ).fetchall()
    choices = [r[0] for r in wrong] + [self.answer]
    random.shuffle(choices)
    for btn, text in zip_longest(self.choice_buttons, choices):
      btn.setVisible(text is not None)
      if text is not None:
        btn.setText(text)
        btn.setEnabled(True)
        btn.setStyleSheet(normal)

  def check_4_words_answer(self, clicked):
    for btn in self.choice_buttons:
      btn.setEnabled(False)
      if btn.text() == self.answer:
        btn.setStyleSheet(RIGHT_STYLE)
    if clicked.text() != self.answer:
      clicked.setStyleSheet(WRONG_STYLE)
    QTimer.singleShot(1200, self.load_quiz_question)

  def check_free_text_answer(self):
    if self.answer is None or not self.free_input.isEnabled():
      return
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
      fields = ("word", "translation", "tag")
      rows = self.conn.execute(f"SELECT {', '.join(fields)} FROM vocabulary")
      vocab = [dict(zip(fields, r)) for r in rows]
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
    for btn in (self.mode_btn, self.menu_btn):
      btn.menu.apply_theme(self.theme)
    self.kb_graphic_widget.set_theme(self.theme)
