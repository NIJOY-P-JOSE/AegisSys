import pytest

from aegissys import simulation
from aegissys.desktop_service import DesktopService
from aegissys.models import CollectionError, Evidence
from aegissys.ollama import ModelUnavailable, Ollama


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


@pytest.mark.parametrize(
    "sample,decision", [(False, "approved"), (True, "approved"), (True, "rejected")]
)
def test_desktop_flow(service, monkeypatch, tmp_path, sample, decision):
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

    def explain(client, observation, reference):
        assert client.model == "qwen2.5:3b"
        if decision == "rejected":
            raise ModelUnavailable("Local model unavailable.")
        return "The sample profile is disabled."

    monkeypatch.setattr(Ollama, "explain", explain)
    if not sample:
        pages.use_model.setChecked(False)
    source = "Ollama (qwen2.5:3b)" if sample and decision == "approved" else "local reference"

    def click(button):
        button.click()
        deadline = monotonic() + 10
        while pages.job and monotonic() < deadline:
            app.processEvents()
            QTest.qWait(5)
        assert pages.job is None

    window.sidebar.select_page("Security Assessment")
    click(pages.sample if sample else pages.scan)
    window.sidebar.select_page("Findings")
    assert "Public" in pages.details.toPlainText()
    assert f"Explanation source: {source}" in pages.details.toPlainText()
    assert not pages.evidence.isChecked()
    assert "collected_at" not in pages.details.toPlainText()
    pages.evidence.setChecked(True)
    assert "collected_at" in pages.details.toPlainText()
    click(pages.propose)
    assert window.page_title.text() == "Preview a change"
    assert "Practice only" in pages.review.toPlainText()
    click(pages.yes if decision == "approved" else pages.no)
    assert ("simulation" if decision == "approved" else "skipped") in pages.review.toPlainText()
    window.sidebar.select_page("Audit Log")
    assert ("verification" in pages.audit.toPlainText().lower()) == (decision == "approved")
    window.sidebar.select_page("Reports")
    text = pages.preview.toPlainText()
    assert pages.report["origin"] in text
    assert f"Explanation source: {source}" in text
    assert pages.report["evidence"][0]["id"] in text
    assert f"review | {decision}" in text
    assert ("verification | simulated" in text) == (decision == "approved")
    from PySide6.QtWidgets import QFileDialog

    destination = tmp_path / "assessment.txt"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(destination), ""))
    click(pages.save)
    assert destination.read_text(encoding="utf-8") == text
    window.close()


def test_report_isolation_and_partial_collection(service, monkeypatch):
    sample = service.assessment(sample=True)
    review = service.propose(sample["findings"][0]["id"])

    def unavailable(sources):
        return [Evidence(s, [], CollectionError("denied", "Access denied")) for s in sources]

    monkeypatch.setattr(service._collector, "collect", unavailable)
    assert "simulated" in service.decide(review["id"], review["digest"], "approved")
    report = service.assessment()
    text = service.current_report()
    assert report["assessment_id"] in text
    assert "Access denied" in text
    assert sample["assessment_id"] not in text
    assert review["id"] not in text
    assert "No action events recorded" in text
