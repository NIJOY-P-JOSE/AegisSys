"""Local assessment and approval service for the desktop dry-run workflow."""

import sqlite3
from contextlib import closing
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

from .action_policy import plan, validate
from .approval import ApprovalWorkflow
from .assessment import assess
from .collector_agent import CollectorAgent
from .simulation import simulate


class DesktopService:
    def __init__(self, audit_path: Path):
        self._path = audit_path
        audit_path.parent.mkdir(parents=True, exist_ok=True)
        self._workflow = ApprovalWorkflow()
        self._collector = CollectorAgent()
        self._report = None
        with closing(sqlite3.connect(self._path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, time TEXT, assessment TEXT, proposal TEXT,
                actor TEXT, event TEXT, status TEXT, detail TEXT)""")

    def _log(self, event, status, detail, proposal="", actor="system", assessment=None):
        with closing(sqlite3.connect(self._path)) as db, db:
            db.execute(
                "INSERT INTO events VALUES (NULL,?,?,?,?,?,?,?)",
                (
                    datetime.now(UTC).isoformat(),
                    assessment or self._report["assessment_id"],
                    proposal,
                    actor,
                    event,
                    status,
                    detail,
                ),
            )

    def events(self):
        with closing(sqlite3.connect(self._path)) as db:
            db.row_factory = sqlite3.Row
            return [
                dict(row) for row in db.execute("SELECT * FROM events ORDER BY id DESC LIMIT 200")
            ]

    def assessment(self):
        report = assess(self._collector.collect(["firewall", "defender"]))
        errors = sum(r["collection_status"] != "ok" for r in report["evidence"])
        self._log(
            "assessment",
            "partial" if errors else "complete",
            f"{len(report['findings'])} findings; {errors} collection errors",
            assessment=report["assessment_id"],
        )
        self._report = report
        self._workflow = ApprovalWorkflow()
        return deepcopy(report)

    def propose(self, finding_id):
        if self._report is None:
            raise ValueError("Run an assessment first.")
        try:
            review = self._workflow.propose(self._report, finding_id)["review"]
        except ValueError:
            self._log("validation", "blocked", "No evidence-backed registered action.")
            raise
        self._log("validation", "passed", review["action_id"], review["id"])
        return review

    def decide(self, proposal_id, digest, decision):
        state = self._workflow.review(proposal_id, digest, decision, "desktop user")
        review = state["review"]
        self._log("review", state["status"], review["action_id"], proposal_id, "desktop user")
        if state["status"] != "approved":
            return state["status"]

        # Repeat the evidence-backed policy check immediately before simulation.
        try:
            latest = assess(self._collector.collect([review["category"]]))
            match = next((f for f in latest["findings"] if f["title"] == review["reason"]), None)
            if match is None:
                raise ValueError("Precondition unavailable or changed.")
            action, parameters, _ = plan(latest, match["id"])
            if validate(state["proposal"], action, parameters):
                raise ValueError("Scope or action changed.")
            if datetime.now(UTC) >= datetime.fromisoformat(review["expires_at"]):
                raise ValueError("Approval expired.")
        except ValueError:
            self._log(
                "revalidation", "blocked", "Approval or live precondition unavailable.", proposal_id
            )
            return "Dry run blocked. The approval or live precondition is no longer valid."
        self._log("revalidation", "passed", action, proposal_id)
        self._log("dry run", "started", action, proposal_id)
        try:
            verified = simulate(action, parameters, latest["evidence"][0]["data"])
        except Exception:
            self._log("dry run", "failed", action, proposal_id)
            raise
        outcome = "simulated" if verified else "failed"
        self._log("verification", outcome, f"{action} (simulation only)", proposal_id)
        return f"Dry run {outcome}. Host remediation was not performed or verified."
