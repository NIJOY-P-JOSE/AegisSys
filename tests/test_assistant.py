from unittest.mock import Mock

import pytest

from aegissys.assistant import Assistant
from aegissys.desktop_service import DesktopService
from aegissys.models import Evidence
from aegissys.ollama import ModelUnavailable, Ollama


def test_broken_english_and_follow_up(tmp_path, monkeypatch):
    svc = DesktopService(tmp_path / "log.db")
    read = Mock(
        return_value=[
            Evidence("defender", [{"AntivirusEnabled": True, "RealTimeProtectionEnabled": False}])
        ]
    )
    monkeypatch.setattr(svc, "read_evidence", read)
    chat = Assistant(svc)
    reply = chat.ask("virus on bro?", use_model=False)
    assert "antivirus is on" in reply.text
    assert "Real-time protection is off" in reply.text
    assert "files" in chat.ask("what that mean?", use_model=False).text
    read.assert_called_once_with("defender")


def test_grounded_disk_tool_and_unavailable_router(tmp_path, monkeypatch):
    svc = DesktopService(tmp_path / "audit.db")
    monkeypatch.setattr(Ollama, "choose_tool", Mock(side_effect=ModelUnavailable("offline")))
    monkeypatch.setattr(
        svc,
        "read_evidence",
        lambda _: [
            Evidence(
                "disk",
                [
                    {"DeviceID": "C:", "Size": 100 * 2**30, "FreeSpace": 8 * 2**30},
                    {"DeviceID": "D:", "Size": 200 * 2**30, "FreeSpace": 20 * 2**30},
                ],
            )
        ],
    )
    chat = Assistant(svc)
    result = chat.ask("how much left c drive")
    assert "8.0 GiB free" in result.text and "D:" not in result.text
    assert "20.0 GiB free" in chat.ask("and D?", use_model=False).text


def test_chat_preview_requires_separate_decision(tmp_path):
    svc = DesktopService(tmp_path / "audit.db")
    chat = Assistant(svc)
    assert chat.ask("try an example", use_model=False).report
    preview = chat.ask("fix it", use_model=False)
    assert preview.review["target"] == "localhost"
    assert chat.ask("yes approve", use_model=False, pending=True).review is None
    assert chat.ask("check my pc", use_model=False, pending=True).report is None
    assert all(event["event"] != "review" for event in svc.events())


def test_unknown_route_never_dispatches(monkeypatch):
    monkeypatch.setattr(
        Ollama,
        "_post",
        lambda _, path, body: (
            {"model_info": {"size": 1}}
            if path == "/api/show"
            else {"done": True, "response": '{"tool":"shell"}'}
        ),
    )
    with pytest.raises(ModelUnavailable):
        Ollama("local").choose_tool("do anything", "", {"disk": "space"})


def test_chat_widget(tmp_path, monkeypatch):
    from pathlib import Path
    from time import monotonic

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "frontend"))
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from ui.main_window import AegisSysWindow

    app = QApplication.instance() or QApplication([])
    window = AegisSysWindow(DesktopService(tmp_path / "audit.db"))
    assert window.current_page == "Assistant"
    pages = window.assessment
    pages.use_model.setChecked(False)
    pages.chat.entry.setText("try an example")
    pages.chat.send.click()
    deadline = monotonic() + 10
    while pages.job and monotonic() < deadline:
        app.processEvents()
        QTest.qWait(5)
    assert not pages.job
    assert "Public" in pages.chat.thread.toPlainText()
    assert window.current_page == "Assistant"
    assert pages.report["origin"].startswith("Sample")
    window.close()
