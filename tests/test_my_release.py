import json
from datetime import datetime
from pathlib import Path

import pytest

from lab.bundle import load_bundle, save_bundle
from lab.registry import LocalRegistry
from lab.release import AUDIT_FIELDS, decide_and_record

OVERRIDE = {"name": "emergency-promotion-v1", "reason": "Kiểm thử khẩn cấp", "ticket": "INC-42"}


@pytest.fixture
def release_args(tmp_path, policy):
    registry = LocalRegistry(tmp_path / "registry.json")
    base = load_bundle(Path(__file__).resolve().parents[1] / "release/bundles/v1.yaml")
    baseline = registry.register(base)
    registry.set_label(baseline["version"])
    candidate = save_bundle({**base.data, "prompt": "Phân loại ticket."}, tmp_path / "candidate.yaml")
    return dict(release_id="rel-test", candidate=candidate, baseline_entry=baseline, registry=registry,
                audit_path=tmp_path / "audit.jsonl", policy=policy, dataset_version="ds-test",
                evidence={k: f"{k}.json" for k in ("baseline", "candidate", "gate")}, actor="tester")


@pytest.mark.parametrize("decision,override,action,production", [
    ("PASS", None, "promoted", 2),
    ("PASS", OVERRIDE, "promoted", 2),
    ("FAIL", None, "blocked", 1),
    ("FAIL", OVERRIDE, "override-promoted", 2),
    ("INCONCLUSIVE", None, "paused", 1),
    ("INCONCLUSIVE", OVERRIDE, "override-promoted", 2),
])
def test_release_audit_matches_registry(release_args, decision, override, action, production):
    record = decide_and_record(**release_args, gate_result={"decision": decision}, override=override)
    registry = LocalRegistry(release_args["registry"].path)
    assert registry.by_label()["version"] == production
    assert len(registry.state["label_history"]) == (2 if production == 2 else 1)
    assert registry.entry(2)["digest"] == release_args["candidate"].digest
    lines = release_args["audit_path"].read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in lines] == [record]
    assert set(record) == set(AUDIT_FIELDS)
    assert datetime.fromisoformat(record["timestamp"]).tzinfo is not None
    assert record == {
        "release_id": "rel-test", "timestamp": record["timestamp"], "actor": "tester", "stage": "production",
        "decision": decision, "action": action, "override": override,
        "candidate_version": 2, "candidate_digest": registry.entry(2)["digest"],
        "baseline_version": 1, "baseline_digest": registry.entry(1)["digest"],
        "policy_version": release_args["policy"]["policy_version"], "dataset_version": "ds-test",
        "evidence": release_args["evidence"], "production_version_after": production,
    }


@pytest.mark.parametrize("override", [
    {}, "emergency-promotion-v1", {**OVERRIDE, "name": "other"},
    {"name": OVERRIDE["name"], "ticket": "INC-42"}, {"name": OVERRIDE["name"], "reason": "Gấp"},
    {**OVERRIDE, "reason": "  "}, {**OVERRIDE, "reason": None},
    {**OVERRIDE, "ticket": 42}, {**OVERRIDE, "ticket": " "},
])
def test_release_invalid_override_only_registers_candidate(release_args, override):
    with pytest.raises(ValueError):
        decide_and_record(**release_args, gate_result={"decision": "FAIL"}, override=override)
    registry = LocalRegistry(release_args["registry"].path)
    assert registry.entry(2)["digest"] == release_args["candidate"].digest
    assert registry.by_label()["version"] == 1
    assert len(registry.state["label_history"]) == 1
    assert not release_args["audit_path"].exists()


def test_release_retry_reuses_version_and_appends_audit(release_args):
    first = decide_and_record(**release_args, gate_result={"decision": "INCONCLUSIVE"})
    release_args["release_id"] = "rel-retry"
    second = decide_and_record(**release_args, gate_result={"decision": "PASS"})
    assert first["candidate_version"] == second["candidate_version"] == 2
    assert len(release_args["registry"].state["versions"]) == 2
    lines = release_args["audit_path"].read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in lines] == [first, second]
    assert [first["release_id"], second["release_id"]] == ["rel-test", "rel-retry"]
