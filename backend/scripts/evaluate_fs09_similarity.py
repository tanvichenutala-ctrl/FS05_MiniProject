from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from app.vector_store import search_similar_tickets


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "data" / "fs09_eval_queries.json"
OUTPUT = ROOT / "evaluation" / "fs09_similarity_evaluation.csv"


def main() -> int:
    cases = json.loads(CASES.read_text(encoding="utf-8-sig"))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    hits = 0
    rows = []
    for case in cases:
        result = search_similar_tickets(case["query"], 3)
        ranked_ids = [item["id"] for item in result["items"]]
        hit = case["relevant_id"] in ranked_ids
        hits += int(hit)
        rows.append({
            "query": case["query"],
            "expected_relevant_id": case["relevant_id"],
            "top_1": ranked_ids[0] if ranked_ids else "",
            "top_2": ranked_ids[1] if len(ranked_ids) > 1 else "",
            "top_3": ranked_ids[2] if len(ranked_ids) > 2 else "",
            "relevant_in_top_3": str(hit).lower(),
            "human_judged_relevant": "pending manual review",
        })
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Provider: {os.getenv('FS09_EMBEDDING_PROVIDER', 'mock')}")
    print(f"Relevant item in top 3: {hits}/{len(cases)} ({hits / len(cases):.0%})")
    print(f"Evaluation CSV: {OUTPUT}")
    print("Review each result manually; automated match is only a shortlist signal.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
