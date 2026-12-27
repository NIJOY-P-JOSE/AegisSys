"""Local assessment and approval service for the desktop dry-run workflow."""

import sqlite3
import subprocess
from contextlib import closing
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

from .action_policy import plan, validate
from .approval import ApprovalWorkflow
from .assessment import assess
from .collector_agent import CollectorAgent
from .firewall import enable_firewall
from .models import Evidence
from .reporting import render_report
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
                    f"{self._report['origin']}. {detail}" if assessment is None else detail,
                ),
            )

    def events(self):
        with closing(sqlite3.connect(self._path)) as db:
            db.row_factory = sqlite3.Row
            return [
                dict(row) for row in db.execute("SELECT * FROM events ORDER BY id DESC LIMIT 200")
            ]

    def read_evidence(self, source):
        return self._collector.collect([source])

    def current_findings(self):
        return deepcopy(self._report["findings"]) if self._report else []

    def assessment(self, *, sample=False, model: str | None = None):
        collect = self._sample_evidence if sample else self._collector.collect
        report = assess(collect(["firewall", "defender"]), model=model)
        report["origin"] = (
            "Sample demo (synthetic evidence)" if sample else "Live Windows assessment"
        )
        errors = sum(r["collection_status"] != "ok" for r in report["evidence"])
        self._log(
            "assessment",
            "partial" if errors else "complete",
            f"{report['origin']}. {len(report['findings'])} findings; {errors} collection errors",
            assessment=report["assessment_id"],
        )
        self._sample = sample
        self._report = report
        self._workflow = ApprovalWorkflow()
        return deepcopy(report)

    @staticmethod
    def _sample_evidence(sources):
        rows = {
            "firewall": {"Name": "Public", "Enabled": "False"},
            "defender": {"AntivirusEnabled": True, "RealTimeProtectionEnabled": True},
        }
        return [Evidence(source, [rows[source]]) for source in sources]

    def current_report(self):
        if self._report is None:
            return None
        with closing(sqlite3.connect(self._path)) as db:
            db.row_factory = sqlite3.Row
            events = db.execute(
                "SELECT * FROM events WHERE assessment = ? ORDER BY id",
                (self._report["assessment_id"],),
            )
            return render_report(self._report, events)

    def propose(self, finding_id, *, live=False):
        if self._report is None:
            raise ValueError("Run an assessment first.")
        try:
            state = self._workflow.propose(self._report, finding_id, live=live)
            if state["validation_errors"]:
                raise ValueError(" ".join(state["validation_errors"]))
            review = state["review"]
        except ValueError:
            self._log("validation", "blocked", "No evidence-backed registered action.")
            raise
        self._log(
            "validation",
            "passed",
            f"{review['mode']}: {review['action_id']} on {review['target']}. {review['reason']}",
            review["id"],
        )
        return review

    def decide(self, proposal_id, digest, decision):
        state = self._workflow.review(proposal_id, digest, decision, "desktop user")
        review = state["review"]
        self._log("review", state["status"], review["action_id"], proposal_id, "desktop user")
        if state["status"] != "approved":
            return state["status"]

        live = review["mode"] == "live"
        # Recheck approval scope and evidence immediately before dispatch.
        try:
            if live and (self._sample or review["action_id"] != "firewall.enable_profile"):
                raise ValueError("Live action outside scope.")
            collect = self._sample_evidence if self._sample else self._collector.collect
            latest = assess(collect([review["category"]]))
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
            return "Action blocked. The approval or live precondition is no longer valid."
        self._log("revalidation", "passed", action, proposal_id)
        if live:
            return self._enable_and_verify(parameters["profile"], proposal_id)
        self._log("dry run", "started", action, proposal_id)
        try:
            verified = simulate(action, parameters, latest["evidence"][0]["data"])
        except Exception:
            self._log("dry run", "failed", action, proposal_id)
            raise
        outcome = "simulated" if verified else "failed"
        self._log("verification", outcome, f"{action} (simulation only)", proposal_id)
        return f"Dry run {outcome}. Host remediation was not performed or verified."

    def _enable_and_verify(self, profile, proposal_id):
        self._log("Windows change", "started", f"Enable the {profile} firewall.", proposal_id)
        try:
            enable_firewall(profile)
        except PermissionError:
            message = "Administrator permission is required. The firewall change was not applied."
            self._log("Windows change", "blocked", message, proposal_id)
            return message
        except (OSError, ValueError, subprocess.SubprocessError):
            command_ok = False
        else:
            command_ok = True
        (record,) = self.read_evidence("firewall")
        rows = [r for r in record.data if r.get("Name") == profile]
        if record.error or len(rows) != 1:
            status, message = "unverified", f"I could not verify the {profile} firewall setting."
        elif rows[0].get("Enabled") in (True, "True"):
            status, message = "verified", f"Windows confirms the {profile} firewall is now on."
        else:
            status, message = (
                "unverified",
                f"Windows did not confirm that the {profile} firewall is on.",
            )
        if not command_ok:
            message = "The Windows command did not complete successfully. " + message
        self._log("Windows verification", status, message, proposal_id)
        return message
