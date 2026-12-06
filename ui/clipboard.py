import os
import shutil
import sqlite3
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QPushButton, QMessageBox
)


def _data_dir():
    # On Windows: C:\Users\<you>\AppData\Roaming\FlyIsland
    base = os.environ.get("APPDATA")
    folder = (Path(base) if base else Path.home()) / "FlyIsland"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


DB_PATH = _data_dir() / "clipboard.db"

# One-time carry-over of your existing history from the project folder
_OLD_DB = Path(__file__).resolve().parent.parent / "clipboard.db"
if _OLD_DB.exists() and not DB_PATH.exists():
    try:
        shutil.copy2(_OLD_DB, DB_PATH)
    except OSError:
        pass


class ClipboardMonitor(QObject):
    def __init__(self):
        super().__init__()

        self.clipboard = None
        self.create_database()

    def create_database(self):
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def start(self, clipboard):
        self.clipboard = clipboard
        self.clipboard.dataChanged.connect(self.save_clipboard)

    def save_clipboard(self):
        text = self.clipboard.text().strip()

        if not text:
            return

        with sqlite3.connect(DB_PATH) as conn:
            # Avoid consecutive duplicate entries
            last = conn.execute(
                "SELECT content FROM history ORDER BY id DESC LIMIT 1"
            ).fetchone()

            if last and last[0] == text:
                return

            conn.execute(
                "INSERT INTO history (content) VALUES (?)",
                (text,)
            )

            # Keep the latest 100 entries
            conn.execute("""
                DELETE FROM history
                WHERE id NOT IN (
                    SELECT id FROM history
                    ORDER BY id DESC LIMIT 100
                )
            """)

    def get_history(self):
        with sqlite3.connect(DB_PATH) as conn:
            return conn.execute(
                "SELECT id, content FROM history ORDER BY id DESC"
            ).fetchall()

    def delete_item(self, item_id):
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "DELETE FROM history WHERE id = ?",
                (item_id,)
            )

    def clear_history(self):
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("DELETE FROM history")


class ClipboardWindow(QDialog):
    def __init__(self, monitor):
        super().__init__()

        self.monitor = monitor
        self.setWindowTitle("Fly Island - Clipboard")
        self.setFixedSize(430, 430)

        self.setStyleSheet("""
            QDialog {
                background-color: #111111;
                color: white;
            }
            QLabel {
                color: white;
                font-size: 17px;
                font-weight: bold;
            }
            QListWidget {
                background-color: #202020;
                color: white;
                border: 1px solid #333333;
                border-radius: 10px;
                padding: 8px;
            }
            QPushButton {
                background-color: #292929;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #444444;
            }
        """)

        layout = QVBoxLayout(self)

        heading = QLabel("Clipboard History")
        layout.addWidget(heading)

        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(self.copy_item)
        layout.addWidget(self.history_list)

        buttons = QHBoxLayout()

        copy_button = QPushButton("Copy")
        delete_button = QPushButton("Delete")
        clear_button = QPushButton("Clear All")

        copy_button.clicked.connect(self.copy_selected)
        delete_button.clicked.connect(self.delete_selected)
        clear_button.clicked.connect(self.clear_all)

        buttons.addWidget(copy_button)
        buttons.addWidget(delete_button)
        buttons.addWidget(clear_button)

        layout.addLayout(buttons)

        self.load_history()

    def load_history(self):
        self.history_list.clear()

        for item_id, content in self.monitor.get_history():
            preview = content.replace("\n", " ")
            if len(preview) > 65:
                preview = preview[:65] + "..."

            item = QListWidgetItem(preview)
            item.setData(256, item_id)
            item.setToolTip(content)
            self.history_list.addItem(item)

    def copy_item(self, item):
        item_id = item.data(256)

        for current_id, content in self.monitor.get_history():
            if current_id == item_id:
                self.monitor.clipboard.setText(content)
                break

    def copy_selected(self):
        item = self.history_list.currentItem()

        if item:
            self.copy_item(item)

    def delete_selected(self):
        item = self.history_list.currentItem()

        if item:
            self.monitor.delete_item(item.data(256))
            self.load_history()

    def clear_all(self):
        self.monitor.clear_history()
        self.load_history()