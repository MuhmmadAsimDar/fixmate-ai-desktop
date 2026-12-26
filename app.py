import sys


def write_report(path):
    """`FixMate AI.exe --report specs.txt` saves this computer's report without opening the window."""
    from fixmate.core.system_scanner import scan_computer, report_to_text
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(report_to_text(scan_computer()))


def write_diagnosis(path):
    """`FixMate AI.exe --diagnose advice.txt` sends the report to the AI and saves its answer."""
    from fixmate.core.ai_client import ask_ai
    from fixmate.core.system_scanner import scan_computer, report_to_text
    try:
        answer = ask_ai(report_to_text(scan_computer()))
    except RuntimeError as error:
        answer = str(error)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(answer)


def main():
    if "--diagnose" in sys.argv:
        i = sys.argv.index("--diagnose")
        write_diagnosis(sys.argv[i + 1] if len(sys.argv) > i + 1 else "FixMate_AI_Advice.txt")
        return
    if "--report" in sys.argv:
        i = sys.argv.index("--report")
        write_report(sys.argv[i + 1] if len(sys.argv) > i + 1 else "FixMate_Computer_Report.txt")
        return
    from PySide6.QtWidgets import QApplication
    from fixmate.ui.main_window import MainWindow
    app = QApplication(sys.argv)
    app.setApplicationName("FixMate AI")
    window = MainWindow()
    from fixmate.ui.ask_ai import add_ask_ai_button
    add_ask_ai_button(window)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
