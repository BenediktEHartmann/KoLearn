"""Custom animated menu and keyboard-layout widgets."""

from PyQt6.QtCore import (
    QEasingCurve, QPropertyAnimation, QRect, QSequentialAnimationGroup, Qt, QTimer,
)
from PyQt6.QtGui import QColor, QFont, QPainter
from PyQt6.QtWidgets import (
    QGraphicsOpacityEffect, QPushButton, QVBoxLayout, QWidget,
)

from .config import KB_DEFAULT, KB_LAYOUTS, MENU_BTN_QSS
from .helpers import make_button, make_fade

class FloatingCloudMenu(QWidget):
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
      self.anim_group.addAnimation(make_fade(effect, 0.0, 1.0, duration=80))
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

class CloudMenuButton(QPushButton):
  """Button that opens a FloatingCloudMenu below itself.

  If `open_text` is given, the label fades over to it while the menu is open
  (used for the ▼ / ▲ arrow); otherwise the label never changes.
  """

  def __init__(self, text, actions, parent, open_text=None, height=None):
    super().__init__(text)
    self.closed_text, self.open_text = text, open_text
    self.just_closed = False
    self.setCursor(Qt.CursorShape.PointingHandCursor)
    if height:
      self.setMinimumHeight(height)
    self.menu = FloatingCloudMenu(actions, parent, self.on_menu_closed)
    self.clicked.connect(self.toggle_menu)

    if open_text:
      fx = QGraphicsOpacityEffect(self)
      self.setGraphicsEffect(fx)
      self.fade_out = make_fade(fx, 1.0, 0.0, QEasingCurve.Type.InExpo)
      self.fade_in = make_fade(fx, 0.0, 1.0, QEasingCurve.Type.OutExpo)
      self.fade_out.finished.connect(self.swap_label)

  def toggle_menu(self):
    # A click on the button also closes the popup; ignore the follow-up click.
    if self.just_closed:
      self.just_closed = False
      return
    if self.menu.isVisible():
      self.menu.close()
      return
    self.animate_label(self.open_text)
    pos = self.mapToGlobal(self.rect().bottomLeft())
    self.menu.move(pos.x(), pos.y() + 6)
    self.menu.show()

  def on_menu_closed(self):
    self.just_closed = True
    QTimer.singleShot(150, lambda: setattr(self, "just_closed", False))
    self.animate_label(self.closed_text)

  def animate_label(self, text):
    if not self.open_text:
      return
    self.pending_text = text
    self.fade_in.stop()
    self.fade_out.start()

  def swap_label(self):
    self.setText(self.pending_text)
    self.fade_in.start()

class KeyboardGraphicWidget(QWidget):
  KEY_W, KEY_H, GAP = 32, 28, 4

  def __init__(self, theme):
    super().__init__()
    self.title_font = QFont("Arial", 10, QFont.Weight.Bold)
    self.key_font = QFont("Arial", 9, QFont.Weight.Bold)
    self.setMinimumHeight(150)
    self.lang_id = None
    self.set_language(0x0409)
    self.set_theme(theme)

  def set_language(self, lang_id):
    if lang_id != self.lang_id:
      self.lang_id = lang_id
      # Resolve the layout once here instead of on every repaint.
      self.layout_name, *letters = KB_LAYOUTS.get(lang_id, KB_DEFAULT)
      self.key_rows = ("1234567890", *letters)
      self.update()

  def set_theme(self, theme):
    self.colors = {
        k: QColor(theme[k]) for k in ("panel", "input", "border", "fg", "accent")
    }
    self.update()

  def paintEvent(self, event):
    c = self.colors
    p = QPainter(self)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.fillRect(self.rect(), c["panel"])
    p.setPen(c["accent"])
    p.setFont(self.title_font)
    p.drawText(10, 18, f"Keyboard layout: {self.layout_name}")

    p.setFont(self.key_font)
    p.setBrush(c["input"])
    step = self.KEY_W + self.GAP
    for r, row in enumerate(self.key_rows):
      x0 = (self.width() - len(row) * step) // 2
      y = 30 + r * (self.KEY_H + self.GAP)
      for i, key in enumerate(row):
        rect = QRect(x0 + i * step, y, self.KEY_W, self.KEY_H)
        p.setPen(c["border"])
        p.drawRoundedRect(rect, 4, 4)
        p.setPen(c["fg"])
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, key)
    p.end()

