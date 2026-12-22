"""Generate a deterministic synthetic benchmark and two keyword baselines."""
import json
import random
from pathlib import Path
import re

PRODUCTS = [
("g1","waterproof motorcycle gloves","rain gauntlets"),
("g2","waterproof touring gloves","rain mitts"),
("h1","full face helmet","integral helmet"),
("h2","modular touring helmet","flip up helmet"),
("j1","mesh motorcycle jacket","summer riding coat"),
("j2","waterproof touring jacket","rain riding coat"),
("b1","waterproof touring boots","rain riding footwear"),
("b2","summer motorcycle boots","ventilated footwear"),
("p1","armored motorcycle pants","protective trousers"),
("p2","rain overpants","waterproof trousers"),
]

def tokens(s):
    return set(re.findall(r"[a-z]+",s.lower()))

def generate(output):
    rng=random.Random(42)
    cases=[]
    rankings={"keyword":{},"expanded":{}}
    def add(query,category,relevant):
        if query in rankings["keyword"]:
            return
        cases.append({"query":query,"category":category,"relevant":relevant})
        q=tokens(query)
        for label in rankings:
            def score(p):
                words=tokens(p[1] + (" "+p[2] if label=="expanded" else ""))
                return (-len(q & words),p[0])
            rankings[label][query]=[p[0] for p in sorted(PRODUCTS,key=score)]
    for pid,title,synonym in PRODUCTS:
        add(title,"exact",[pid])
        add(synonym,"synonym",[pid])
        words=title.split()
        i=rng.randrange(len(words))
        word=words[i]
        if len(word)>2:
            words[i]=word[1]+word[0]+word[2:]
        add(" ".join(words),"typo",[pid])
        add("show me "+title,"natural_language",[pid])
    output.mkdir(parents=True,exist_ok=True)
    for name,value in [("cases",cases),*rankings.items()]:
        (output/(name+".json")).write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path("demo"))
    generate(parser.parse_args().output)
