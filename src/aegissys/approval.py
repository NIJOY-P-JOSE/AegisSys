"""Local LangGraph review service. Checkpoints expire with the service instance."""

import hashlib
import json
from copy import deepcopy
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from threading import Lock
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from langsmith import tracing_context
from typing_extensions import TypedDict

from .action_policy import REGISTRY, Proposal, plan, validate


class State(TypedDict, total=False):
    mode: str
    proposal: Proposal
    expected_action: str
    expected_parameters: dict
    evidence_id: str
    reason: str
    status: str
    validation_errors: list[str]
    review: dict
    decision: dict


def check(state: State) -> dict:
    p = state["proposal"]
    errors = validate(p, state["expected_action"], state["expected_parameters"])
    if state["mode"] == "live" and p["action_id"] != "firewall.enable_profile":
        errors.append("Only enabling one firewall profile is available on this PC.")
    if errors:
        return {"status": "rejected", "validation_errors": errors}
    review = {
        "mode": state["mode"],
        **p,
        **asdict(REGISTRY[p["action_id"]]),
        "reason": state["reason"],
        "evidence_id": state["evidence_id"],
        "policy_version": 1,
        "validation": "passed",
        "expires_at": (datetime.now(UTC) + timedelta(minutes=15)).isoformat(),
    }
    review["digest"] = hashlib.sha256(json.dumps(review, sort_keys=True).encode()).hexdigest()
    return {"status": "awaiting_approval", "review": review, "validation_errors": []}


def human_review(state: State) -> dict:
    review = state["review"]
    decision = interrupt(review)
    now = datetime.now(UTC)
    if decision["digest"] != review["digest"]:
        raise ValueError("Decision does not match the pending review.")
    if now >= datetime.fromisoformat(review["expires_at"]):
        return {"status": "expired"}
    if decision["decision"] == "revised":
        proposal = {
            **state["proposal"],
            **decision["changes"],
            "plan_version": review["plan_version"] + 1,
        }
        return {"proposal": proposal, "status": "proposed", "review": {}}
    return {
        "status": decision["decision"],
        "decision": {
            **decision,
            "timestamp": now.isoformat(),
            "proposal_id": review["id"],
            "plan_version": review["plan_version"],
            "expires_at": review["expires_at"],
        },
    }


class ApprovalWorkflow:
    def __init__(self):
        graph = StateGraph(State)
        graph.add_node("validate", check)
        graph.add_node("review_action", human_review)
        graph.add_edge(START, "validate")
        graph.add_conditional_edges(
            "validate", lambda s: "review_action" if s["status"] == "awaiting_approval" else END
        )
        graph.add_conditional_edges(
            "review_action", lambda s: "validate" if s["status"] == "proposed" else END
        )
        self._graph = graph.compile(checkpointer=InMemorySaver())
        self._lock = Lock()

    def propose(self, report: dict, finding_id: str, *, live=False) -> dict:
        if live and report.get("origin") != "Live Windows assessment":
            raise ValueError("A live Windows check is required.")
        action, parameters, evidence_id = plan(report, finding_id)
        proposal = Proposal(
            id=str(uuid4()),
            finding_id=finding_id,
            action_id=action,
            parameters=parameters.copy(),
            target="localhost",
            plan_version=1,
        )
        reason = next(f["title"] for f in report["findings"] if f["id"] == finding_id)
        config = {"configurable": {"thread_id": proposal["id"]}}
        with self._lock, tracing_context(enabled=False):
            self._graph.invoke(
                {
                    "mode": "live" if live else "simulation",
                    "proposal": proposal,
                    "expected_action": action,
                    "expected_parameters": parameters,
                    "reason": reason,
                    "evidence_id": evidence_id,
                },
                config,
            )
            return deepcopy(self._graph.get_state(config).values)

    def review(self, proposal_id: str, digest: str, decision: str, actor: str) -> dict:
        if (
            decision not in ("approved", "rejected")
            or not isinstance(actor, str)
            or not actor.strip()
        ):
            raise ValueError("A human decision and actor are required.")
        return self._resume(proposal_id, digest, {"decision": decision, "actor": actor.strip()})

    def revise(
        self, proposal_id: str, digest: str, *, action_id: str, target: str, parameters: dict
    ) -> dict:
        if (
            not isinstance(action_id, str)
            or not isinstance(target, str)
            or not isinstance(parameters, dict)
        ):
            raise TypeError("Invalid proposal fields.")
        return self._resume(
            proposal_id,
            digest,
            {
                "decision": "revised",
                "changes": {
                    "action_id": action_id,
                    "target": target,
                    "parameters": deepcopy(parameters),
                },
            },
        )

    def _resume(self, proposal_id: str, digest: str, response: dict) -> dict:
        config = {"configurable": {"thread_id": proposal_id}}
        with self._lock, tracing_context(enabled=False):
            state = self._graph.get_state(config).values
            if state.get("status") != "awaiting_approval" or state["review"]["digest"] != digest:
                raise ValueError("No matching pending review.")
            self._graph.invoke(Command(resume={"digest": digest, **response}), config)
            return deepcopy(self._graph.get_state(config).values)
