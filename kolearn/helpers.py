"""Shared UI and input helpers."""

import ctypes

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt
from PyQt6.QtWidgets import QPushButton

from .config import BAD, GOOD, SEPARATORS

def make_button(text, slot=None, height=None):
  btn = QPushButton(text)
  btn.setCursor(Qt.CursorShape.PointingHandCursor)
  if slot:
    btn.clicked.connect(slot)
  if height:
    btn.setMinimumHeight(height)
  return btn

def make_fade(effect, start, end, curve=QEasingCurve.Type.Linear, duration=90):
  anim = QPropertyAnimation(effect, b"opacity")
  anim.setDuration(duration)
  anim.setStartValue(start)
  anim.setEndValue(end)
  anim.setEasingCurve(curve)
  return anim

def field_style(bg, fg, border, bold=False, extra=""):
  return (
      f"font-size: 16px; {extra}background-color: {bg}; color: {fg};"
      f" border: {border}; border-radius: 6px;"
      + (" font-weight: bold;" if bold else "")
  )

def parse_line(line):
  """Split 'word<sep>translation[<sep>tag]' into a tuple, or return None."""
  line = line.strip()
  sep = next((s for s in SEPARATORS if s in line), None)
  if sep is None:
    return None
  parts = list(filter(None, map(str.strip, line.split(sep))))
  return tuple((parts + ["General"])[:3]) if len(parts) > 1 else None

def get_keyboard_lang_id():
  try:
    user32 = ctypes.windll.user32
    thread_id = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), 0)
    return user32.GetKeyboardLayout(thread_id) & 0xFFFF
  except Exception:
    return 0x0409

RIGHT_STYLE = field_style(GOOD, "white", "none", True)

WRONG_STYLE = field_style(BAD, "white", "none", True)
