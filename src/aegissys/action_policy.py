"""Day 3 policy. Registry entries describe proposed actions only."""

from dataclasses import dataclass
from typing import TypedDict


class Proposal(TypedDict):
    id: str
    finding_id: str
    action_id: str
    parameters: dict
    target: str
    plan_version: int


@dataclass(frozen=True)
class Action:
    name: str
    category: str
    parameter_schema: dict
    impact: str
    rollback: str
    precondition: str
    handler: str
    risk: str = "moderate"
    target: str = "localhost"
    privileges: str = "administrator at execution"
    requires_approval: bool = True


PROFILES = ("Domain", "Private", "Public")
REGISTRY = {
    "firewall.enable_profile": Action(
        "Enable Windows Firewall profile",
        "firewall",
        {"profile": PROFILES},
        "Filtering may affect applications when this profile is active.",
        "Automatic rollback unavailable.",
        "Selected profile reported disabled.",
        "enable_firewall_profile",
    ),
    "defender.quick_scan": Action(
        "Request a Defender quick scan",
        "defender",
        {},
        "The scan may use CPU and disk. Real-time protection settings stay unchanged.",
        "A completed scan cannot be undone.",
        "Antivirus enabled and real-time protection disabled.",
        "request_defender_quick_scan",
    ),
}


def plan(report: dict, finding_id: str) -> tuple[str, dict, str]:
    """Resolve an exact finding against successful, local Day 1 evidence."""
    matches = [f for f in report["findings"] if f["id"] == finding_id]
    if len(matches) != 1 or matches[0]["assessment_id"] != report["assessment_id"]:
        raise ValueError("Finding does not belong to this assessment.")
    finding = matches[0]
    for record in report["evidence"]:
        if (
            record["id"] not in finding["evidence_ids"]
            or record["source"] != finding["component"]
            or record["target"] != "localhost"
            or record["collection_status"] != "ok"
            or record["error"]
        ):
            continue
        for row in record["data"]:
            if record["source"] == "firewall":
                profile = row.get("Name")
                if (
                    profile in PROFILES
                    and (row.get("Enabled") is False or row.get("Enabled") == "False")
                    and finding["title"]
                    == f"Windows Firewall is disabled for the {profile} profile."
                ):
                    return "firewall.enable_profile", {"profile": profile}, record["id"]
            if (
                record["source"] == "defender"
                and row.get("AntivirusEnabled") is True
                and row.get("RealTimeProtectionEnabled") is False
                and finding["title"]
                == "Microsoft Defender reports that real-time protection is disabled."
            ):
                return "defender.quick_scan", {}, record["id"]
    raise ValueError("No registered action has matching evidence for this finding.")


def validate(proposal: Proposal, expected_action: str, expected_parameters: dict) -> list[str]:
    action = REGISTRY.get(proposal["action_id"])
    if action is None:
        return ["Unknown action."]
    reasons = []
    if proposal["target"] != action.target:
        reasons.append("Target outside allowed scope.")
    params = proposal["parameters"]
    if (
        not isinstance(params, dict)
        or params.keys() != action.parameter_schema.keys()
        or any(value not in action.parameter_schema[key] for key, value in params.items())
    ):
        reasons.append("Invalid action parameters.")
    if (proposal["action_id"], params) != (expected_action, expected_parameters):
        reasons.append("Proposal does not match the evidence-backed plan.")
    return reasons
