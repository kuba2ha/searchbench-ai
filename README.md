# SearchBench AI

**Measure search quality before your users do.**

[![CI](https://github.com/kuba2ha/searchbench-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/kuba2ha/searchbench-ai/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

SearchBench AI is an engine-agnostic, dependency-free evaluation toolkit for keyword, semantic and hybrid search. Compare ranked results against explicit relevance judgments, find weak query categories, and catch quality regressions before deployment.

**Status:** v0.3.0 alpha source distribution; not yet published on PyPI. No adoption or production performance claims are made.

## Quickstart

```bash
git clone https://github.com/kuba2ha/searchbench-ai.git
cd searchbench-ai
python -m pip install .
python examples/generate_demo.py
searchbench demo/cases.json demo/keyword.json demo/expanded.json --k 5 --output report.json --html report.html
```

Open `report.html` in your browser. The demo uses deterministic synthetic motorcycle product data with exact queries, paraphrases, typos and natural-language requests. Its relevance labels are illustrative, not human-validated production judgments.

## Features

| Capability | Description |
|---|---|
| Offline evaluation | Compare any number of precomputed rankings against the same dataset |
| Live evaluation | Typesense, Elasticsearch, Meilisearch and custom HTTP JSON API |
| Relevance | Binary or graded NDCG@k, MRR, Recall, Precision, MAP and Hit Rate; per-query and per-category results |
| Latency | Mean and nearest-rank p95 for live calls only |
| Reporting | Portable HTML, JSON and spreadsheet-friendly CSV |
| Quality gate | Nonzero exit when any engine falls below a chosen mean NDCG |
| Regression analysis | Paired NDCG changes, bootstrap intervals and worst regressions |
| Privacy | No telemetry or runtime packages; credentials via environment variables |

## Live search

Configure your own index and credentials using the examples. For Typesense, set the environment variable `TYPESENSE_API_KEY` to a read-only search key.

```bash
searchbench examples/cases.json --engine-config examples/typesense.json --k 5 --html report.html
```

The example requires a running Typesense server and a populated products collection with matching document IDs. The other example configurations are templates, not hosted services. Use HTTPS for remote systems.

## Quality gates

```bash
searchbench demo/cases.json demo/expanded.json --k 5 --min-ndcg 0.6
```

Exit codes: 0 success, 1 quality threshold missed, 2 invalid input or evaluation failure. An engine error stops evaluation rather than silently counting it as a relevance failure.

## Compare a candidate against a baseline

```bash
searchbench examples/graded-cases.json examples/graded-baseline.json examples/graded-candidate.json --k 3 --compare --max-regression 0.02 --output graded.json --html graded.html --csv graded.csv
```

The first engine is the baseline. This example uses synthetic relevance grades from 0 to 3; it demonstrates the analysis, not a production performance claim. The regression gate fails if any candidate loses more than 0.02 mean NDCG.

## Python API

```python
from searchbench import evaluate

cases = [{"query": "rain gloves", "relevant": ["g1"]}]
report = evaluate(cases, lambda query: ["g1", "g2"], k=5)
print(report["mean"])
```

## Documentation

- [Data format, metrics and adapters](docs/quickstart.md)
- [Contributing](CONTRIBUTING.md)
- [Security](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Development

```bash
python -m unittest discover -s tests -v
```

The project is intentionally independent of any proprietary search platform. Issues, reproducible datasets and contributions are welcome. Roadmap: multilingual query generation, real-engine integration tests and a larger human-judged benchmark.

MIT licensed.
