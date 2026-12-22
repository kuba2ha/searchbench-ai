# Evaluation guide

## Dataset

A UTF-8 JSON array of cases. Each case needs a nonempty query and an array of relevant string document IDs or a mapping of IDs to integer grades 0–3. Category is optional.

```json
[
  {"query":"waterproof gloves","category":"natural_language","relevant":["g1","g2"]},
  {"query":"waterprof gloves","category":"typo","relevant":["g1","g2"]}
]
```

Offline rankings are JSON objects mapping exact query strings to ranked arrays of string IDs. Every query must be present. Empty rankings are valid. Repeated document IDs get credit only once; repeated query strings share the same ranking in an offline file.

## Metrics

NDCG@k discounts gains (2^grade − 1) by log2(rank+1) and divides by the ideal discounted gain. MRR@k is the reciprocal rank of the first relevant hit, or zero. Recall@k is unique relevant IDs retrieved divided by the total number of unique relevant IDs. Cases with empty relevance judgments score zero and should be excluded if they are unjudged rather than truly empty. Mean scores weight all cases equally. Category aggregates use the same definitions.

Live elapsed time includes client-side request/response overhead and decoding; it is not isolated server processing time. p95 uses the nearest-rank method. There are no warmup or concurrency controls in this version. Use repeated controlled runs for reliable latency comparisons. Offline lookup time is not reported.

Precision@k is the number of unique relevant hits divided by k. MAP@k is the mean of per-query average precision truncated at k and normalized by min(k, number of relevant documents). Hit Rate@k is the fraction of cases with at least one relevant hit. For all metrics except NDCG, any grade above zero is relevant. The Python evaluate API preserves its previous binary scoring by default; pass extended=True for graded scoring and all six metrics.

## Regression comparisons

Use --compare or --max-regression with at least two engines. Every candidate is compared with the first engine on the identical ordered dataset. The report includes mean paired NDCG difference, counts of improved/regressed/unchanged cases and up to ten worst regressions. A deterministic 1,000-resample paired percentile bootstrap produces a descriptive 95% interval; correlated queries and synthetic labels limit interpretation. The CLI writes CSV with --csv and escapes potential spreadsheet formulas in text fields.

## Adapters

Pass one or more `--engine-config` JSON files. All configurations accept type, url, optional name, size (at least k), timeout in seconds (default 10) and api_key_env (the environment variable name, not the credential).

- typesense: index is collection name; query_by is a comma-separated field list. Uses GET documents/search and reads hits[].document.id.
- elasticsearch: index is the index name; fields defaults to title and description. Uses POST _search with multi_match and reads hits.hits[]._id. API keys use the ApiKey authorization scheme.
- meilisearch: index is index UID; id_field defaults to id. Uses POST search and reads hits[].id.
- json: url is the complete endpoint. POST body is {"query":"...","k":10}; response must be {"ids":["a","b"]}. Optional Bearer authorization.

Only HTTP(S) endpoints are supported. Redirects are rejected. Use trusted configuration and read-only search keys. Engine errors fail the run.

## Reproducible demo

Run `python examples/generate_demo.py`, then compare demo/keyword.json and demo/expanded.json against demo/cases.json. Synthetic examples are for smoke testing, not evidence that a specific engine is better on production traffic.

## Limitations

Binary and graded labels supported; no vector model is bundled. Semantic and hybrid engines can be evaluated through the custom adapter or exported rankings. No public hosted benchmark, telemetry, concurrent load testing yet.
