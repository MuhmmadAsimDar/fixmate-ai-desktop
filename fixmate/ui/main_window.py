from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTabWidget, QFrame, QGridLayout, QComboBox, QFormLayout, QCheckBox,
    QScrollArea, QMessageBox, QTextEdit, QGroupBox, QApplication, QFileDialog, QSizePolicy, QButtonGroup
)
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal, QSizeF, QTimer
from PySide6.QtGui import QPdfWriter, QPageSize, QTextDocument
from fixmate.core.system_scanner import (
    get_system_snapshot, scan_computer, report_to_text, report_to_html, compare_reports
)
from fixmate.core.knowledge_base import PROBLEMS
from fixmate.core.diagnostic_engine import diagnose
from fixmate.data.database import initialize_database, save_diagnosis, get_history, save_scan, get_scans


class ScanThread(QThread):
    """Runs the full computer scan off the UI thread so the window stays responsive."""
    finished_scan = Signal(dict)
    failed = Signal(str)

    def run(self):
        try:
            self.finished_scan.emit(scan_computer())
        except Exception as exc:
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FixMate AI — Computer Diagnostics")
        self.resize(1050, 720)
        initialize_database()
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #10141d; color: #e8edf5; font-size: 13px; }
            QTabWidget::pane { border: 1px solid #293449; border-radius: 8px; }
            QTabBar::tab { background: #1b2433; padding: 11px 18px; margin: 3px; border-radius: 5px; }
            QTabBar::tab:selected { background: #2563eb; }
            QFrame#panel, QGroupBox { background: #171f2d; border: 1px solid #293449; border-radius: 10px; }
            QLabel#heading { font-size: 23px; font-weight: 700; }
            QLabel#metric { font-size: 22px; font-weight: 700; color: #60a5fa; }
            QPushButton { background: #2563eb; border: none; padding: 10px 15px; border-radius: 6px; color: white; font-weight: 600; }
            QPushButton:hover { background: #1d4ed8; }
            QComboBox { background: #202b3d; padding: 8px; border: 1px solid #334155; border-radius: 5px; }
            QCheckBox { spacing: 8px; padding: 6px; }
            QTextEdit { background: #0d1119; border: 1px solid #334155; border-radius: 6px; padding: 8px; }
            QPushButton#bigButton, QPushButton#bigButtonAlt { font-size: 15px; padding: 18px; text-align: left; border-radius: 10px; }
            QPushButton#bigButtonAlt { background: #1b2433; border: 1px solid #334155; }
            QPushButton#bigButtonAlt:hover { background: #243047; }
            QPushButton#smallButton { padding: 7px 11px; font-weight: 500; }
            QPushButton:disabled { background: #273246; color: #6b7a90; }
            QScrollArea { border: none; }
            QFrame#panel QLabel { background: transparent; }
            QPushButton#issueButton { background: #1b2433; border: 1px solid #334155; padding: 14px; text-align: left; font-size: 14px; }
            QPushButton#issueButton:hover { background: #243047; }
            QPushButton#issueButton:checked { background: #1e3a8a; border: 2px solid #3b82f6; }
            QPushButton#answerButton { background: #202b3d; border: 1px solid #334155; min-width: 78px; padding: 9px 12px; font-weight: 500; }
            QPushButton#answerButton:hover { background: #2a3850; }
            QPushButton#answerButton:checked { background: #2563eb; border: 1px solid #60a5fa; font-weight: 700; }
            QPushButton#runButton { font-size: 15px; padding: 14px; margin-top: 6px; }
            QLabel#resultCard { background: #171f2d; border: 1px solid #334155; border-left: 4px solid #3b82f6; border-radius: 10px; padding: 16px; }
        """)
        tabs = QTabWidget()
        tabs.addTab(self._dashboard_tab(), "My Computer")
        tabs.addTab(self._diagnostics_tab(), "Diagnose")
        tabs.addTab(self._history_tab(), "History")
        self.setCentralWidget(tabs)
        self.tabs = tabs

    def _panel(self, title):
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        label = QLabel(title)
        label.setStyleSheet("font-size: 15px; font-weight: 700;")
        layout.addWidget(label)
        return frame, layout

    # ------------------------------------------------------------------
    # My Computer
    # ------------------------------------------------------------------
    def _dashboard_tab(self):
        page = QWidget()
        root = QVBoxLayout(page)
        title = QLabel("Welcome to FixMate AI")
        title.setObjectName("heading")
        root.addWidget(title)
        subtitle = QLabel("Your complete computer information, organized in one place. "
                          "FixMate only reads information — it never changes your settings.")
        subtitle.setStyleSheet("color: #9caec4;")
        subtitle.setWordWrap(True)
        root.addWidget(subtitle)

        # Two big beginner-friendly actions
        actions = QHBoxLayout()
        self.scan_button = QPushButton("🔍  Scan My Computer\nCollect all specifications and system information")
        self.scan_button.setObjectName("bigButton")
        self.scan_button.clicked.connect(self.start_full_scan)
        diag_button = QPushButton("🩺  Diagnose a Problem\nInvestigate a specific issue step by step")
        diag_button.setObjectName("bigButtonAlt")
        diag_button.clicked.connect(lambda: self.tabs.setCurrentIndex(1))
        actions.addWidget(self.scan_button)
        actions.addWidget(diag_button)
        root.addLayout(actions)

        # Live usage tiles
        self.metric_labels = {}
        grid = QGridLayout()
        for i, (key, caption) in enumerate([
            ("cpu_percent", "CPU usage"), ("ram_percent", "RAM usage"),
            ("disk_percent", "C: drive used"), ("disk_free_gb", "C: drive free (GB)")
        ]):
            panel, box = self._panel(caption)
            value = QLabel("--")
            value.setObjectName("metric")
            box.addWidget(value)
            self.metric_labels[key] = value
            grid.addWidget(panel, 0, i)
        root.addLayout(grid)

        # Report toolbar
        bar = QHBoxLayout()
        self.scan_status = QLabel("Press “Scan My Computer” to build your full computer report.")
        self.scan_status.setStyleSheet("color: #9caec4;")
        bar.addWidget(self.scan_status, 1)
        self.report_buttons = []
        for text, handler in [("Copy specifications", self.copy_report), ("Save PDF report", self.save_pdf_report),
                              ("Save text report", self.save_text_report), ("Compare with last scan", self.compare_last_scan),
                              ("Refresh usage", self.refresh_system)]:
            btn = QPushButton(text)
            btn.setObjectName("smallButton")
            btn.clicked.connect(handler)
            bar.addWidget(btn)
            if text != "Refresh usage":
                btn.setEnabled(False)
                self.report_buttons.append(btn)
        root.addLayout(bar)

        # Report cards
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.report_host = QWidget()
        columns = QHBoxLayout(self.report_host)
        columns.setSpacing(10)
        self.report_columns = []
        for _ in range(2):
            col = QVBoxLayout()
            col.setSpacing(10)
            col.addStretch()
            columns.addLayout(col, 1)
            self.report_columns.append(col)
        scroll.setWidget(self.report_host)
        root.addWidget(scroll, 1)

        self.current_report = None
        self.scan_thread = None
        self.live_timer = QTimer(self)
        self.live_timer.timeout.connect(self.refresh_system)
        self.live_timer.start(1000)
        self.refresh_system()
        return page

    def refresh_system(self):
        try:
            data = get_system_snapshot()
            for key in self.metric_labels:
                self.metric_labels[key].setText(str(data[key]) + ("%" if key.endswith("percent") else ""))
        except Exception as exc:
            self.live_timer.stop()
            QMessageBox.warning(self, "System scan unavailable", str(exc))

    def start_full_scan(self):
        if self.scan_thread and self.scan_thread.isRunning():
            return
        self.scan_button.setEnabled(False)
        self.scan_button.setText("⏳  Scanning your computer…\nThis usually takes 5–20 seconds")
        self.scan_status.setText("Reading hardware, Windows, storage, battery and network information…")
        self.scan_thread = ScanThread(self)
        self.scan_thread.finished_scan.connect(self._scan_finished)
        self.scan_thread.failed.connect(self._scan_failed)
        self.scan_thread.start()

    def _reset_scan_button(self):
        self.scan_button.setEnabled(True)
        self.scan_button.setText("🔍  Scan My Computer\nCollect all specifications and system information")

    def _scan_failed(self, message):
        self._reset_scan_button()
        self.scan_status.setText("The scan could not finish.")
        QMessageBox.warning(self, "Scan failed", message)

    def _scan_finished(self, report):
        self._reset_scan_button()
        self.previous_report = None
        try:
            earlier = get_scans(limit=1)
            self.previous_report = earlier[0]["report"] if earlier else None
            save_scan(report)
        except Exception:
            pass
        self.current_report = report
        self.render_report(report)
        self.refresh_system()
        self.refresh_history()
        for btn in self.report_buttons:
            btn.setEnabled(True)
        warnings = sum(1 for s in report["sections"] if s["status"] == "warn")
        note = "" if report.get("inventory_available") else " Some Windows details could not be read."
        self.scan_status.setText(
            f"Scan complete in {report['duration_seconds']} s — "
            + (f"{warnings} item(s) worth a look (orange)." if warnings else "nothing needs attention.") + note)

    def render_report(self, report):
        for col in self.report_columns:
            while col.count() > 1:  # keep the trailing stretch
                item = col.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
        colors = {"warn": "#f59e0b", "ok": "#22c55e", "info": "#60a5fa"}
        for i, s in enumerate(report["sections"]):
            card = QFrame()
            card.setObjectName("panel")
            card.setStyleSheet(f"QFrame#panel {{ border-left: 4px solid {colors.get(s['status'], '#60a5fa')}; }}")
            box = QVBoxLayout(card)
            head = QLabel(s["title"].upper())
            head.setStyleSheet("color: #9caec4; font-size: 11px; font-weight: 700; letter-spacing: 1px; border: none;")
            summary = QLabel(s["summary"])
            summary.setWordWrap(True)
            summary.setStyleSheet("font-size: 17px; font-weight: 700; color: #e8edf5; border: none;")
            box.addWidget(head)
            box.addWidget(summary)
            form = QFormLayout()
            form.setHorizontalSpacing(14)
            for label, value in s["items"]:
                key = QLabel(label)
                key.setStyleSheet("color: #8aa0bb; border: none;")
                val = QLabel(value)
                val.setWordWrap(True)
                val.setTextInteractionFlags(Qt.TextSelectableByMouse)
                val.setStyleSheet("border: none;")
                form.addRow(key, val)
            box.addLayout(form)
            box.addSpacing(4)
            explain = QLabel("💡 " + s["explanation"])
            explain.setWordWrap(True)
            explain.setStyleSheet("color: #c7d2e0; background: #111a28; border: none; border-radius: 6px; padding: 8px;")
            box.addWidget(explain)
            card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
            col = self.report_columns[i % 2]
            col.insertWidget(col.count() - 1, card)

    def copy_report(self):
        if self.current_report:
            QApplication.clipboard().setText(report_to_text(self.current_report))
            self.scan_status.setText("Specifications copied — paste them into an email or chat to a technician.")

    def _suggested_name(self, ext):
        stamp = self.current_report["scanned_at"][:16].replace(":", "-").replace("T", "_")
        return str(Path.home() / "Documents" / f"FixMate_Computer_Report_{stamp}.{ext}")

    def save_text_report(self):
        if not self.current_report:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save computer report", self._suggested_name("txt"), "Text files (*.txt)")
        if path:
            Path(path).write_text(report_to_text(self.current_report), encoding="utf-8")
            self.scan_status.setText(f"Report saved to {path}")

    def save_pdf_report(self):
        if not self.current_report:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save computer report as PDF", self._suggested_name("pdf"), "PDF files (*.pdf)")
        if not path:
            return
        writer = QPdfWriter(path)
        writer.setPageSize(QPageSize(QPageSize.A4))
        writer.setResolution(110)
        doc = QTextDocument()
        doc.setHtml(report_to_html(self.current_report))
        doc.setPageSize(QSizeF(writer.width(), writer.height()))
        doc.print_(writer)
        self.scan_status.setText(f"PDF report saved to {path}")

    def compare_last_scan(self):
        if not self.current_report:
            return
        if not getattr(self, "previous_report", None):
            QMessageBox.information(self, "Compare scans", "This is your first saved scan. Scan again later to compare.")
            return
        changes = compare_reports(self.previous_report, self.current_report)
        when = self.previous_report.get("scanned_at", "").replace("T", " ")
        if not changes:
            text = f"Nothing important has changed since your previous scan ({when})."
        else:
            text = f"Changes since your previous scan ({when}):\n\n" + "\n".join(
                f"• {sec} — {label}: {old}  →  {new}" for sec, label, old, new in changes[:30])
        QMessageBox.information(self, "Compare scans", text)

    # ------------------------------------------------------------------
    # Diagnose a problem
    # ------------------------------------------------------------------
    ISSUE_ICONS = {"no_power": "🔌", "no_display": "🖥", "slow": "🐢", "overheat": "🔥", "battery": "🔋", "internet": "📶", "startup": "🔄"}

    def _diagnostics_tab(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)
        self.diag_scroll = scroll
        host = QWidget()
        scroll.setWidget(host)
        root = QVBoxLayout(host)
        root.setContentsMargins(14, 10, 14, 14)
        root.setSpacing(10)

        title = QLabel("Diagnose a problem")
        title.setObjectName("heading")
        root.addWidget(title)
        sub = QLabel("Pick what's wrong, answer a few simple questions, and FixMate will suggest the most likely cause "
                     "and a safe next step. Where it can, FixMate checks your computer and pre-fills the answer for you.")
        sub.setWordWrap(True)
        sub.setStyleSheet("color: #9caec4;")
        root.addWidget(sub)

        # Step 1 — choose the issue
        root.addWidget(self._step_label("1", "What's the problem?"))
        issues = QGridLayout()
        issues.setSpacing(8)
        self.issue_group = QButtonGroup(self)
        self.issue_group.setExclusive(True)
        for i, key in enumerate(PROBLEMS):
            btn = QPushButton(f"{self._issue_icon(key)}  {PROBLEMS[key]['title']}")
            btn.setObjectName("issueButton")
            btn.setCheckable(True)
            btn.setProperty("problem_key", key)
            self.issue_group.addButton(btn)
            issues.addWidget(btn, i // 3, i % 3)
            if i == 0:
                btn.setChecked(True)
        self.issue_group.buttonClicked.connect(lambda _b: self.build_questions())
        root.addLayout(issues)

        # Step 2 — questions
        root.addWidget(self._step_label("2", "Answer these questions"))
        self.question_host = QWidget()
        self.question_layout = QVBoxLayout(self.question_host)
        self.question_layout.setContentsMargins(0, 0, 0, 0)
        self.question_layout.setSpacing(8)
        root.addWidget(self.question_host)

        # Step 3 — result
        run = QPushButton("🩺  Find the likely cause")
        run.setObjectName("runButton")
        run.clicked.connect(self.run_diagnosis)
        root.addWidget(run)
        self.result_box = QLabel()
        self.result_box.setObjectName("resultCard")
        self.result_box.setWordWrap(True)
        self.result_box.setTextFormat(Qt.RichText)
        self.result_box.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.result_box.hide()
        root.addWidget(self.result_box)
        root.addStretch()

        self.answer_groups = {}
        self.build_questions()
        return page

    def _issue_icon(self, key):
        k = key.lower()
        for word, icon in self.ISSUE_ICONS.items():
            if word in k:
                return icon
        return "🛠"

    def _step_label(self, number, text):
        label = QLabel(f"<span style='color:#60a5fa'>STEP {number}</span> &nbsp; {text}")
        label.setStyleSheet("font-size: 15px; font-weight: 700; margin-top: 8px;")
        return label

    def current_problem_key(self):
        btn = self.issue_group.checkedButton()
        return btn.property("problem_key") if btn else next(iter(PROBLEMS))

    def _auto_answers(self):
        """Answers FixMate can check itself right now: (answer, explanation)."""
        try:
            snap = get_system_snapshot()
        except Exception:
            return {}
        cpu, ram, disk = snap["cpu_percent"], snap["ram_percent"], snap["disk_percent"]
        return {
            "high_cpu": (cpu >= 80, f"FixMate checked: the processor is {cpu:.0f}% busy right now."),
            "high_ram": (ram >= 85, f"FixMate checked: memory is {ram:.0f}% used right now."),
            "low_disk": (disk >= 90, f"FixMate checked: the C: drive is {disk:.0f}% full "
                                     f"({snap['disk_free_gb']} GB free)."),
        }

    def build_questions(self):
        while self.question_layout.count():
            item = self.question_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.answer_groups = {}
        problem = PROBLEMS[self.current_problem_key()]
        auto = self._auto_answers()
        for n, (symptom, question) in enumerate(problem["questions"].items(), 1):
            card = QFrame()
            card.setObjectName("panel")
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 10, 10)
            text_col = QVBoxLayout()
            q = QLabel(f"<b>{n}.</b>&nbsp; {question}")
            q.setWordWrap(True)
            q.setStyleSheet("font-size: 14px;")
            text_col.addWidget(q)
            if symptom in auto:
                hint = QLabel("✔ " + auto[symptom][1] + " Answer pre-filled — change it if it's usually different.")
                hint.setWordWrap(True)
                hint.setStyleSheet("color: #4ade80; font-size: 12px;")
                text_col.addWidget(hint)
            row.addLayout(text_col, 1)

            group = QButtonGroup(card)
            group.setExclusive(True)
            for label, value in (("Yes", True), ("No", False), ("Not sure", None)):
                btn = QPushButton(label)
                btn.setObjectName("answerButton")
                btn.setCheckable(True)
                btn.setProperty("answer", value)
                group.addButton(btn)
                row.addWidget(btn)
            preset = auto[symptom][0] if symptom in auto else None
            for btn in group.buttons():
                if btn.property("answer") == preset:
                    btn.setChecked(True)
            self.answer_groups[symptom] = group
            self.question_layout.addWidget(card)
        if hasattr(self, "result_box"):
            self.result_box.hide()

    def run_diagnosis(self):
        key = self.current_problem_key()
        answers = {s: g.checkedButton().property("answer") if g.checkedButton() else None
                   for s, g in self.answer_groups.items()}
        try:
            report = diagnose(key, answers)
            save_diagnosis(report)
        except Exception as exc:
            QMessageBox.warning(self, "Diagnosis failed", str(exc))
            return
        self.result_box.setText(self._result_html(report))
        self.result_box.show()
        self.refresh_history()
        QTimer.singleShot(50, lambda: self.diag_scroll.ensureWidgetVisible(self.result_box))

    def _result_html(self, report):
        from html import escape
        parts = []
        if report.get("safety_alert"):
            parts.append("<div style='background:#7f1d1d;color:#fff;padding:10px;'><b>⚠ SAFETY WARNING</b><br>"
                         f"{escape(report['recommendation'])}</div><br>")
        top, top_p = report["ranked_causes"][0]
        parts.append("<span style='color:#9caec4;font-size:12px;font-weight:700'>MOST LIKELY CAUSE</span><br>"
                     f"<span style='font-size:20px;font-weight:700;color:#f8fafc'>{escape(top)}</span>"
                     f"<span style='color:#9caec4'> &nbsp;about {top_p * 100:.0f}% likely</span><br><br>")
        parts.append("<span style='color:#9caec4;font-size:12px;font-weight:700'>WHAT TO DO NEXT</span><br>"
                     f"<span style='font-size:14px'>{escape(report['recommendation'])}</span><br><br>")
        parts.append("<span style='color:#9caec4;font-size:12px;font-weight:700'>ALL POSSIBLE CAUSES</span>"
                     "<table cellspacing='0' cellpadding='3' width='100%'>")
        for cause, p in report["ranked_causes"]:
            pct = max(1, round(p * 100))
            color = "#3b82f6" if cause == top else "#475569"
            parts.append(
                f"<tr><td width='38%'>{escape(cause)}</td><td width='52%'>"
                f"<table cellspacing='0' cellpadding='0' width='100%'><tr>"
                f"<td width='{pct}%' bgcolor='{color}' height='10'></td><td width='{100 - pct}%' bgcolor='#1e293b'></td>"
                f"</tr></table></td><td align='right' width='10%'>{p * 100:.0f}%</td></tr>")
        parts.append("</table>")
        if report["rules"]:
            parts.append("<br><span style='color:#9caec4;font-size:12px;font-weight:700'>WHAT FIXMATE NOTICED</span><br>")
            parts.append("<br>".join(f"• {escape(m)}" for m in report["rules"]))
        parts.append("<br><br><span style='color:#7b8aa0;font-size:11px'>These are estimates based on your answers, "
                     "not proof of a hardware fault. Saved to History.</span>")
        return "".join(parts)

    def _history_tab(self):
        page = QWidget()
        root = QVBoxLayout(page)
        title = QLabel("Reports & history")
        title.setObjectName("heading")
        root.addWidget(title)
        self.history_box = QTextEdit()
        self.history_box.setReadOnly(True)
        root.addWidget(self.history_box)
        refresh = QPushButton("Refresh history")
        refresh.clicked.connect(self.refresh_history)
        root.addWidget(refresh)
        self.refresh_history()
        return page

    def refresh_history(self):
        if not hasattr(self, "history_box"):
            return
        lines = ["COMPUTER SCANS"]
        scans = get_scans()
        if not scans:
            lines.append("No computer scans yet. Use “Scan My Computer” on the My Computer tab.")
        for item in scans:
            warn = sum(1 for sec in item["report"].get("sections", []) if sec.get("status") == "warn")
            lines.append(f'#{item["id"]} | {item["created_at"].replace("T", " ")} | {item["summary"]} | '
                         f'{warn} item(s) flagged')
        lines += ["", "DIAGNOSES"]
        records = get_history()
        if not records:
            lines.append("No saved diagnoses yet.")
        for item in records:
            lines.append(f'#{item["id"]} | {item["created_at"]}\n{item["problem_title"]}\nEstimated cause: {item["top_cause"]}\n')
        self.history_box.setPlainText("\n".join(lines))
