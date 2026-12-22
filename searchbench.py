"""Dependency-free ranking evaluation."""
import argparse
import json
import math
import statistics
import time

def metrics(ranked, relevant, k=10):
    if k < 1:
        raise ValueError("k must be positive")
    relevant = set(relevant)
    seen = set()
    hits = []
    for item in ranked[:k]:
        hits.append(int(item in relevant and item not in seen))
        seen.add(item)
    dcg = sum(h / math.log2(i+2) for i,h in enumerate(hits))
    ideal = sum(1 / math.log2(i+2) for i in range(min(k,len(relevant))))
    return {"ndcg":dcg/ideal if ideal else 0.0,
            "mrr":next((1/(i+1) for i,h in enumerate(hits) if h),0.0),
            "recall":sum(hits)/len(relevant) if relevant else 0.0}

def evaluate(cases, search, k=10, *, extended=False):
    from searchbench_analysis import extended_metrics, QUALITY_KEYS
    scorer = extended_metrics if extended else metrics
    rows=[]
    for case in cases:
        start=time.perf_counter()
        ranked=search(case["query"])
        elapsed=(time.perf_counter()-start)*1000
        rows.append({"query":case["query"],"category":case.get("category","general"),
                     **scorer(ranked,case["relevant"],k),"latency_ms":elapsed})
    if not rows:
        raise ValueError("Dataset must not be empty")
    return {"k":k,"count":len(rows),"mean":{key:statistics.mean(row[key] for row in rows)
            for key in (*QUALITY_KEYS, "latency_ms") if key in rows[0]},"cases":rows}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset")
    parser.add_argument("rankings",nargs="+")
    parser.add_argument("--k",type=int,default=10)
    parser.add_argument("--output")
    args=parser.parse_args()
    with open(args.dataset,encoding="utf-8") as f:
        cases=json.load(f)
    reports={}
    for path in args.rankings:
        with open(path,encoding="utf-8") as f:
            rankings=json.load(f)
        report=evaluate(cases,lambda q:rankings[q],args.k)
        report["mean"].pop("latency_ms")
        for row in report["cases"]:
            row.pop("latency_ms")
        reports[path]=report
    result=json.dumps(reports,indent=2,ensure_ascii=False)
    if args.output:
        with open(args.output,"w",encoding="utf-8") as f:
            f.write(result+"\n")
    else:
        print(result)

if __name__=="__main__":
    main()
