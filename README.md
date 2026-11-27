# KoLearn

KoLearn is a desktop vocabulary trainer for studying Korean words with a local
SQLite database. It includes multiple quiz styles, tag filtering, editable
vocabulary management, light and dark themes, and a keyboard-layout display.

## Requirements

- Python 3.10 or later
- Windows, macOS, or Linux

Install the runtime dependency and start the application:

```shell
python -m pip install -r requirements.txt
python main.py
```

## Using the application

- Add words individually or in bulk. Bulk entries accept `word,translation`,
  `word,translation,tag`, or equivalent tab- and dash-separated lines.
- Choose from four-choice, reverse four-choice, and free-text quizzes.
- Filter quizzes by vocabulary tags, edit entries in the word list, and export
  vocabulary to JSON.
- Switch between light and dark themes or display the detected keyboard layout.

The database is created automatically at `data/vocab.db` beside the application.
The `data` directory is created the first time KoLearn runs.

## Project layout

```text
main.py             Application entry point
kolearn/
  config.py         Paths, quiz settings, and themes
  database.py       SQLite initialization
  dialogs.py        Vocabulary and tag dialogs
  helpers.py        Shared UI and input helpers
  widgets.py        Custom menus and keyboard display
  window.py         Main window and quiz behavior
icon.ico            Application icon
requirements.txt    Runtime dependency
```

## Building a Windows executable

Install PyInstaller separately, then build from the project root:

```shell
python -m pip install pyinstaller
pyinstaller --onefile --windowed --icon icon.ico main.py
```

Copy `icon.ico` beside `dist/main.exe` so the application window can load its
icon. Vocabulary data will be stored in a `data` folder beside the executable.
