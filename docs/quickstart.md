# SearchBench AI

An engine-agnostic toolkit for evaluating ranked search results. Python 3.10+; no runtime dependencies.

## Quickstart

Run from the repository root:

    python searchbench.py examples/cases.json examples/rankings.json --k 10 --output report.json

Pass multiple rankings files to compare engines against the same dataset. Each dataset case contains a query, optional category, and relevant document IDs. Rankings files map queries to ordered document IDs. Metrics use binary relevance; duplicate IDs do not receive additional credit. Queries with no relevant documents score zero.

The Python API accepts a synchronous search callable via evaluate(cases, search, k=10), including elapsed call latency. Offline CLI reports deliberately omit latency.

## Tests

    python -m unittest discover -s tests

## Status

Early prototype. Examples are synthetic, not evidence of adoption. Contributions and reproducible evaluation datasets are welcome. Do not include private customer data or credentials.
