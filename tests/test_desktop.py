import pytest

from aegissys import simulation
from aegissys.desktop_service import DesktopService
from aegissys.models import CollectionError, Evidence


@pytest.fixture()
def service(tmp_path, monkeypatch):
    svc = DesktopService(tmp_path / "audit.sqlite3")

    def collect(sources):
        rows = {
            "firewall": [{"Name": "Public", "Enabled": "False"}],
            "defender": [{"AntivirusEnabled": True, "RealTimeProtectionEnabled": False}],
        }
        return [Evidence(s, rows[s]) for s in sources]

    monkeypatch.setattr(svc._collector, "collect", collect)
    return svc


@pytest.mark.parametrize("index", [0, 1])
def test_dry_run_persists_and_cannot_replay(service, tmp_path, index):
    report = service.assessment()
    review = service.propose(report["findings"][index]["id"])
    args = review["id"], review["digest"], "approved"
    assert "simulated" in service.decide(*args)
    with pytest.raises(ValueError):
        service.decide(*args)
    events = DesktopService(tmp_path / "audit.sqlite3").events()
    assert [e["event"] for e in reversed(events)] == [
        "assessment",
        "validation",
        "review",
        "revalidation",
        "dry run",
        "verification",
    ]
    assert events[0]["status"] == "simulated"
    assert events[0]["assessment"] == report["assessment_id"]


def test_rejection_skips_dispatch(service):
    review = service.propose(service.assessment()["findings"][0]["id"])
    assert service.decide(review["id"], review["digest"], "rejected") == "rejected"
    assert service.events()[0]["event"] == "review"


def test_revalidation_handles_lost_access(service, monkeypatch):
    review = service.propose(service.assessment()["findings"][0]["id"])
    monkeypatch.setattr(
        service._collector,
        "collect",
        lambda _: [Evidence("firewall", [], CollectionError("denied", "Access denied"))],
    )
    assert "blocked" in service.decide(review["id"], review["digest"], "approved")
    assert service.events()[0]["status"] == "blocked"


def test_verify_actual_simulated_result(service, monkeypatch):
    review = service.propose(service.assessment()["findings"][0]["id"])
    monkeypatch.setitem(simulation._HANDLERS, "enable_firewall_profile", lambda *_: None)
    assert "failed" in service.decide(review["id"], review["digest"], "approved")
    assert service.events()[0]["status"] == "failed"


def test_desktop_flow(service, monkeypatch):
    from pathlib import Path
    from time import monotonic

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "frontend"))
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from ui.main_window import AegisSysWindow

    app = QApplication.instance() or QApplication([])
    window = AegisSysWindow(service)
    pages = window.assessment

    def click(button):
        button.click()
        deadline = monotonic() + 10
        while pages.job and monotonic() < deadline:
            app.processEvents()
            QTest.qWait(5)
        assert pages.job is None

    window.sidebar.select_page("Security Assessment")
    click(pages.scan)
    window.sidebar.select_page("Findings")
    assert "Public" in pages.details.toPlainText()
    window.sidebar.select_page("Remediation Center")
    click(pages.propose)
    assert window.page_title.text() == "Action Approval"
    assert "Dry run only" in pages.review.toPlainText()
    click(pages.yes)
    assert "simulated" in pages.review.toPlainText()
    window.sidebar.select_page("Audit Log")
    assert "verification" in pages.audit.toPlainText()
    window.close()
