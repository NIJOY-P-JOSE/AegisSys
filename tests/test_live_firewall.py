from unittest.mock import Mock

import pytest

from aegissys import desktop_service
from aegissys.assistant import Assistant
from aegissys.desktop_service import DesktopService
from aegissys.models import Evidence


@pytest.fixture()
def machine(tmp_path, monkeypatch):
    svc = DesktopService(tmp_path / "events.db")
    settings = {"Public": False, "Private": True}

    def collect(sources):
        data = {
            "firewall": [{"Name": key, "Enabled": value} for key, value in settings.items()],
            "defender": [{"AntivirusEnabled": True, "RealTimeProtectionEnabled": True}],
        }
        return [Evidence(key, data[key]) for key in sources]

    monkeypatch.setattr(svc._collector, "collect", collect)
    handler = Mock(side_effect=lambda profile: settings.update({profile: True}))
    monkeypatch.setattr(desktop_service, "enable_firewall", handler)
    return svc, settings, handler


def test_real_change_uses_bound_profile_and_verifies(machine):
    svc, settings, handler = machine
    svc.assessment()
    reply = Assistant(svc).ask("turn on the Public firewall", use_model=False)
    review = reply.review
    assert review["mode"] == "live"
    handler.assert_not_called()
    assert "confirms" in svc.decide(review["id"], review["digest"], "approved")
    handler.assert_called_once_with("Public")
    assert settings == {"Public": True, "Private": True}
    assert "Windows verification | verified" in svc.current_report()
    with pytest.raises(ValueError):
        svc.decide(review["id"], review["digest"], "approved")


@pytest.mark.parametrize(
    "scenario", ["sample", "rejected", "changed", "simulation", "wrong_digest"]
)
def test_no_real_change(machine, scenario):
    svc, settings, handler = machine
    report = svc.assessment(sample=scenario == "sample")
    finding = report["findings"][0]["id"]
    if scenario == "sample":
        with pytest.raises(ValueError):
            svc.propose(finding, live=True)
    else:
        review = svc.propose(finding, live=scenario != "simulation")
        if scenario == "changed":
            settings["Public"] = True
        if scenario == "wrong_digest":
            with pytest.raises(ValueError):
                svc.decide(review["id"], "other", "approved")
        else:
            svc.decide(
                review["id"], review["digest"], "rejected" if scenario == "rejected" else "approved"
            )
    handler.assert_not_called()


@pytest.mark.parametrize("error,expected", [(PermissionError(), "blocked"), (None, "unverified")])
def test_permission_and_postcondition(machine, error, expected):
    svc, _, handler = machine
    handler.side_effect = error
    finding = svc.assessment()["findings"][0]["id"]
    review = svc.propose(finding, live=True)
    svc.decide(review["id"], review["digest"], "approved")
    assert svc.events()[0]["status"] == expected


def test_disk_chart_scoped_and_sane(machine, monkeypatch):
    svc, _, _ = machine
    monkeypatch.setattr(
        svc,
        "read_evidence",
        lambda _: [
            Evidence(
                "disk",
                [
                    {"DeviceID": "C:", "Size": 100, "FreeSpace": 20},
                    {"DeviceID": "D:", "Size": 10, "FreeSpace": 11},
                ],
            )
        ],
    )
    chat = Assistant(svc)
    assert chat.ask("space c drive", use_model=False).drives == (("C:", 100, 20),)
    assert not chat.ask("and D?", use_model=False).drives


def test_desktop_live_review_and_storage_chart(machine, monkeypatch):
    from pathlib import Path
    from time import monotonic

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "frontend"))
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from ui.main_window import AegisSysWindow

    app = QApplication.instance() or QApplication([])
    svc, _, handler = machine
    window = AegisSysWindow(svc)
    pages = window.assessment
    pages.use_model.setChecked(False)

    def click(button):
        button.click()
        deadline = monotonic() + 10
        while pages.job and monotonic() < deadline:
            app.processEvents()
            QTest.qWait(5)
        assert pages.job is None

    click(pages.scan)
    assert not pages.live_button.isHidden()
    click(pages.live_button)
    assert "Real Windows change" in pages.review.toPlainText()
    assert "Public firewall on this PC" in pages.yes.text()
    handler.assert_not_called()
    click(pages.yes)
    assert "Windows confirms" in pages.review.toPlainText()
    handler.assert_called_once_with("Public")
    click(pages.sample)
    assert pages.live_button.isHidden()
    window.sidebar.select_page("Assistant")
    monkeypatch.setattr(
        svc,
        "read_evidence",
        lambda _: [
            Evidence("disk", [{"DeviceID": "C:", "Size": 100 * 2**30, "FreeSpace": 30 * 2**30}])
        ],
    )
    pages.chat.entry.setText("space c drive")
    click(pages.chat.send)
    assert "<table" in pages.chat.thread.toHtml()
    assert "Used: 70.0 GiB (70%)" in pages.chat.thread.toPlainText()
    window.close()

def test_native_handler_invokes_only_selected_profile(monkeypatch):
    import os

    from aegissys import firewall

    if os.name != "nt":
        pytest.skip("Windows system directory lookup")
    monkeypatch.setattr(firewall.ctypes.windll.shell32, "IsUserAnAdmin", lambda: True)
    run = Mock()
    monkeypatch.setattr(firewall.subprocess, "run", run)
    with pytest.raises(ValueError):
        firewall.enable_firewall("allprofiles")
    run.assert_not_called()
    firewall.enable_firewall("Public")
    args = run.call_args.args[0]
    from pathlib import Path

    assert Path(args[0]).is_absolute() and Path(args[0]).name == "netsh.exe"
    assert args[1:] == ["advfirewall", "set", "publicprofile", "state", "on"]
    assert run.call_args.kwargs.get("shell", False) is False
