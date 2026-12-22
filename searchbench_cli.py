"""Offline and live search benchmarking."""
import argparse
import json
from pathlib import Path
import statistics
import sys
from searchbench import evaluate
from searchbench_adapters import make_search
from searchbench_report import html_report
from searchbench_analysis import QUALITY_KEYS, compare, write_csv

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def validate_cases(cases):
    if not isinstance(cases,list) or not cases:
        raise ValueError("Dataset must be a nonempty array")
    for case in cases:
        if not isinstance(case,dict) or not isinstance(case.get("query"),str) or not case["query"].strip():
            raise ValueError("Each case needs a nonempty query")
        relevant=case.get("relevant")
        if isinstance(relevant,list):
            valid=all(isinstance(i,str) for i in relevant)
        elif isinstance(relevant,dict):
            valid=all(isinstance(i,str) and type(g) is int and 0<=g<=3 for i,g in relevant.items())
        else:
            valid=False
        if not valid:
            raise ValueError("relevant must be string IDs or a mapping to integer grades 0–3")
        if not isinstance(case.get("category","general"),str):
            raise ValueError("category must be a string")
    return cases

def enrich(report, live):
    keys=[key for key in QUALITY_KEYS if key in report["mean"]]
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
    parser.add_argument("--csv")
    parser.add_argument("--compare", action="store_true", help="Compare every engine against the first")
    parser.add_argument("--max-regression",type=float,help="Fail if mean NDCG falls by more than this amount")
    parser.add_argument("--min-ndcg",type=float)
    args=parser.parse_args(argv)
    if not args.rankings and not args.engine_config:
        parser.error("Provide rankings files or --engine-config")
    if args.k<1 or (args.min_ndcg is not None and not 0<=args.min_ndcg<=1):
        parser.error("Invalid cutoff or threshold")
    if args.max_regression is not None and not 0<=args.max_regression<=1:
        parser.error("Regression tolerance must be between 0 and 1")
    if (args.compare or args.max_regression is not None) and len(args.rankings)+len(args.engine_config)<2:
        parser.error("Comparison needs at least two engines")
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
            reports[path]=enrich(evaluate(cases,lookup,args.k,extended=True),False)
        for path in args.engine_config:
            config=read_json(path)
            config.setdefault("size",args.k)
            if int(config["size"])<args.k:
                raise ValueError("Engine size cannot be smaller than k")
            name=config.get("name",path)
            if name in reports:
                raise ValueError("Duplicate engine name: "+name)
            reports[name]=enrich(evaluate(cases,make_search(config),args.k,extended=True),True)
        comparisons={}
        if args.compare or args.max_regression is not None:
            base=next(iter(reports))
            for name in list(reports)[1:]:
                comparisons[name]=compare(reports[base],reports[name])
                reports[name]["comparison"]={"baseline":base,**comparisons[name]}
        result=json.dumps(reports,indent=2,ensure_ascii=False)
        if args.output:
            Path(args.output).write_text(result+"\n",encoding="utf-8")
        else:
            print(result)
        if args.csv:
            write_csv(reports,args.csv)
        if args.html:
            Path(args.html).write_text(html_report(reports),encoding="utf-8")
        if args.min_ndcg is not None and any(r["mean"]["ndcg"]<args.min_ndcg for r in reports.values()):
            return 1
        if args.max_regression is not None and any(c["mean_delta_ndcg"] < -args.max_regression for c in comparisons.values()):
            return 1
        return 0
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print("searchbench: "+str(exc),file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
