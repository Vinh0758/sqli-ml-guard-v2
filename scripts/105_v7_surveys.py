"""Score fixed HTTP request and full-statement surveys separately, offline."""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
params = runpy.run_path(str(ROOT / "scripts/104_http_params.py"))
from sqliguard.charcnn import encode, predict
from sqliguard.dataio import group_key


def requests(known, *, include_source=False):
    http = runpy.run_path(str(ROOT / "scripts/96_http_sources.py"))
    index = pd.read_csv(ROOT / "data/processed/http_external/index.csv")
    wanted = {(r.file, r.index): (r.request_label, r.fields) for r in index.itertuples()}
    rows = []
    for source, file, i, label, values in http["records"]({s: Counter() for s in ("micro", "bench", "waf_v2")}):
        if (file, i) not in wanted:
            continue
        if wanted.pop((file, i)) != (label, len(values)) or known.intersection(map(group_key, values)):
            raise ValueError("Changed or overlapping HTTP row")
        item = (values, int(label == "sqli"))
        rows.append((*item, source) if include_source else item)
    if wanted or len(rows) != 576:
        raise ValueError("Incomplete HTTP survey")
    return rows


def survey_data():
    survey = runpy.run_path(str(ROOT / "scripts/95_external_superviz.py"))
    shape = params["prior"]["shape"]
    prior = set()
    for file in ("processed/v7/train.csv", "processed/kaggle_val.csv",
                 "processed/v2/rb_dev.csv", "interim/mendeley_candidates.csv"):
        prior.update(pd.read_csv(ROOT / "data" / file, keep_default_na=False,
                                 usecols=["Sentence"]).Sentence.map(group_key))
    rows = requests(prior)
    data, stats = survey["filter_groups"](survey["sample"](), prior, shape)
    data = data.sort_values("full_query", key=lambda s: s.str.len(), kind="stable")
    y = data.label.to_numpy()
    labels = np.array([label for _, label in rows])
    starts = np.cumsum([0]+[len(values) for values, _ in rows[:-1]])
    return rows, labels, starts, data, y, stats


def main(wait):
    torch.set_num_threads(2)
    rows, labels, starts, data, y, stats = survey_data()
    report = dict(filtering=stats, threshold=.5, runs={})
    dictionary = None
    for seed in (42, 43, 44):
        for version in ("v6", "v7"):
            net, vocab = params["checkpoint"](f"expanded_{seed}", wait, version)
            if vocab != dictionary:
                statements = [encode(s, vocab) for s in data.full_query]
                fields = [encode(s, vocab) for values, _ in rows for s in values]
                dictionary = vocab
            scores = predict(net, fields)[0].numpy()
            http = params["metrics"](labels, np.maximum.reduceat(scores, starts))
            sql = params["metrics"](y, predict(net, statements)[0].numpy())
            report["runs"][f"{version}_{seed}"] = dict(http=http, sql=sql)
            print(version, seed, http["fp"], http["fn"], sql["fp"], sql["fn"], flush=True)
    (ROOT / "reports/v7_surveys.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", type=int, default=0)
    main(parser.parse_args().wait)
