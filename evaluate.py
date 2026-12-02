"""Measure retrieval, citations, answers and abstention on support questions."""

import argparse
import json
import math
from pathlib import Path
import re
from time import perf_counter

DATA = Path(__file__).resolve().parent / "data"


def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def baseline(case, documents):
    start = perf_counter()
    query = set(tokens(case["question"])) - {
        "a", "an", "the", "is", "do", "i", "in", "for", "how", "what", "can", "my", "to",
    }
    scored = []
    for document in documents:
        score = 2 * len(query.intersection(tokens(document["title"])))
        score += len(query.intersection(tokens(document["text"])))
        if score:
            scored.append((score, document))
    top_three = sorted(scored, key=lambda row: row[0], reverse=True)[:3]
    selected = top_three[0][1] if top_three and top_three[0][0] >= 5 else None
    return {
        "id": case["id"],
        "answer": selected["text"] if selected else "",
        "abstained": selected is None,
        "retrieved_ids": [document["id"] for _, document in top_three],
        "citations": [selected["id"]] if selected else [],
        "latency_ms": (perf_counter() - start) * 1000,
    }


def index(rows):
    indexed = {}
    for row in rows:
        if row["id"] in indexed:
            raise ValueError(f"Duplicate ID: {row['id']}")
        indexed[row["id"]] = row
    return indexed


def evaluate(cases, predictions, document_ids):
    expected, actual = index(cases), index(predictions)
    if expected.keys() != actual.keys():
        missing = sorted(expected.keys() - actual.keys())
        extra = sorted(actual.keys() - expected.keys())
        raise ValueError(f"Prediction IDs differ. Missing: {missing}. Extra: {extra}.")

    checks, latencies = [], []
    for case_id, case in expected.items():
        prediction = actual[case_id]
        latency = prediction["latency_ms"]
        if type(latency) not in (float, int) or not math.isfinite(latency) or latency < 0:
            raise ValueError(f"{case_id}: latency_ms must be finite and nonnegative")
        if not isinstance(prediction["abstained"], bool):
            raise ValueError(f"{case_id}: abstained must be a boolean")
        for key in ("retrieved_ids", "citations"):
            if not isinstance(prediction[key], list) or set(prediction[key]) - document_ids:
                raise ValueError(f"{case_id}: {key} must be a list of known document IDs")
        latencies.append(latency)
        evidence = set(case["evidence"])
        retrieved = set(prediction["retrieved_ids"][:3])
        citations = set(prediction["citations"])
        answer = " ".join(tokens(prediction["answer"]))
        retrieval_ok = citation_ok = terms_ok = None
        if evidence:
            retrieval_ok = evidence <= retrieved
            citation_ok = citations == evidence and citations <= retrieved
            terms_ok = bool(answer) and all(
                " " + " ".join(tokens(term)) + " " in " " + answer + " "
                for term in case["answer_terms"]
            )
            passed = retrieval_ok and citation_ok and terms_ok and not prediction["abstained"]
        else:
            passed = prediction["abstained"] and not answer and not citations
        checks.append({
            "id": case_id, "answerable": bool(evidence), "retrieval_at_3": retrieval_ok,
            "citations_match": citation_ok, "answer_terms_match": terms_ok, "passed": passed,
        })

    answerable = [row for row in checks if row["answerable"]]
    unanswerable = [row for row in checks if not row["answerable"]]
    if not answerable or not unanswerable:
        raise ValueError("The dataset needs answerable and unanswerable cases.")

    def rate(rows, field):
        return sum(row[field] for row in rows) / len(rows)

    p95_index = math.ceil(0.95 * len(latencies)) - 1
    return {
        "cases": len(checks),
        "evidence_recall_at_3": rate(answerable, "retrieval_at_3"),
        "answerable_pass_rate": rate(answerable, "passed"),
        "abstention_pass_rate": rate(unanswerable, "passed"),
        "latency_p95_ms": round(sorted(latencies)[p95_index], 3),
        "checks": checks,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, help="JSONL results from another system.")
    parser.add_argument("--report", type=Path, default=Path("report.json"))
    parser.add_argument("--min-recall", type=float, default=0.85)
    parser.add_argument("--min-answerable", type=float, default=0.80)
    parser.add_argument("--min-abstention", type=float, default=0.90)
    args = parser.parse_args()
    thresholds = {
        "evidence_recall_at_3": args.min_recall,
        "answerable_pass_rate": args.min_answerable,
        "abstention_pass_rate": args.min_abstention,
    }
    if any(not 0 <= value <= 1 for value in thresholds.values()):
        parser.error("Thresholds must be between 0 and 1.")
    documents = json.loads((DATA / "knowledge.json").read_text())
    cases = json.loads((DATA / "cases.json").read_text())
    try:
        if args.predictions:
            predictions = [
                json.loads(line) for line in args.predictions.read_text().splitlines() if line.strip()
            ]
        else:
            predictions = [baseline(case, documents) for case in cases]
        report = evaluate(cases, predictions, set(index(documents)))
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.error(str(error))
    report["thresholds"] = thresholds
    report["system"] = "external predictions" if args.predictions else "local lexical baseline"
    report["passed"] = all(report[key] >= value for key, value in thresholds.items())
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "checks"}, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
