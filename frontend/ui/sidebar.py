from typing import ClassVar

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout


class Sidebar(QFrame):
    page_selected = Signal(str)
    TITLES: ClassVar[dict[str, str]] = {
        "Assistant": "Ask Aegis",
        "Security Assessment": "Checkup",
        "Findings": "My results",
        "Action Approval": "Preview a change",
        "Reports": "My report",
        "Audit Log": "Activity",
    }

    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(180)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 30, 14, 20)
        layout.setSpacing(8)
        brand = QLabel("◈  AegisSys")
        brand.setObjectName("logo")
        layout.addWidget(brand)
        layout.addSpacing(30)
        self.buttons = {}
        for page, icon in (
            ("Assistant", "✧"),
            ("Security Assessment", "⌂"),
            ("Findings", "◎"),
            ("Reports", "▤"),
            ("Audit Log", "◷"),
        ):
            button = QPushButton(f"{icon}    {self.TITLES[page]}")
            button.setAccessibleName(self.TITLES[page])
            button.setObjectName("nav")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, key=page: self.select_page(key))
            layout.addWidget(button)
            self.buttons[page] = button
        layout.addStretch()
        self.theme = QPushButton()
        layout.addWidget(self.theme)

    def select_page(self, page):
        for name, button in self.buttons.items():
            button.setChecked(name == ("Findings" if page == "Action Approval" else page))
        self.page_selected.emit(page)
