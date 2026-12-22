import json

import pytest

from aegissys.assessment import assess
from aegissys.models import CollectionError, Evidence
from aegissys.ollama import ModelUnavailable, Ollama


def test_rules_link_findings_and_keep_unknowns_out():
    firewall = Evidence(
        "firewall",
        [
            {"Name": "Public", "Enabled": "False"},
            {"Name": "Domain", "Enabled": "True"},
            {"Name": "Private", "Enabled": "NotConfigured"},
        ],
    )
    defender = Evidence(
        "defender", [{"AntivirusEnabled": True, "RealTimeProtectionEnabled": False}]
    )
    failed = Evidence("defender", [], CollectionError("timeout", "Timed out"))
    report = assess([firewall, defender, failed])
    first, second = report["findings"]
    assert first["assessment_id"] == second["assessment_id"] == report["assessment_id"]
    assert first["evidence_ids"] == (firewall.id,)
    assert "Public" in first["title"]
    assert second["evidence_ids"] == (defender.id,)
    assert "real-time" in second["title"]
    assert first["reference"]["url"] != second["reference"]["url"]
    assert report["evidence"][2]["error"]["code"] == "timeout"
    json.dumps(report)


@pytest.mark.parametrize("mode", ["local", "cloud", "offline", "malformed"])
def test_model_boundary(monkeypatch, mode):
    paths = []

    def post(self, path, body):
        paths.append(path)
        if mode == "offline":
            raise ModelUnavailable("Unavailable")
        if path == "/api/show":
            return {"remote_host": "remote"} if mode == "cloud" else {"model_info": {"size": 1}}
        assert "SECRET" not in json.dumps(body)
        assert "network profile" in body["prompt"]
        if mode == "malformed":
            return {"response": None}
        return {"done": True, "response": "Firewall filtering is off for this profile."}

    monkeypatch.setattr(Ollama, "_post", post)
    record = Evidence("firewall", [{"Name": "Public", "Enabled": False, "extra": "SECRET"}])
    (finding,) = assess([record], "fixture")["findings"]
    assert finding["evidence_ids"] == (record.id,)
    if mode == "local":
        assert finding["explanation_source"] == "Ollama (fixture)"
    else:
        assert finding["explanation"] == finding["reference"]["note"]
    if mode in ("cloud", "offline"):
        assert paths == ["/api/show"]
