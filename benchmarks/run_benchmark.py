"""Run figcheck over benchmarks/cases.json and report accuracy and latency."""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

from figcheck import check

CASES_PATH = Path(__file__).parent / "cases.json"


def main() -> None:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))

    tp = fp = tn = fn = 0
    kind_matches = 0
    fault_total = 0
    latencies_ms: list[float] = []

    # Warm-up pass
    for case in cases:
        check(case["answer"], case["sources"])

    # Accuracy pass
    for case in cases:
        report = check(case["answer"], case["sources"])
        flagged = not report.ok
        expected_flagged = not case["expect_ok"]
        if flagged and expected_flagged:
            tp += 1
        elif flagged and not expected_flagged:
            fp += 1
            print(f"FP {case['id']}: {[f.describe() for f in report.findings]}")
        elif not flagged and expected_flagged:
            fn += 1
            print(f"FN {case['id']}: expected {case['expected_kinds']}")
        else:
            tn += 1

        if expected_flagged:
            fault_total += 1
            got_kinds = {f.kind for f in report.findings}
            if set(case["expected_kinds"]).issubset(got_kinds):
                kind_matches += 1

    # Latency pass (50 runs per case)
    for _ in range(50):
        for case in cases:
            t0 = time.perf_counter()
            check(case["answer"], case["sources"])
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    med_ms = statistics.median(latencies_ms)
    p95_ms = sorted(latencies_ms)[int(0.95 * len(latencies_ms))]

    print(f"Cases: {len(cases)} ({tn + fp} clean, {fault_total} faulty)")
    print(f"TP={tp} FP={fp} TN={tn} FN={fn}")
    print(f"Precision: {precision:.1%}")
    print(f"Recall:    {recall:.1%}")
    print(f"F1:        {f1:.1%}")
    print(f"Kind match:{kind_matches}/{fault_total}")
    print(f"Median:    {med_ms:.3f} ms/answer")
    print(f"p95:       {p95_ms:.3f} ms/answer")


if __name__ == "__main__":
    main()
