"""Evaluate the configured FS06 provider on 20 synthetic tickets."""

import csv
import json
from pathlib import Path

from app.ai import generate_triage
from app.config import BACKEND_ROOT


CASES_FILE = BACKEND_ROOT / "data" / "fs06_eval_cases.json"
OUTPUT_FILE = BACKEND_ROOT / "evaluation" / "fs06_evaluation.csv"


def main() -> None:
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    rows = []
    for case in cases:
        result = generate_triage(case["title"], case["description"])
        rows.append({
            "case_id": case["id"],
            "expected_category": case["expected_category"],
            "predicted_category": result.suggestion.category,
            "category_correct": result.suggestion.category == case["expected_category"] if result.mode == "live" else "",
            "priority": result.suggestion.priority,
            "provider": result.provider,
            "model": result.model or "",
            "mode": result.mode,
            "fallback_used": result.fallback_used,
            "structured_output_valid": result.structured_output_valid if result.structured_output_valid is not None else "",
            "input_tokens": result.input_tokens if result.input_tokens is not None else "",
            "output_tokens": result.output_tokens if result.output_tokens is not None else "",
            "latency_ms": result.latency_ms,
        })
        print(f"{case['id']}: {result.suggestion.category} ({result.mode}, {result.latency_ms} ms)")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as report:
        writer = csv.DictWriter(report, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    live_rows = [row for row in rows if row["mode"] == "live"]
    if live_rows:
        correct = sum(row["category_correct"] is True for row in live_rows)
        print(f"Live-provider category accuracy: {correct / len(live_rows):.0%} ({correct}/{len(live_rows)} live cases)")
    else:
        print("Live-provider category accuracy: not measured (no live-provider responses)")
    structured_rows = [row for row in rows if row["structured_output_valid"] != ""]
    if structured_rows:
        valid = sum(row["structured_output_valid"] is True for row in structured_rows)
        print(f"Structured-output validity: {valid / len(structured_rows):.0%} ({valid}/{len(structured_rows)} provider outputs)")
    else:
        print("Structured-output validity: not measured (no provider outputs)")
    modes = sorted({row["mode"] for row in rows})
    print(f"Live-provider cases: {len(live_rows)}/{len(rows)}")
    print(f"Modes used: {', '.join(modes)}")
    print(f"Report: {OUTPUT_FILE}")
    if modes != ["live"]:
        print("This is not a live-provider rubric result; use a configured approved provider before recording evaluation evidence.")


if __name__ == "__main__":
    main()
