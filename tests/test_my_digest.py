import pytest

from lab.bundle import compute_digest


def test_digest_ignores_key_order_and_metadata():
    a = {
        "params": {"temperature": 0.2, "max_tokens": 256},
        "tools": [{"name": "lookup", "parameters": {"id": "string", "limit": "int"}}],
        "prompt": "Tra cứu đơn hàng",
    }
    b = {
        "name": "bản thử",
        "prompt": a["prompt"],
        "tools": [{"parameters": {"limit": "int", "id": "string"}, "name": "lookup"}],
        "params": {"max_tokens": 256, "temperature": 0.2},
        "commit_message": "đổi tên",
    }
    assert compute_digest(a) == compute_digest(b)


@pytest.mark.parametrize("field, before, after", [
    ("model", "logix-mini", "logix-pro"),
    ("prompt", "đơn hàng", "đơn hàng\n"),
    ("params", {"max_tokens": 256}, {"max_tokens": 128}),
    ("tools", [{"parameters": {"order_id": "string"}}], [{"parameters": {"orderId": "string"}}]),
    ("tools", [{"name": "a"}, {"name": "b"}], [{"name": "b"}, {"name": "a"}]),
])
def test_digest_detects_pinned_changes(field, before, after):
    assert compute_digest({field: before}) != compute_digest({field: after})


def test_digest_distinguishes_missing_null_and_empty_tools():
    assert len({compute_digest(data) for data in ({}, {"tools": None}, {"tools": []})}) == 3
