"""Desktop pages sharing the current local assessment and review."""

import json
import sqlite3
from datetime import datetime

from PySide6.QtCore import QIODevice, QObject, QSaveFile, QThread, Slot
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from aegissys.assistant import Assistant
from ui.pages.art import CheckupArt
from ui.pages.chat import ChatPage


def label(text, style="body"):

    widget = QLabel(text)

    widget.setObjectName(style)

    widget.setWordWrap(True)

    return widget


def panel(layout, title, description):

    frame = QFrame()

    frame.setObjectName("card")

    box = QVBoxLayout(frame)

    box.setContentsMargins(19, 16, 19, 16)

    box.addWidget(label(title, "section"))

    box.addWidget(label(description))

    layout.addWidget(frame)


class Job(QThread):
    def __init__(self, operation):

        super().__init__()

        self.operation = operation

        self.error = None

        self.result = None

    def run(self):

        try:
            self.result = self.operation()

        except Exception as exc:  # noqa: BLE001 - report worker failures on the GUI thread
            self.error = str(exc) or type(exc).__name__


class AssessmentPages(QObject):
    def __init__(self, service, window):

        super().__init__(window)

        self.service = service

        self.window = window

        self.job = None

        self.report = None

        self.pending = None

        self.pages = {}

        for name in (
            "Security Assessment",
            "Findings",
            "Action Approval",
            "Audit Log",
            "Reports",
        ):
            page = QWidget()

            QVBoxLayout(page)

            self.pages[name] = page

        for page in self.pages.values():
            page.layout().setContentsMargins(0, 0, 0, 0)

            page.layout().setSpacing(12)

        scan = self.pages["Security Assessment"].layout()

        hero = QFrame()

        hero.setObjectName("hero")

        row = QHBoxLayout(hero)

        row.setContentsMargins(26, 22, 20, 22)

        intro = QVBoxLayout()

        row.addLayout(intro, 3)

        intro.addWidget(label("WINDOWS PROTECTION", "eyebrow"))

        intro.addWidget(label("How is my PC doing?", "heroTitle"))

        intro.addWidget(
            label("Check two built-in Windows protections. Your settings stay just as they are.")
        )

        buttons = QHBoxLayout()

        self.scan = QPushButton("Check my PC")

        self.scan.setObjectName("primary")

        self.sample = QPushButton("Try an example")

        buttons.addWidget(self.scan)

        buttons.addWidget(self.sample)

        buttons.addStretch()

        intro.addSpacing(8)

        intro.addLayout(buttons)

        row.addWidget(CheckupArt(), 2)

        scan.addWidget(hero)

        scan.addWidget(label("What gets checked", "section"))

        guides = QHBoxLayout()

        panel(
            guides,
            "Network protection",
            "Windows Firewall helps control which connections can reach your computer.",
        )

        panel(
            guides,
            "Virus protection",
            "Microsoft Defender looks for harmful files and can check them as you use them.",
        )

        scan.addLayout(guides)

        self.summary = label(
            "Try an example to explore a practice result without checking this PC."
        )

        scan.addWidget(self.summary)

        self.use_model = QCheckBox("Use local AI for explanations")

        self.use_model.setToolTip(
            "Use qwen2.5:3b through Ollama. Built-in explanations are available offline."
        )

        self.use_model.setChecked(True)

        scan.addWidget(self.use_model)

        scan.addStretch()

        self.scan.clicked.connect(self.start_scan)

        self.sample.clicked.connect(lambda: self.start_scan(sample=True))

        findings = self.pages["Findings"].layout()

        self.result_summary = label("Run a check or try an example to see your results.", "section")

        findings.addWidget(self.result_summary)

        self.findings = QListWidget()

        self.findings.setMaximumHeight(120)

        self.findings.setAccessibleName("Items to review")

        self.details = QPlainTextEdit()

        self.details.setAccessibleName("What this means")

        self.details.setReadOnly(True)

        self.evidence = QCheckBox("Show technical details")

        findings.addWidget(self.findings)

        findings.addWidget(self.details)

        findings.addWidget(self.evidence)

        self.findings.currentRowChanged.connect(self.show_finding)

        self.evidence.toggled.connect(lambda: self.show_finding(self.findings.currentRow()))

        self.propose = QPushButton("Preview a possible change")

        self.propose.setObjectName("primary")

        findings.addWidget(self.propose)
        self.live_button = QPushButton("Review turning on this firewall")
        self.live_button.clicked.connect(lambda: self.prepare(live=True))
        findings.addWidget(self.live_button)
        self.live_button.hide()

        self.propose.clicked.connect(self.prepare)

        self.findings.hide()

        self.details.hide()

        self.evidence.hide()

        self.propose.hide()

        approval = self.pages["Action Approval"].layout()

        self.review = QPlainTextEdit()

        self.review.setReadOnly(True)

        self.review.setPlaceholderText("Choose an item in My results to open a preview.")

        self.review_heading = label("Practice first", "section")
        self.review_intro = label("")
        approval.addWidget(self.review_heading)
        approval.addWidget(self.review_intro)

        approval.addWidget(self.review)

        self.yes = QPushButton("Try the simulation")

        self.no = QPushButton("Skip this change")

        self.yes.setObjectName("primary")

        approval.addWidget(self.yes)

        approval.addWidget(self.no)

        self.yes.clicked.connect(lambda: self.decide("approved"))

        self.no.clicked.connect(lambda: self.decide("rejected"))
        self.view_report = QPushButton("See my report")
        self.view_report.clicked.connect(lambda: self.window.sidebar.select_page("Reports"))
        approval.addWidget(self.view_report)
        self.view_report.hide()

        self.audit = QPlainTextEdit()

        self.audit.setReadOnly(True)

        self.pages["Audit Log"].layout().addWidget(self.audit)

        layout = self.pages["Reports"].layout()

        self.preview = QPlainTextEdit()

        self.preview.setReadOnly(True)

        self.preview.setPlaceholderText(
            "Run a live assessment or the sample demo to generate a report."
        )

        self.report_intro = label("Finish a check to create a report you can keep or share.")

        layout.addWidget(self.report_intro)

        self.report_notes = QPlainTextEdit()

        self.report_notes.setReadOnly(True)

        self.report_notes.setAccessibleName("Checkup summary")

        layout.addWidget(self.report_notes)

        self.full_report = QCheckBox("Read the full technical report")

        self.full_report.toggled.connect(self.preview.setVisible)

        self.full_report.toggled.connect(self.report_notes.setHidden)

        layout.addWidget(self.full_report)

        layout.addWidget(self.preview)

        self.preview.hide()

        self.save = QPushButton("Save text report")

        layout.addWidget(self.save)

        self.save.clicked.connect(self.export_report)

        self.assistant = Assistant(service)
        self.chat = ChatPage()
        self.pages["Assistant"] = self.chat
        self.chat.submitted.connect(self.ask)
        self.update_buttons()

    def ask(self, question):
        use_model = self.use_model.isChecked()
        pending = bool(self.pending)
        self.run(
            lambda: self.assistant.ask(question, use_model=use_model, pending=pending),
            self.answered,
        )

    def answered(self, reply):
        self.chat.status.clear()
        self.chat.message("Aegis · " + reply.source, reply.text)
        self.chat.show_drive_chart(reply.drives)
        if reply.report:
            self.scanned(reply.report, navigate=False)
        if reply.review:
            self.prepared(reply.review)

    def update_buttons(self):

        idle = self.job is None
        self.chat.busy(not idle)

        self.scan.setEnabled(idle and not self.pending)

        self.sample.setEnabled(self.scan.isEnabled())

        self.use_model.setEnabled(self.scan.isEnabled())

        self.save.setEnabled(idle and bool(self.preview.toPlainText()) and bool(self.report))

        self.propose.setEnabled(idle and bool(self.report and self.report["findings"]))
        self.live_button.setEnabled(idle and not self.pending)

        self.yes.setEnabled(idle and bool(self.pending))

        self.no.setEnabled(idle and bool(self.pending))

    def run(self, operation, callback):

        if self.job:
            return

        self.callback = callback

        self.job = Job(operation)

        self.job.finished.connect(self.finish)

        self.update_buttons()

        self.job.start()

    @Slot()
    def finish(self):

        job = self.job

        self.job = None

        if job.error:
            if self.callback == self.answered:
                self.chat.status.clear()
                self.chat.message("Aegis", "I couldn't finish that request. Please try again.")
            message = job.error

            if self.callback == self.prepared and message.startswith("No registered action"):
                message = "There is no practice change for this item. Follow the guidance under What you can do."

                self.details.appendPlainText(message)

            self.window.statusBar().showMessage(message)

            if self.callback == self.scanned:
                self.summary.setText(f"Assessment failed. {job.error}")

        else:
            self.callback(job.result)

        if self.window.current_page == "Audit Log":
            self.refresh_audit()

        if self.window.current_page == "Reports":
            self.refresh_report()

        job.deleteLater()

        self.update_buttons()

    def start_scan(self, *, sample=False):

        model = "qwen2.5:3b" if self.use_model.isChecked() else None

        self.summary.setText("Running sample demo…" if sample else "Running local assessment…")

        self.run(lambda: self.service.assessment(sample=sample, model=model), self.scanned)

    def scanned(self, report, *, navigate=True):

        self.review.clear()

        self.report = report

        titles = [f["title"] for f in report["findings"]]

        self.findings.clear()

        self.findings.addItems(titles)

        self.findings.setCurrentRow(0)

        missing = [e["source"] for e in report["evidence"] if e["error"]]

        source = "Example check" if report["origin"].startswith("Sample") else "Your PC"

        count = len(titles)

        outcome = (
            f"{count} item{'s' if count != 1 else ''} to review"
            if count
            else "No issues found in the settings checked"
        )

        if missing:
            outcome = (outcome + ". " if count else "") + "Could not check: " + ", ".join(missing)

        self.result_summary.setText(f"{source}  ·  {outcome}")

        self.summary.setText(self.result_summary.text())

        self.propose.setText("Preview a possible change")

        for widget in (self.findings, self.evidence, self.propose):
            widget.setVisible(bool(count))

        self.details.show()

        if not titles:
            notes = []
            for record in report["evidence"]:
                name = (
                    "Network protection" if record["source"] == "firewall" else "Virus protection"
                )
                if record["error"]:
                    detail = record["error"]["message"]
                elif (
                    record["source"] == "firewall"
                    and record["data"]
                    and all(row.get("Enabled") in ("True", True) for row in record["data"])
                ):
                    detail = "The firewall is on for every network type that Windows reported."
                elif record["source"] == "defender" and any(
                    row.get("AntivirusEnabled") is True
                    and row.get("RealTimeProtectionEnabled") is True
                    for row in record["data"]
                ):
                    detail = "Windows reports that antivirus and real-time protection are on."
                else:
                    detail = "See My report for the settings Windows returned."
                notes.append(name + "\n" + detail)
            self.details.setPlainText("\n\n".join(notes))

        self.report_intro.setText(self.result_summary.text())

        if navigate:
            self.window.sidebar.select_page("Findings")

    def show_finding(self, index):
        self.live_button.hide()
        if index < 0 or not self.report:
            self.details.clear()

            return

        f = self.report["findings"][index]
        self.live_button.setVisible(
            self.report["origin"] == "Live Windows assessment" and f["component"] == "firewall"
        )

        evidence = [e for e in self.report["evidence"] if e["id"] in f["evidence_ids"]]

        explanation = f"{f['title']}\n\nWhat this means\n{f['explanation']}\n\nWhat you can do\n{f['recommended_response']}\n\nExplanation source: {f['explanation_source']}"

        if self.evidence.isChecked():
            explanation += f"\n\n{f['reference']['url']}\n" + json.dumps(evidence, indent=2)

        self.details.setPlainText(explanation)

    def prepare(self, *, live=False):

        if self.pending:
            self.window.sidebar.select_page("Action Approval")

            return

        index = self.findings.currentRow()

        if index >= 0:
            finding_id = self.report["findings"][index]["id"]

            self.run(lambda: self.service.propose(finding_id, live=live), self.prepared)

    def prepared(self, review):

        self.view_report.hide()
        self.yes.show()
        self.no.show()
        self.pending = review
        live = review["mode"] == "live"
        self.review_heading.setText("Change Windows Firewall" if live else "Practice first")
        self.review_intro.setText(
            "This changes the firewall on this PC. Windows requires administrator permission. Applications using this profile may lose network access."
            if live
            else "Try the proposed change on a copy of your check results."
        )
        self.yes.setText(
            f"Turn on the {review['parameters']['profile']} firewall on this PC"
            if live
            else "Try the simulation"
        )

        self.propose.setText("Return to the open preview")

        self.review.setPlainText(
            "\n".join(
                [
                    self.report["origin"],
                    "Real Windows change" if live else "Practice only · no changes to your PC",
                    review["name"],
                    review["reason"],
                    "Device: This PC",
                    "Settings: "
                    + (
                        ", ".join(f"{key} = {value}" for key, value in review["parameters"].items())
                        or "Quick scan"
                    ),
                    f"Risk: {review['risk']}",
                    f"Impact of actual action: {review['impact']}",
                    f"Undoing the real change: {review['rollback']}",
                    f"Validation: {review['validation']}",
                    f"Preview expires at {datetime.fromisoformat(review['expires_at']).astimezone():%H:%M}",
                ]
            )
        )

        self.window.sidebar.select_page("Action Approval")

    def decide(self, decision):

        review = self.pending

        if review:
            self.pending = None

            self.propose.setText("Preview a possible change")

            self.run(
                lambda: self.service.decide(review["id"], review["digest"], decision),
                self.decision_finished,
            )

    def decision_finished(self, result):

        message = {
            "rejected": "You skipped this change. Your PC settings stayed the same.",
            "expired": "This preview expired. Open My results to prepare a new one.",
        }.get(result, result)

        if result.startswith("Dry run simulated."):
            message = (
                "The practice change worked in the simulation. Your PC settings stayed the same."
            )
        self.review.setPlainText(message)
        self.yes.hide()
        self.no.hide()
        self.view_report.show()

    def refresh_report(self):

        self.preview.clear()

        if self.job is None:
            try:
                self.preview.setPlainText(self.service.current_report() or "")

                if self.report:
                    checks = [
                        ("Network protection" if e["source"] == "firewall" else "Virus protection")
                        + (" — could not read settings" if e["error"] else " — settings checked")
                        for e in self.report["evidence"]
                    ]

                    findings = [
                        f["title"] + "\n" + f["explanation"] for f in self.report["findings"]
                    ]

                    self.report_notes.setPlainText(
                        "Checks completed\n"
                        + "\n".join(checks)
                        + ("\n\nItems to review\n" + "\n\n".join(findings) if findings else "")
                        + "\n\nYour saved report includes the settings checked and any practice decisions."
                    )

            except sqlite3.Error as exc:
                self.window.statusBar().showMessage(f"Could not load report. {exc}")

        self.update_buttons()

    def export_report(self):

        path, _ = QFileDialog.getSaveFileName(
            self.window,
            "Save assessment report",
            f"AegisSys-{self.report['assessment_id']}.txt",
            "Text files (*.txt)",
        )

        if not path:
            return

        output = QSaveFile(path)

        data = self.preview.toPlainText().encode("utf-8")

        if (
            output.open(QIODevice.OpenModeFlag.WriteOnly)
            and output.write(data) == len(data)
            and output.commit()
        ):
            self.window.statusBar().showMessage(f"Report saved to {path}")

        else:
            self.window.statusBar().showMessage(f"Could not save report. {output.errorString()}")

    def refresh_audit(self):

        try:
            events = self.service.events()

            self.audit.setPlainText(
                "\n".join(
                    f"{datetime.fromisoformat(e['time']).astimezone():%b %d, %H:%M}    {e['event'].capitalize()} · {e['status']}\n{e['detail']}\n"
                    for e in events
                )
                or "No audit events yet."
            )

        except sqlite3.Error as exc:
            self.audit.setPlainText(f"Could not read audit log. {exc}")
