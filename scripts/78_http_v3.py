"""Read HTTP fixtures as data. No requests are sent."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from time import perf_counter_ns
from urllib.parse import parse_qsl

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from sqliguard.field_context import tagged, json_fields
from sqliguard.cascade import Cascade
from sqliguard.charcnn import encode, predict
from sqliguard.dataio import group_key
from sqliguard.middleware import MAX_FIELDS, MAX_CHARS
from sqliguard.routing import load_candidate, V2


def fields(text):
    header, _, body = text.replace("\r\n","\n").partition("\n\n")
    target = header.split("\n",1)[0].split(" ")[1]
    values = [tagged(k, v) for k,v in parse_qsl(target.partition("?")[2], max_num_fields=MAX_FIELDS) if v]
    mime = re.search(r"(?im)^content-type:\s*([^;\s]+)", header)
    if body and mime and (mime[1].lower()=="application/json" or mime[1].lower().endswith("+json")):
        values.extend(v for v in json_fields(body) if v)
    if len(values)>MAX_FIELDS or any(len(v)>MAX_CHARS for v in values):
        raise ValueError("Limit")
    return values


def benchmark(function, samples):
    for values in samples[:10]:
        function(values)
    times = []
    for values in samples:
        start = perf_counter_ns()
        function(values)
        times.append((perf_counter_ns()-start)/1e6)
    return dict(zip(["p50","p95"],np.percentile(times,[50,95]).tolist()))


def fixtures():
    path = ROOT/"data/raw/http_waf.parquet"
    data = pd.read_parquet(path,columns=["text","label"])
    train = pd.read_csv(ROOT/"data/processed/v2/train.csv",keep_default_na=False)
    known = set(train.Sentence.map(group_key))
    # Also reject any group from the three threshold-selection sources.
    for filename in ["processed/kaggle_val.csv","processed/v2/rb_dev.csv",
                     "interim/mendeley_candidates.csv"]:
        known.update(pd.read_csv(ROOT/"data"/filename,keep_default_na=False,
                                 usecols=["Sentence"]).Sentence.map(group_key))
    pool, seen, stats = [], set(), Counter()
    for text, label in data.itertuples(index=False):
        try:
            values = fields(text)
        except (ValueError,IndexError,RecursionError):
            stats["invalid_or_limit"] += 1
            continue
        keys = tuple(sorted(group_key(s) for s in values))
        if not keys or not all(keys):
            stats["no_usable_fields"] += 1
        elif known.intersection(keys):
            stats["prior_overlap"] += 1
        elif keys in seen:
            stats["duplicate"] += 1
        else:
            seen.add(keys)
            pool.append((values,label))
    return path, data, pool, stats


def main():
    torch.set_num_threads(2)
    v3 = load_candidate(ROOT/"models")
    v2 = Cascade(v3.lr,v3.cnn,v3.vocab,*V2)
    path, data, pool, stats = fixtures()
    report = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),raw=len(data),
                  excluded=dict(stats), eligible=len(pool),labels={},latency_ms={})
    for label in ("benign","malicious"):
        requests = [v for v,y in pool if y==label]
        result = {"requests":len(requests)}
        for name,model in [("v2",v2),("v3",v3)]:
            result[name] = sum(any(r.label for r in model.classify(v)) for v in requests)
        report["labels"][label] = result
    rng = np.random.default_rng(42)
    samples = [pool[i][0] for i in rng.permutation(len(pool))[:300]]
    report["timed_requests"] = len(samples)
    for k,fn in [("v2",v2.classify),("v3",v3.classify),
                 ("cnn",lambda batch:predict(v3.cnn,[encode(s,v3.vocab) for s in batch]))]:
        report["latency_ms"][k] = benchmark(fn,samples)
    if sum(stats.values())+len(pool)!=len(data):
        raise ValueError("Unexpected counts")
    print(report)
    (ROOT/"reports/v3_http.json").write_text(json.dumps(report,indent=2)+"\n","utf8")


if __name__=="__main__":
    main()
