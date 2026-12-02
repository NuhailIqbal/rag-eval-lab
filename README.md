# RAG Eval Lab

A Python evaluation harness for support assistants. It checks whether the system retrieves expected evidence, cites that evidence, returns required facts, and abstains when the knowledge base lacks an answer. CI fails when a metric falls below its threshold.

The included baseline ranks documents by lexical overlap and returns the best matching snippet. Its synthetic fixture contains eight documents and 16 questions, including four that require abstention. It runs offline with the Python standard library.

## Run it

```sh
python3 evaluate.py
python3 -m unittest discover -s tests -v
```

Open `report.json` for per-question outcomes and aggregate metrics. Exit code 1 means evaluation finished and missed a threshold. Exit code 2 indicates invalid input.

```sh
docker build -t rag-eval-lab .
docker run --rm rag-eval-lab
```

## Evaluate an existing assistant

Run each question from `data/cases.json` through the assistant and record its output as one JSON object per line. Keep the ranked retrieval IDs in order and record end-to-end latency. An abstention uses an empty answer and no citations.

```json
{"id":"q02","answer":"You have 14 days to request a refund.","abstained":false,"retrieved_ids":["SUP-02"],"citations":["SUP-02"],"latency_ms":380}
```

Save one result per case and run:

```sh
python3 evaluate.py --predictions predictions.jsonl --report external-report.json
```

| Gate | Default | What it checks |
| --- | ---: | --- |
| Evidence recall@3 | 85% | All expected evidence appears in the top three results |
| Answerable pass rate | 80% | Required terms and expected citations are present, with evidence in the top three |
| Abstention pass rate | 90% | The assistant declines unsupported questions without answer text or citations |

The report also gives p95 latency. GitHub Actions runs the tests and uploads the report for pull requests and pushes. Replace the sample fixture with an approved dataset before using thresholds for production decisions. Term matching is a fast regression check. Review semantic correctness and unsupported claims separately.

## Example regression

If the refund answer still says “14 days” but cites the invoice article, the case fails. If the assistant invents prices for the enterprise subscription, the abstention gate fails.
