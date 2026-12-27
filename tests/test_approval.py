from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest

from aegissys.approval import ApprovalWorkflow
from aegissys.assessment import assess
from aegissys.models import Evidence


def pending(component="firewall"):
    data = (
        {"Name": "Public", "Enabled": "False"}
        if component == "firewall"
        else {"AntivirusEnabled": True, "RealTimeProtectionEnabled": False}
    )
    report = assess([Evidence(component, [data])])
    workflow = ApprovalWorkflow()
    state = workflow.propose(report, report["findings"][0]["id"])
    assert state["status"] == "awaiting_approval"
    assert state["review"]["evidence_id"] == report["evidence"][0]["id"]
    return workflow, state["review"]


@pytest.mark.parametrize("component,decision", [("firewall", "approved"), ("defender", "rejected")])
def test_review_once(component, decision):
    workflow, review = pending(component)
    args = (review["id"], review["digest"], decision, "tester")
    result = workflow.review(*args)
    assert result["status"] == decision
    assert result["decision"]["digest"] == review["digest"]
    with pytest.raises(ValueError):
        workflow.review(*args)


@pytest.mark.parametrize(
    "changes",
    [
        {"action_id": "unknown"},
        {"target": "other-host"},
        {"parameters": {"profile": "Private"}},
        {"parameters": {"profile": "Public", "command": "extra"}},
        {"parameters": {"profile": True}},
    ],
)
def test_invalid_edit_is_terminal(changes):
    workflow, review = pending()
    fields = {k: review[k] for k in ("action_id", "target", "parameters")}
    state = workflow.revise(review["id"], review["digest"], **(fields | changes))
    assert state["status"] == "rejected"
    assert state["validation_errors"]
    with pytest.raises(ValueError):
        workflow.review(review["id"], review["digest"], "approved", "tester")


def test_revision_requires_fresh_review_and_restart_invalidates():
    workflow, old = pending()
    new = workflow.revise(
        old["id"],
        old["digest"],
        action_id=old["action_id"],
        target="localhost",
        parameters=old["parameters"],
    )["review"]
    assert new["plan_version"] == 2
    with pytest.raises(ValueError):
        workflow.review(old["id"], old["digest"], "approved", "tester")
    with pytest.raises(ValueError):
        ApprovalWorkflow().review(new["id"], new["digest"], "approved", "tester")
    assert workflow.review(new["id"], new["digest"], "approved", "tester")["status"] == "approved"


def test_expired_review():
    workflow, review = pending()
    future = datetime.now(UTC) + timedelta(hours=1)
    with patch("aegissys.approval.datetime", wraps=datetime) as clock:
        clock.now.return_value = future
        assert (
            workflow.review(review["id"], review["digest"], "approved", "tester")["status"]
            == "expired"
        )


def test_competing_decisions():
    workflow, review = pending()

    def submit(decision):
        try:
            return workflow.review(review["id"], review["digest"], decision, "tester")["status"]
        except ValueError:
            return "already decided"

    with ThreadPoolExecutor(2) as pool:
        assert list(pool.map(submit, ["approved", "rejected"])).count("already decided") == 1


def test_unavailable_defender_has_no_scan_plan():
    report = assess(
        [Evidence("defender", [{"AntivirusEnabled": False, "RealTimeProtectionEnabled": False}])]
    )
    with pytest.raises(ValueError, match="matching evidence"):
        ApprovalWorkflow().propose(report, report["findings"][0]["id"])
