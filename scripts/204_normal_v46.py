"""Offline experiment with reference SQL and normal HTTP query values."""
import base64
import importlib
import json
from urllib.parse import parse_qsl

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

prev = importlib.import_module("203_weights_v45")
v = prev.v


def queries(path, validation):
    values = []
    for row in pd.read_parquet(path).itertuples(index=False):
        if row.source == "ai-waf-dataset" or (row.family, row.label) not in (
                ("benign", 0), ("sqli", 1)):
            continue
        try:
            request = base64.b64decode(row.raw_bytes_b64, validate=True).decode()
            head, _, body = request.replace("\r\n", "\n").partition("\n\n")
            target = head.split("\n", 1)[0].split(" ")[1]
            args = parse_qsl(target.partition("?")[2], max_num_fields=64)
        except (ValueError, IndexError):
            continue
        if body.strip() or ((validation or row.label) and len(args) != 1):
            continue
        values.extend((s, row.label) for _, s in args if 0 < len(s) <= 1000)
    return pd.DataFrame(values, columns=["Sentence", "Label"])


def pick(frame, blocked, limit):
    clean = prev.study.clean(frame, blocked)
    pool = clean[clean.Label.eq(0)]
    return pool.sample(n=min(limit, len(pool)), random_state=42)


@threadpool_limits.wrap(limits=2)
def main():
    raw = v.ROOT / "data/raw"
    files = {n: raw/n for n in ("sql_context.json", "micro_train0.parquet",
                                "micro_val0.parquet", "micro_val1.parquet")}
    hashes = {n: v.sha(p) for n, p in files.items()}
    if hashes["sql_context.json"] != importlib.import_module("98_source_inventory").FILES["sql_context.json"]:
        raise ValueError("SQL source changed")
    tr = queries(files["micro_train0.parquet"], False)
    val = pd.concat([queries(files[f"micro_val{i}.parquet"], True) for i in range(2)],
                    ignore_index=True)
    print("Query candidates", len(tr), len(val), flush=True)
    ojs = importlib.import_module("185_http_v36")
    rows, info = next((r, i) for n, r, i in ojs.prev["surveys"](after=ojs.ojs) if n == "ojs")
    train_idx, test_idx, components = ojs.split_rows(rows)
    saved = np.load(v.DATA/"v36/ojs.npz")
    if components != 290 or not all(np.array_equal(saved[k], idx)
                                    for k, idx in (("train", train_idx), ("test", test_idx))):
        raise ValueError("OJS partition changed")
    hashes["ojs36.csv"] = info["sha256"]
    def subset(idx):
        return pd.DataFrame([(s, 0) for i in idx for s in rows[i][0]],
                            columns=["Sentence", "Label"])
    print("OJS", len(train_idx), len(test_idx), flush=True)
    blocked = set()
    old, sets, keys, _, y, xx, yy = prev.study.prepare(blocked)
    ref = json.loads((v.REPORT/"v45_results.json").read_text())
    if old != ref["sha256"]:
        raise ValueError("V45 data changed")
    vec = v.HashingVectorizer(analyzer="char", ngram_range=(3, 5), n_features=2**19,
                              dtype=np.float32)

    def features(d):
        return vec.transform(d.Sentence.map(v.normalize))

    test = prev.study.clean(val, blocked)
    blocked.update(val.Sentence.map(v.group_key))
    micro = pick(tr, blocked, 4000)
    if len(micro):
        raise ValueError("Recheck MicroData overlap")
    blocked.update(tr.Sentence.map(v.group_key))
    check = subset(test_idx)
    check_clean = prev.study.clean(check, blocked)
    blocked.update(check.Sentence.map(v.group_key))
    sets["http"] = features(check_clean), check_clean.Label.to_numpy(dtype=int)
    pool = subset(train_idx)
    http = pick(pool, blocked, 4000)
    blocked.update(pool.Sentence.map(v.group_key))
    sql = pd.read_json(files["sql_context.json"]).answer
    sql = sql[sql.str.match(r"(?i)^\s*select\b") & sql.str.len().between(1, 1000)]
    sql = pick(pd.DataFrame(dict(Sentence=sql, Label=0)), blocked, 4000)
    sizes = dict(sql=len(sql), http=len(http), validation=len(check_clean))
    print(sizes, flush=True)
    if not all(sizes.values()):
        raise ValueError("Empty source")
    a, b = features(sql), features(http)
    runs = {}
    for seed in (42, 7, 2026):
        runs[seed] = {}
        for name, extras in (("control", []), ("sql", [a]), ("http", [b]), ("both", [a, b])):
            matrix = v.vstack([xx, *extras]) if extras else xx
            labels = np.zeros(matrix.shape[0], dtype=yy.dtype)
            labels[:len(yy)] = yy
            weights = np.ones(len(labels), dtype=np.float32)
            weights[len(y):len(yy)] = .25
            clf = v.SGDClassifier(loss="log_loss", alpha=1e-5, max_iter=25,
                                  tol=None, random_state=seed)
            clf.fit(matrix, labels, sample_weight=weights)
            r = prev.evaluate(sets, keys, {k: clf.predict(m) for k, (m, _) in sets.items()})
            if not extras and {k: r[k] for k in r if k != "http"} != ref["runs"][str(seed)]["0.25"]:
                raise ValueError("Control failed")
            runs[seed][name] = r
            print(seed, name, r["kaggle"]["tp"], r["mendeley"], r["http"], flush=True)
    (v.REPORT/"v46_results.json").write_text(json.dumps(
        dict(sha256={**old, **hashes}, sizes=sizes, micro_validation_unused=len(test),
             runs=runs), indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
