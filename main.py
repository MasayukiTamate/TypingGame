"""タイピングゲーム - エントリポイント"""
import sys
import os

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

from typing_game import MainWindow

STYLESHEET = """
QMainWindow, QWidget {
    background-color: #1a1a2e;
}
QLabel {
    color: #e6e6e6;
    font-family: "Meiryo UI", "Yu Gothic UI", sans-serif;
}
QPushButton {
    background-color: #16213e;
    color: #e6e6e6;
    border: 2px solid #0f3460;
    border-radius: 8px;
    padding: 12px 24px;
    font-size: 16px;
    font-family: "Meiryo UI", sans-serif;
}
QPushButton:hover {
    background-color: #0f3460;
    border-color: #533483;
}
QPushButton:pressed {
    background-color: #533483;
}
QPushButton:disabled {
    background-color: #2a2a3e;
    color: #666666;
    border-color: #333355;
}
QTableWidget {
    background-color: #16213e;
    color: #e6e6e6;
    gridline-color: #0f3460;
    border: 1px solid #0f3460;
    font-size: 14px;
    font-family: "Meiryo UI", sans-serif;
}
QTableWidget::item {
    padding: 4px;
}
QTableWidget::item:selected {
    background-color: #533483;
}
QHeaderView::section {
    background-color: #0f3460;
    color: #e6e6e6;
    padding: 8px;
    border: none;
    font-family: "Meiryo UI", sans-serif;
    font-weight: bold;
}
QProgressBar {
    border: 2px solid #0f3460;
    border-radius: 5px;
    text-align: center;
    color: #e6e6e6;
    background-color: #16213e;
    font-size: 12px;
}
QProgressBar::chunk {
    border-radius: 3px;
}
QLineEdit {
    background-color: #16213e;
    color: #e6e6e6;
    border: 2px solid #0f3460;
    border-radius: 4px;
    padding: 6px;
    font-size: 14px;
    font-family: "Meiryo UI", sans-serif;
}
QLineEdit:focus {
    border-color: #533483;
}
QScrollBar:vertical {
    background-color: #1a1a2e;
    width: 12px;
    border: none;
}
QScrollBar::handle:vertical {
    background-color: #0f3460;
    border-radius: 6px;
    min-height: 20px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
"""


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)

    # IME を無効化するためのヒント
    app.setAttribute(Qt.AA_DisableHighDpiScaling, False)

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
