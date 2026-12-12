import pytest

from lab.gate import QUALITY_CHECKS, REQUIRED_METRICS, decide


@pytest.mark.parametrize("side", ["baseline", "candidate"])
@pytest.mark.parametrize("key", REQUIRED_METRICS)
@pytest.mark.parametrize("missing", ["absent", "null"])
def test_gate_missing_metric_takes_priority_over_failure(policy, metrics, side, key, missing):
    reports = {"baseline": metrics(), "candidate": metrics(score=0, tool_error_rate=1)}
    if missing == "absent":
        del reports[side][key]
    else:
        reports[side][key] = None

    result = decide(**reports, policy=policy)
    assert result["decision"] == "INCONCLUSIVE"
    assert result["checks"] == []
    assert any(side in reason and key in reason for reason in result["reasons"])


def test_gate_reports_all_evidence_gaps(policy, metrics):
    result = decide(metrics(n=14, judge_coverage=0.89, p95_latency_ms=-1, cost_per_item_usd=0),
                    metrics(n=10, judge_coverage=0.5, json_valid_rate=0), policy)
    assert result["decision"] == "INCONCLUSIVE"
    for field in ("baseline.n", "baseline.judge_coverage", "baseline.p95_latency_ms",
                  "baseline.cost_per_item_usd", "candidate.n", "candidate.judge_coverage"):
        assert any(field in reason for reason in result["reasons"])


def test_gate_accepts_exact_limits(policy, metrics):
    base = metrics(n=15, judge_coverage=0.9)
    cand = metrics(n=15, judge_coverage=0.9, json_valid_rate=0.95, tool_error_rate=0.05,
                   score=0.78, p95_latency_ms=1300, cost_per_item_usd=0.0002)
    result = decide(base, cand, policy)
    assert result["decision"] == "PASS"
    assert result["policy_version"] == policy["policy_version"]
    assert result["reasons"] == []
    assert [c["value"] for c in result["checks"]] == pytest.approx([0.95, 0.05, 0.02, 1.3, 2])


def test_gate_reports_every_failed_check(policy, metrics):
    cand = metrics(json_valid_rate=0.94, tool_error_rate=0.06, score=0.77,
                   p95_latency_ms=1301, cost_per_item_usd=0.000201)
    result = decide(metrics(), cand, policy)
    assert result["decision"] == "FAIL"
    assert [c["name"] for c in result["checks"] if not c["ok"]] == list(QUALITY_CHECKS)
    assert len(result["reasons"]) == 5
    for name in QUALITY_CHECKS:
        assert any(name in reason for reason in result["reasons"])


def test_gate_detects_regression_at_high_score(policy, metrics):
    result = decide(metrics(score=0.99), metrics(score=0.96), policy)
    assert result["decision"] == "FAIL"
    assert [c["name"] for c in result["checks"] if not c["ok"]] == ["score_drop"]


def test_gate_respects_custom_policy_and_zero_candidate_cost(policy, metrics):
    policy["relative"]["score_drop_max"] = 0.04
    result = decide(metrics(score=0.99), metrics(score=0.96, cost_per_item_usd=0), policy)
    assert result["decision"] == "PASS"
