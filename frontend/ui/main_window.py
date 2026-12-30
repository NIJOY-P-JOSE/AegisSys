from pathlib import Path
from string import Template

from PySide6.QtCore import QSettings, QStandardPaths
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from aegissys.desktop_service import DesktopService
from ui.pages.assessment import AssessmentPages
from ui.sidebar import Sidebar


class AegisSysWindow(QMainWindow):
    def __init__(self, service=None):
        super().__init__()
        self.setWindowTitle("AegisSys · PC checkup")
        self.resize(1120, 740)
        self.setMinimumSize(800, 610)
        self.settings = QSettings("AegisSys", "Desktop")
        if service is None:
            directory = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppLocalDataLocation
            )
            service = DesktopService(Path(directory) / "audit.sqlite3")
        central = QWidget()
        central.setObjectName("canvas")
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.sidebar = Sidebar()
        root.addWidget(self.sidebar)
        content = QVBoxLayout()
        content.setContentsMargins(30, 26, 30, 22)
        content.setSpacing(18)
        root.addLayout(content, 1)
        self.page_title = QLabel()
        self.page_title.setObjectName("pageTitle")
        content.addWidget(self.page_title)
        self.page_stack = QStackedWidget()
        content.addWidget(self.page_stack)
        self.assessment = AssessmentPages(service, self)
        for page in self.assessment.pages.values():
            self.page_stack.addWidget(page)
        self.sidebar.page_selected.connect(self.show_page)
        self.sidebar.theme.clicked.connect(self.toggle_theme)
        self.set_theme(self.settings.value("appearance", "light"))
        self.sidebar.select_page("Assistant")

    def set_theme(self, mode):
        self.mode = mode
        dark = mode == "dark"
        palette = dict(
            zip(
                (
                    "canvas",
                    "surface",
                    "ink",
                    "muted",
                    "line",
                    "wash",
                    "accent",
                    "on_accent",
                    "hover",
                    "peach",
                ),
                (
                    "#20282b",
                    "#293438",
                    "#f2f1e7",
                    "#beccc9",
                    "#526365",
                    "#294940",
                    "#a1dfbf",
                    "#183c32",
                    "#3a514a",
                    "#ffd2ad",
                )
                if dark
                else (
                    "#faf9f4",
                    "#ffffff",
                    "#183e3a",
                    "#49615c",
                    "#cddbd3",
                    "#dbefe4",
                    "#216653",
                    "#ffffff",
                    "#ecf4ed",
                    "#995028",
                ),
                strict=True,
            )
        )
        sheet = Path(__file__).resolve().parents[1] / "styles" / "aegissys.qss"
        self.setStyleSheet(Template(sheet.read_text(encoding="utf-8-sig")).substitute(palette))
        self.sidebar.theme.setText("☀   Light mode" if dark else "☾   Dark mode")

    def toggle_theme(self):
        self.set_theme("light" if self.mode == "dark" else "dark")
        self.settings.setValue("appearance", self.mode)

    def show_page(self, name):
        self.current_page = name
        self.page_title.setText(Sidebar.TITLES[name])
        self.page_stack.setCurrentWidget(self.assessment.pages[name])
        if name == "Audit Log":
            self.assessment.refresh_audit()
        elif name == "Reports":
            self.assessment.refresh_report()

    def closeEvent(self, event):
        if self.assessment.job:
            self.statusBar().showMessage(
                "Your check is still running. Please close the window after it finishes."
            )
            event.ignore()
        else:
            super().closeEvent(event)
