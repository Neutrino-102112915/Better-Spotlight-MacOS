import sys
import os
import json
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QFileIconProvider, QHBoxLayout, QDialog, QLabel, QSlider, QPushButton, QMessageBox,
    QListView, QAbstractItemView, QFormLayout, QDialogButtonBox, QInputDialog, QLineEdit as QLineEditWidget
)
from PyQt6.QtCore import Qt, QSize, QFileInfo
from PyQt6.QtGui import QFont

SETTINGS_FILE = "spotlight_settings.json"


class SettingsDialog(QDialog):
    def __init__(self, parent, opacity, commands):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setFixedSize(400, 400)

        self.opacity = opacity
        self.commands = commands.copy()  # work on a copy here

        layout = QVBoxLayout()

        # Opacity slider
        layout.addWidget(QLabel("Opacity"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(50, 255)
        self.opacity_slider.setValue(self.opacity)
        layout.addWidget(self.opacity_slider)

        # Commands list
        layout.addWidget(QLabel("Custom Commands (prefix : action)"))
        self.commands_list = QListWidget()
        self.commands_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.commands_list.setMinimumHeight(200)
        layout.addWidget(self.commands_list)

        self.update_commands_list()

        # Buttons to add/remove commands
        btn_layout = QHBoxLayout()
        self.add_btn = QPushButton("Add Command")
        self.add_btn.clicked.connect(self.add_command)
        btn_layout.addWidget(self.add_btn)

        self.remove_btn = QPushButton("Remove Selected")
        self.remove_btn.clicked.connect(self.remove_command)
        btn_layout.addWidget(self.remove_btn)

        layout.addLayout(btn_layout)

        # Apply and Cancel buttons
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply_and_close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.setLayout(layout)

    def update_commands_list(self):
        self.commands_list.clear()
        # Sort commands so built-in come first for clarity
        for prefix, action in sorted(self.commands.items()):
            item_text = f"{prefix} : {action}"
            self.commands_list.addItem(item_text)

    def add_command(self):
        prefix, ok1 = QInputDialog.getText(self, "Add Command", "Command prefix (e.g. 'gh'):")
        if not ok1 or not prefix.strip():
            return
        prefix = prefix.strip()

        if prefix in self.commands:
            QMessageBox.warning(self, "Duplicate", f"Command '{prefix}' already exists.")
            return

        action, ok2 = QInputDialog.getText(self, "Add Command", "Action (app:AppName or URL, use {query} for search terms):")
        if not ok2 or not action.strip():
            return
        action = action.strip()

        self.commands[prefix] = action
        self.update_commands_list()

    def remove_command(self):
        selected_items = self.commands_list.selectedItems()
        if not selected_items:
            return
        selected_text = selected_items[0].text()
        prefix = selected_text.split(" : ")[0]
        # Don't allow removal of built-in commands (optional)
        # If you want to allow removal of any command, remove this check
        # Here, allow removal of any command
        del self.commands[prefix]
        self.update_commands_list()

    def apply_and_close(self):
        self.opacity = self.opacity_slider.value()
        self.accept()

    def get_opacity(self):
        return self.opacity

    def get_commands(self):
        return self.commands


class Spotlight(QWidget):
    def __init__(self):
        super().__init__()

        self.apps_dir = "/Applications"
        self.items = [f for f in os.listdir(self.apps_dir) if f.endswith(".app")]
        self.filtered_items = []
        self.icon_provider = QFileIconProvider()

        self.opacity = 180  # default opacity
        self.text_color = "white"
        self.commands = {}

        self.load_settings()
        self.init_ui()

    def load_settings(self):
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r") as f:
                    data = json.load(f)
                    self.opacity = data.get("opacity", 180)
                    self.commands = data.get("commands", {})
            except Exception:
                pass  # fail silently

        # Add built-in commands as defaults if missing

    def save_settings(self):
        data = {
            "opacity": self.opacity,
            "commands": self.commands
        }
        try:
            with open(SETTINGS_FILE, "w") as f:
                json.dump(data, f, indent=4)
        except Exception:
            pass  # fail silently

    def init_ui(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(800)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        self.layout.setSpacing(0)

        top_bar = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search apps or commands…")
        self.search_input.setFixedHeight(60)
        self.search_input.setFont(QFont("Segoe UI", 20))
        self.search_input.setStyleSheet(self.build_search_style())
        self.search_input.textChanged.connect(self.on_text_changed)
        self.search_input.installEventFilter(self)
        top_bar.addWidget(self.search_input)

        self.layout.addLayout(top_bar)

        self.list_widget = QListWidget()
        self.list_widget.setIconSize(QSize(64, 64))
        self.list_widget.setFont(QFont("Segoe UI", 16))
        self.list_widget.setStyleSheet(self.build_list_style())
        self.list_widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_widget.hide()

        self.move_to_top_center(100)

    def build_search_style(self):
        opacity_value = 255 - self.opacity + 50
        opacity_value = max(50, min(255, opacity_value))
        return f"""
            QLineEdit {{
                background-color: rgba(40, 40, 40, {opacity_value});
                border: none;
                border-radius: 20px;
                padding: 0 20px;
                color: {self.text_color};
            }}
        """

    def build_list_style(self):
        opacity_value = 255 - self.opacity + 50
        opacity_value = max(50, min(255, opacity_value))
        return f"""
            QListWidget {{
                background: rgba(40, 40, 40, {opacity_value});
                border: none;
                border-radius: 20px;
                color: {self.text_color};
                padding: 10px;
            }}
            QListWidget::item {{
                padding: 10px 16px;
                border-radius: 10px;
            }}
            QListWidget::item:selected {{
                background-color: #1a73e8;
                color: white;
            }}
            QListWidget::item:hover {{
                background-color: #333;
            }}
        """

    def move_to_top_center(self, height):
        screen = QApplication.primaryScreen().availableGeometry()
        self.setFixedHeight(height)
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - height) // 2
        self.move(x, y)

    def open_settings(self):
        dialog = SettingsDialog(self, self.opacity, self.commands)
        if dialog.exec():
            self.opacity = dialog.get_opacity()
            self.commands = dialog.get_commands()
            self.search_input.setStyleSheet(self.build_search_style())
            self.list_widget.setStyleSheet(self.build_list_style())
            self.save_settings()

    def on_text_changed(self, text):
        text = text.strip().lower()

        if text == "settings":
            self.open_settings()
            self.search_input.clear()
            return

        if text:
            self.filtered_items = [item for item in self.items if text in item.lower()]
            self.update_results(self.filtered_items)

            if not self.list_widget.isVisible():
                self.layout.addWidget(self.list_widget)
                self.list_widget.show()
                self.move_to_top_center(500)
        else:
            if self.list_widget.isVisible():
                self.layout.removeWidget(self.list_widget)
                self.list_widget.hide()
                self.move_to_top_center(100)

    def update_results(self, results):
        self.list_widget.clear()
        for item in results:
            app_path = os.path.join(self.apps_dir, item)
            icon = self.icon_provider.icon(QFileInfo(app_path))
            display_name = item.replace(".app", "")
            list_item = QListWidgetItem(icon, display_name)
            self.list_widget.addItem(list_item)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        elif event.key() == Qt.Key.Key_Down and self.list_widget.isVisible():
            self.list_widget.setFocus()
            self.list_widget.setCurrentRow(0)
        elif event.key() == Qt.Key.Key_Return:
            text = self.search_input.text().strip()

            if text == "":
                return

            # Check for custom commands
            parts = text.split(maxsplit=1)
            cmd = parts[0]
            arg = parts[1] if len(parts) > 1 else ""

            if cmd == "settings":
                self.open_settings()
                self.search_input.clear()
                return

            if cmd in self.commands:
                val = self.commands[cmd]
                if val.startswith("app:"):
                    app_name = val[4:]
                    os.system(f"open -a '{app_name}'")
                    self.close()
                    return
                else:
                    # URL command
                    if "{query}" in val:
                        if arg == "":
                            QMessageBox.warning(self, "Error", "Please provide search terms.")
                            return
                        url = val.replace("{query}", arg.replace(" ", "+"))
                    else:
                        url = val
                    os.system(f"open -a Safari '{url}'")
                    self.close()
                    return

            # Default fallback: try opening app if in list
            current_item = self.list_widget.currentItem()
            if current_item:
                app_name = current_item.text() + ".app"
                app_path = os.path.join(self.apps_dir, app_name)
                os.system(f"open '{app_path}'")
                self.close()

    def eventFilter(self, source, event):
        if source == self.search_input and event.type() == event.Type.KeyPress:
            if event.key() == Qt.Key.Key_Down and self.list_widget.isVisible():
                self.list_widget.setFocus()
                self.list_widget.setCurrentRow(0)
                return True
        return super().eventFilter(source, event)

    def focusOutEvent(self, event):
        self.close()
        super().focusOutEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    spotlight = Spotlight()
    spotlight.show()
    spotlight.search_input.setFocus()
    sys.exit(app.exec())
