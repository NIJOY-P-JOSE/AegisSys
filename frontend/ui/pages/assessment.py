"""Desktop pages sharing the current local assessment and review."""

import json
import sqlite3

from PySide6.QtCore import QObject, QThread, Slot
from PySide6.QtWidgets import (
    QLabel,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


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
            "Remediation Center",
            "Action Approval",
            "Audit Log",
        ):
            page = QWidget()
            QVBoxLayout(page)
            self.pages[name] = page

        scan = self.pages["Security Assessment"].layout()
        self.summary = QLabel("Check firewall profiles and Microsoft Defender on this computer.")
        self.summary.setWordWrap(True)
        scan.addWidget(self.summary)
        self.scan = QPushButton("Run local assessment")
        scan.addWidget(self.scan)
        scan.addStretch()
        self.scan.clicked.connect(self.start_scan)

        findings = self.pages["Findings"].layout()
        self.findings = QListWidget()
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        findings.addWidget(self.findings)
        findings.addWidget(self.details)
        self.findings.currentRowChanged.connect(self.show_finding)
        self.actions = QListWidget()
        remediation = self.pages["Remediation Center"].layout()
        remediation.addWidget(QLabel("Select a finding to check for an available dry run."))
        remediation.addWidget(self.actions)
        self.propose = QPushButton("Prepare dry run")
        remediation.addWidget(self.propose)
        self.propose.clicked.connect(self.prepare)

        approval = self.pages["Action Approval"].layout()
        self.review = QPlainTextEdit()
        self.review.setReadOnly(True)
        self.review.setPlaceholderText("Prepare a proposal in Remediation Center.")
        approval.addWidget(self.review)
        self.yes = QPushButton("Approve dry run")
        self.no = QPushButton("Reject")
        approval.addWidget(self.yes)
        approval.addWidget(self.no)
        self.yes.clicked.connect(lambda: self.decide("approved"))
        self.no.clicked.connect(lambda: self.decide("rejected"))
        self.audit = QPlainTextEdit()
        self.audit.setReadOnly(True)
        self.pages["Audit Log"].layout().addWidget(self.audit)
        self.update_buttons()

    def update_buttons(self):
        idle = self.job is None
        self.scan.setEnabled(idle and not self.pending)
        self.propose.setEnabled(
            idle and bool(self.report and self.report["findings"]) and not self.pending
        )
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
            self.window.statusBar().showMessage(job.error)
            if self.callback == self.scanned:
                self.summary.setText(f"Assessment failed. {job.error}")
        else:
            self.callback(job.result)
        if self.window.page_title.text() == "Audit Log":
            self.refresh_audit()
        job.deleteLater()
        self.update_buttons()

    def start_scan(self):
        self.summary.setText("Collecting local firewall and Defender evidence…")
        self.run(self.service.assessment, self.scanned)

    def scanned(self, report):
        self.report = report
        titles = [f["title"] for f in report["findings"]]
        for widget in (self.findings, self.actions):
            widget.clear()
            widget.addItems(titles)
            widget.setCurrentRow(0)
        statuses = [
            f"{e['source']}: {e['error']['message'] if e['error'] else 'collected'}"
            for e in report["evidence"]
        ]
        self.summary.setText(f"{len(titles)} findings. " + " · ".join(statuses))
        self.window.page_widgets["Dashboard"].set_report(report, self.summary.text())
        if not titles:
            self.details.setPlainText(self.summary.text())

    def show_finding(self, index):
        if index < 0 or not self.report:
            self.details.clear()
            return
        f = self.report["findings"][index]
        evidence = [e for e in self.report["evidence"] if e["id"] in f["evidence_ids"]]
        self.details.setPlainText(
            "\n\n".join(
                [
                    f["title"],
                    f["severity"].title() + " severity · " + f["confidence"],
                    f["explanation"],
                    f["recommended_response"],
                    f["reference"]["url"],
                    json.dumps(evidence, indent=2),
                ]
            )
        )

    def prepare(self):
        index = self.actions.currentRow()
        if index >= 0:
            finding_id = self.report["findings"][index]["id"]
            self.run(lambda: self.service.propose(finding_id), self.prepared)

    def prepared(self, review):
        self.pending = review
        self.review.setPlainText(
            "\n".join(
                [
                    "Dry run only",
                    review["name"],
                    review["reason"],
                    f"Target: {review['target']}",
                    f"Parameters: {json.dumps(review['parameters'])}",
                    f"Risk: {review['risk']}",
                    f"Impact of actual action: {review['impact']}",
                    f"Rollback: {review['rollback']}",
                    f"Validation: {review['validation']}",
                    f"Expires: {review['expires_at']}",
                ]
            )
        )
        self.window.sidebar.select_page("Action Approval")

    def decide(self, decision):
        review = self.pending
        if review:
            self.pending = None
            self.run(
                lambda: self.service.decide(review["id"], review["digest"], decision),
                self.review.setPlainText,
            )

    def refresh_audit(self):
        try:
            events = self.service.events()
            self.audit.setPlainText(
                "\n".join(
                    f"{e['time']}  {e['event']} · {e['status']}  {e['detail']}  {e['proposal'] or e['assessment']}"
                    for e in events
                )
                or "No audit events yet."
            )
        except sqlite3.Error as exc:
            self.audit.setPlainText(f"Could not read audit log. {exc}")
