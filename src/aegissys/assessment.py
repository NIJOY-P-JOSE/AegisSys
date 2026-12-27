"""Read-only assessment of Windows Firewall and Defender evidence."""

import argparse
import json
from dataclasses import asdict, dataclass, field, replace
from uuid import uuid4

from .collector_agent import CollectorAgent
from .knowledge import REFERENCES, Reference
from .models import Evidence
from .ollama import ModelUnavailable, Ollama


@dataclass(frozen=True)
class Finding:
    assessment_id: str
    component: str
    evidence_ids: tuple[str, ...]
    title: str
    reference: Reference
    explanation: str
    recommended_response: str
    severity: str = "medium"
    confidence: str = "directly reported setting"
    explanation_source: str = "local reference"
    id: str = field(default_factory=lambda: str(uuid4()))


class RiskAssessmentAgent:
    def assess(self, evidence: list[Evidence], assessment_id: str) -> list[Finding]:
        findings = []
        for record in evidence:
            if record.error or record.source not in REFERENCES:
                continue
            observations = []
            for row in record.data:
                if record.source == "firewall":
                    profile = row.get("Name")
                    enabled = row.get("Enabled")
                    if profile in ("Domain", "Private", "Public") and (
                        enabled is False or enabled == "False"
                    ):
                        observations.append(
                            f"Windows Firewall is disabled for the {profile} profile."
                        )
                else:
                    for key, name in (
                        ("AntivirusEnabled", "antivirus"),
                        ("RealTimeProtectionEnabled", "real-time protection"),
                    ):
                        if row.get(key) is False:
                            observations.append(
                                f"Microsoft Defender reports that {name} is disabled."
                            )
            ref = REFERENCES[record.source]
            for title in dict.fromkeys(observations):
                findings.append(
                    Finding(
                        assessment_id,
                        record.source,
                        (record.id,),
                        title,
                        ref,
                        ref.note,
                        f"Review the {record.source} settings in Windows Security.",
                    )
                )
        return findings


class ExplanationAgent:
    def explain(self, findings: list[Finding], model: str | None) -> tuple[list[Finding], str]:
        if not model:
            return findings, "No model selected. Using local references."
        if not findings:
            return findings, "No findings require explanation."
        client = Ollama(model)
        explained = []
        for index, finding in enumerate(findings):
            try:
                note = client.explain(finding.title, finding.reference.note)
            except ModelUnavailable as exc:
                return explained + findings[index:], str(exc)
            explained.append(
                replace(finding, explanation=note, explanation_source=f"Ollama ({model})")
            )
        return explained, "Local generation complete."


def assess(evidence: list[Evidence], model: str | None = None) -> dict:
    assessment_id = str(uuid4())
    findings = RiskAssessmentAgent().assess(evidence, assessment_id)
    findings, status = ExplanationAgent().explain(findings, model)
    return {
        "assessment_id": assessment_id,
        "evidence": [record.to_dict() for record in evidence],
        "findings": [asdict(finding) for finding in findings],
        "model_status": status,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Installed local Ollama model for optional explanations")
    args = parser.parse_args()
    print(
        json.dumps(assess(CollectorAgent().collect(["firewall", "defender"]), args.model), indent=2)
    )
