import json
from subprocess import TimeoutExpired
from uuid import UUID

import pytest

from aegissys import collector_agent
from aegissys.collector_agent import CollectorAgent
from aegissys.collectors import CollectionFailure


@pytest.mark.parametrize(
    ("failure", "code"),
    [
        (PermissionError(), "permission_denied"),
        (FileNotFoundError(), "unavailable"),
        (TimeoutExpired("query", 15), "timeout"),
        (ValueError(), "invalid_response"),
        (CollectionFailure("query_failed", "Windows query failed."), "query_failed"),
    ],
)
def test_failed_query_preserves_other_evidence(monkeypatch, failure, code):
    def collect(source):
        if source == "service":
            raise failure
        return [{"Id": 123}]

    monkeypatch.setattr(collector_agent, "collect_windows", collect)
    failed, unknown, success = CollectorAgent().collect(["service", "unknown", "process"])
    assert failed.error.code == code
    assert failed.data == []
    assert failed.collection_status == "error"
    assert unknown.error.code == "unknown_source"
    assert success.collection_status == "ok"
    record = json.loads(json.dumps(success.to_dict()))
    assert record["target"] == "localhost"
    assert record["collected_at"].endswith("+00:00")
    assert UUID(record["id"]) != UUID(failed.id)
    assert record["data"] == [{"Id": 123}]
