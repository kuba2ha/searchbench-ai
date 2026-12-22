"""Self-contained, escaped HTML reports."""
from html import escape

def html_report(reports):
    def e(value):
        return escape(str(value), quote=True)
    sections=[]
    for name, report in reports.items():
        stats="".join("<div class='metric'><small>"+e(key)+"</small><strong>"+format(value,".3f")+"</strong></div>" for key,value in report["mean"].items())
        rows=[]
        for row in report["cases"]:
            score=row["ndcg"]
            rows.append("<tr><td>"+e(row["query"])+"</td><td>"+e(row["category"])+"</td><td><meter min='0' max='1' value='"+str(score)+"'></meter> "+format(score,".3f")+"</td><td>"+format(row["mrr"],".3f")+"</td><td>"+format(row["recall"],".3f")+"</td><td>"+e(round(row["latency_ms"],2) if "latency_ms" in row else "—")+"</td></tr>")
        groups="".join("<li>"+e(key)+": "+format(value["ndcg"],".3f")+"</li>" for key,value in report.get("categories",{}).items())
        comparison=report.get("comparison")
        comparison_html=""
        if comparison:
            comparison_html="<div class='comparison'><h3>Regression analysis vs "+e(comparison["baseline"])+"</h3><p>Mean NDCG change: "+format(comparison["mean_delta_ndcg"],"+.3f")+" · 95% bootstrap interval: "+e([round(v,3) for v in comparison["ci95"]])+"</p><p>"+e(comparison["improved"])+" improved · "+e(comparison["regressed"])+" regressed · "+e(comparison["unchanged"])+" unchanged</p><ul>"+"".join("<li>"+e(row["query"])+": "+format(row["delta_ndcg"],"+.3f")+"</li>" for row in comparison["worst_queries"])+"</ul></div>"
        sections.append("<section><h2>"+e(name)+"</h2><p>"+e(report["count"])+" queries · cutoff "+e(report["k"])+"</p><div class='metrics'>"+stats+"</div><h3>NDCG by category</h3><ul>"+groups+"</ul>"+comparison_html+"<div class='scroll'><table><thead><tr><th>Query</th><th>Category</th><th>NDCG</th><th>MRR</th><th>Recall</th><th>ms</th></tr></thead><tbody>"+"".join(rows)+"</tbody></table></div></section>")
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SearchBench AI report</title><style>
    *{box-sizing:border-box}body{font:15px system-ui;background:#101522;color:#e6edf7;margin:auto;max-width:1120px;padding:32px}h1{font-size:38px}p,small{color:#a7b5ca}section{border:1px solid #344057;border-radius:16px;padding:24px;margin:24px 0;background:#171e2d}.metrics{display:flex;flex-wrap:wrap;gap:12px}.metric{flex:1;min-width:120px;padding:16px;background:#252e42;border-radius:10px}.metric strong{display:block;font-size:26px;margin-top:8px}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;text-align:left}td,th{padding:10px;border-bottom:1px solid #344057}meter{width:72px}h2{overflow-wrap:anywhere}.comparison{border-left:3px solid #9aa8fa;padding:4px 16px;margin:20px 0;background:#20283a}
    </style><main><p>SEARCHBENCH / EVALUATION</p><h1>Search quality report</h1><p>Binary or graded relevance · higher quality scores are better · offline reports omit latency</p>"""+ "".join(sections)+"</main></html>"
