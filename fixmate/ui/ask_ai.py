"""Adds an Ask AI button to the top of the FixMate window."""
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QDialog, QPushButton, QTextEdit, QToolBar, QVBoxLayout

from fixmate.core.ai_client import ask_ai
from fixmate.core.system_scanner import report_to_text, scan_computer


class AskThread(QThread):
    answered = Signal(str)

    def run(self):
        try:
            self.answered.emit(ask_ai(report_to_text(scan_computer())))
        except Exception as error:
            self.answered.emit(f"Could not get AI advice:\n{error}")


def add_ask_ai_button(window):
    button = QPushButton("Ask AI")
    toolbar = QToolBar("AI")
    toolbar.addWidget(button)
    window.addToolBar(toolbar)

    dialog = QDialog(window)
    dialog.setWindowTitle("AI advice (check it before following)")
    dialog.resize(700, 500)
    text = QTextEdit()
    text.setReadOnly(True)
    QVBoxLayout(dialog).addWidget(text)

    thread = AskThread(window)

    def start():
        button.setEnabled(False)
        button.setText("Asking AI, please wait...")
        thread.start()

    def show_answer(answer):
        button.setEnabled(True)
        button.setText("Ask AI")
        text.setMarkdown(answer)
        dialog.show()
        dialog.raise_()

    button.clicked.connect(start)
    thread.answered.connect(show_answer)
