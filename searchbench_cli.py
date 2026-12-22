"""Offline and live search benchmarking."""
import argparse
import json
from pathlib import Path
import statistics
import sys
from searchbench import evaluate
from searchbench_adapters import make_search
from searchbench_report import html_report

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def validate_cases(cases):
    if not isinstance(cases,list) or not cases:
        raise ValueError("Dataset must be a nonempty array")
    for case in cases:
        if not isinstance(case,dict) or not isinstance(case.get("query"),str) or not case["query"].strip():
            raise ValueError("Each case needs a nonempty query")
        if not isinstance(case.get("relevant"),list) or any(not isinstance(i,str) for i in case["relevant"]):
            raise ValueError("relevant must be an array of string IDs")
        if not isinstance(case.get("category","general"),str):
            raise ValueError("category must be a string")
    return cases

def enrich(report, live):
    keys=["ndcg","mrr","recall"]
    if live:
        keys.append("latency_ms")
        times=sorted(row["latency_ms"] for row in report["cases"])
        import math
        report["mean"]["p95_latency_ms"]=times[math.ceil(.95*len(times))-1]
    else:
        report["mean"].pop("latency_ms",None)
        for row in report["cases"]:
            row.pop("latency_ms",None)
    categories={}
    for row in report["cases"]:
        categories.setdefault(row["category"],[]).append(row)
    report["categories"]={name:{key:statistics.mean(row[key] for row in rows) for key in keys} for name,rows in categories.items()}
    return report

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset")
    parser.add_argument("rankings",nargs="*")
    parser.add_argument("--engine-config",action="append",default=[])
    parser.add_argument("--k",type=int,default=10)
    parser.add_argument("--output")
    parser.add_argument("--html")
    parser.add_argument("--min-ndcg",type=float)
    args=parser.parse_args(argv)
    if not args.rankings and not args.engine_config:
        parser.error("Provide rankings files or --engine-config")
    if args.k<1 or (args.min_ndcg is not None and not 0<=args.min_ndcg<=1):
        parser.error("Invalid cutoff or threshold")
    try:
        cases=validate_cases(read_json(args.dataset))
        reports={}
        for path in args.rankings:
            rankings=read_json(path)
            if not isinstance(rankings,dict):
                raise ValueError("Rankings must be a JSON object")
            def lookup(q):
                ids=rankings[q]
                if not isinstance(ids,list) or any(not isinstance(i,str) for i in ids):
                    raise ValueError("Rankings must be arrays of string IDs")
                return ids
            reports[path]=enrich(evaluate(cases,lookup,args.k),False)
        for path in args.engine_config:
            config=read_json(path)
            config.setdefault("size",args.k)
            if int(config["size"])<args.k:
                raise ValueError("Engine size cannot be smaller than k")
            name=config.get("name",path)
            if name in reports:
                raise ValueError("Duplicate engine name: "+name)
            reports[name]=enrich(evaluate(cases,make_search(config),args.k),True)
        result=json.dumps(reports,indent=2,ensure_ascii=False)
        if args.output:
            Path(args.output).write_text(result+"\n",encoding="utf-8")
        else:
            print(result)
        if args.html:
            Path(args.html).write_text(html_report(reports),encoding="utf-8")
        if args.min_ndcg is not None and any(r["mean"]["ndcg"]<args.min_ndcg for r in reports.values()):
            return 1
        return 0
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print("searchbench: "+str(exc),file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
