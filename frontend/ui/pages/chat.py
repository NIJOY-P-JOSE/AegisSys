"""English conversation view. Conversation text stays in the open window."""

from html import escape

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


class ChatPage(QWidget):
    submitted = Signal(str)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        intro = QLabel("Ask about your PC in your own words. Short questions work too.")
        intro.setObjectName("body")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.thread = QTextBrowser()
        self.thread.setAccessibleName("Conversation")
        self.thread.setOpenLinks(False)
        layout.addWidget(self.thread, 1)
        examples = QHBoxLayout()
        self.examples = []
        for question in ("Virus protection on?", "Space left on C drive?", "Try an example"):
            button = QPushButton(question)
            button.clicked.connect(lambda checked=False, q=question: self.submit(q))
            examples.addWidget(button)
            self.examples.append(button)
        examples.addStretch()
        layout.addLayout(examples)
        self.status = QLabel()
        layout.addWidget(self.status)
        compose = QHBoxLayout()
        self.entry = QLineEdit()
        self.entry.setMaxLength(600)
        self.entry.setPlaceholderText("Ask a question about this PC…")
        self.entry.setAccessibleName("Your question")
        self.send = QPushButton("Send")
        self.send.setObjectName("primary")
        self.entry.returnPressed.connect(lambda: self.submit(self.entry.text()))
        self.send.clicked.connect(lambda: self.submit(self.entry.text()))
        compose.addWidget(self.entry, 1)
        compose.addWidget(self.send)
        layout.addLayout(compose)
        self.message(
            "Aegis",
            "What would you like to know? I can check Windows settings, explain a result, or walk you through a practice fix.",
        )

    def message(self, speaker, text):
        self.thread.append(
            f"<p><b>{escape(speaker)}</b><br>{escape(text).replace(chr(10), '<br>')}</p>"
        )
        self.thread.verticalScrollBar().setValue(self.thread.verticalScrollBar().maximum())

    def submit(self, question):
        if self.send.isEnabled() and question.strip():
            self.message("You", question.strip())
            self.entry.clear()
            self.status.setText("Checking your question…")
            self.submitted.emit(question.strip())

    def show_drive_chart(self, drives):
        for drive, total, free in drives:
            used = total - free
            cells = []
            for amount, color in ((used, "#3477ba"), (free, "#70c69d")):
                if amount:
                    cells.append(
                        f'<td bgcolor="{color}" width="{max(1, round(240 * amount / total))}" height="12">&nbsp;</td>'
                    )
            self.thread.append(
                f"<p><b>{escape(str(drive))} storage</b><br>"
                f"Used: {used / 2**30:.1f} GiB ({used / total:.0%}) · "
                f"Free: {free / 2**30:.1f} GiB ({free / total:.0%})</p>"
                f'<table cellspacing="0" cellpadding="0"><tr>{"".join(cells)}</tr></table>'
            )
        self.thread.verticalScrollBar().setValue(self.thread.verticalScrollBar().maximum())

    def busy(self, busy):
        for widget in [self.entry, self.send, *self.examples]:
            widget.setEnabled(not busy)
