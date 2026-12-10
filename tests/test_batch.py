from figcheck import check_batch


def test_check_batch_summarizes_pass_and_fail():
    items = [
        ("Response rate was 38.5% [1].", {"1": "Response rate was 38.5%."}),
        ("Response rate was 41.0% [1].", {"1": "Response rate was 38.5%."}),
    ]
    summary = check_batch(items)
    assert summary["total"] == 2
    assert summary["passed"] == 1
    assert summary["failed"] == 1
    assert summary["ok"] is False
    assert len(summary["reports"]) == 2
