"""Graded ranking metrics, paired comparisons, and CSV export."""
import csv
import math
import random
import statistics

QUALITY_KEYS = ("ndcg", "mrr", "recall", "precision", "map", "hit_rate")

def extended_metrics(ranked, relevant, k=10):
    """Binary or integer grades 0–3; duplicate hits receive no credit."""
    if k < 1:
        raise ValueError("k must be positive")
    grades = dict(relevant) if isinstance(relevant, dict) else dict.fromkeys(relevant, 1)
    if any(type(g) is not int or not 0 <= g <= 3 for g in grades.values()):
        raise ValueError("Relevance grades must be integers from 0 to 3")
    positive = sum(g > 0 for g in grades.values())
    seen = set()
    gains = []
    for doc in ranked[:k]:
        gains.append(grades.get(doc, 0) if doc not in seen else 0)
        seen.add(doc)
    hits = [int(g > 0) for g in gains]
    def dcg(values):
        return sum((2**g - 1) / math.log2(i + 2) for i, g in enumerate(values))
    ideal = dcg(sorted(grades.values(), reverse=True)[:k])
    count = sum(hits)
    ap = sum(sum(hits[:i+1])/(i+1) for i,h in enumerate(hits) if h)
    return {
        "ndcg": dcg(gains)/ideal if ideal else 0.0,
        "mrr": next((1/(i+1) for i,h in enumerate(hits) if h), 0.0),
        "recall": count/positive if positive else 0.0,
        "precision": count/k,
        "map": ap/min(k,positive) if positive else 0.0,
        "hit_rate": float(count > 0),
    }

def compare(baseline, candidate, samples=1000, seed=42):
    """Paired NDCG differences and deterministic percentile bootstrap interval."""
    if samples < 1:
        raise ValueError("samples must be positive")
    a,b = baseline["cases"],candidate["cases"]
    def signature(rows):
        return [(r["query"],r["category"]) for r in rows]
    if not a or baseline["k"] != candidate["k"] or signature(a) != signature(b):
        raise ValueError("Comparison requires identical ordered queries and cutoff")
    delta = [y["ndcg"]-x["ndcg"] for x,y in zip(a,b)]
    rng = random.Random(seed)
    means = sorted(statistics.mean(rng.choices(delta,k=len(delta))) for _ in range(samples))
    return {"mean_delta_ndcg":statistics.mean(delta),
            "ci95":[means[int(.025*(samples-1))],means[math.ceil(.975*(samples-1))]],
            "improved":sum(d>1e-12 for d in delta),
            "regressed":sum(d< -1e-12 for d in delta),
            "unchanged":sum(abs(d)<=1e-12 for d in delta),
            "worst_queries":[{"query":row["query"],"category":row["category"],"delta_ndcg":d}
                             for d,row in sorted(zip(delta,a),key=lambda p:p[0])[:10] if d< -1e-12]}

def write_csv(reports, path):
    def safe(value):
        if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@","\t","\r","\n")):
            return "'"+value
        return value
    fields=["engine","query","category",*QUALITY_KEYS,"latency_ms"]
    with open(path,"w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        writer.writeheader()
        for engine,report in reports.items():
            for row in report["cases"]:
                writer.writerow({k:safe(v) for k,v in {"engine":engine,**row}.items()})
