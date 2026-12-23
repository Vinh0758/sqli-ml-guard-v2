"""Recompute aligned request margins for V26. Keep all raw fields in memory."""
import json
from pathlib import Path
import runpy

import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
context = runpy.run_path(str(ROOT / "scripts/156_context_v25.py"))
old, prep, prior = context["old"], context["prep"], context["prior"]
from sqliguard.dataio import group_key
from sqliguard.hybrid import LIMIT
from sqliguard.tiny_transformer import score

OUT = ROOT / "data/processed/v26"


def datasets():
    texts, starts, n = old["student"]["selection"]["development"]()
    yield "dev", [(texts[i:j], int(k < n)) for k, (i, j) in
                  enumerate(zip(starts, np.r_[starts[1:], len(texts)]))]
    extra = set(prep["survey"]["ecml"]["index"]["INDEX"].read_text().splitlines())
    for name, rows in old["sources"]():
        extra.update(prior["digest"](group_key(t)).hex() for a, _ in rows for t in a)
        yield name, rows
    yield "train", context["training"](extra)[0]


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    OUT.mkdir(exist_ok=True, parents=True)
    bundle, mono, classifiers = prep["load"]()
    nets = []
    for version in ("v22", "v23"):
        row = json.loads((ROOT / f"reports/{version}_selection.json").read_text())["selected"]
        nets.append((old["student"]["load"](row, ROOT / "models" / version), row["cutoff"]))
    for name, rows in datasets():
        texts = [s for a, _ in rows for s in a]
        starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
        y = np.array([label for _, label in rows])
        groups = [json.dumps(sorted(prior["shape"](group_key(t)) for t in a)) for a, _ in rows]
        ids = np.unique(groups, return_inverse=True)[1]
        cnn, lr = prep["v"]["ev"]["v8"]["score"](texts, bundle)
        margin = prep["sel"]["base"]["design"](dict(cnn=cnn, lr=lr), mono)[:, 0]
        with np.load(context["OUT"] / f"{name}.npz") as d:
            for k, a in (("starts", starts), ("ids", ids), ("y", y)):
                np.testing.assert_array_equal(a, d[k])
            np.testing.assert_allclose(margin, d["margin"], atol=1e-5)
            split = d["split"]
        fields = [margin]
        for model, rule in classifiers[1:]:
            fields.append(prep["sel"]["predict"](model, texts)-rule["cutoff"])
        for net, threshold in nets:
            fields.append(score(net, texts, LIMIT).astype(float)-threshold)
        x = np.maximum.reduceat(np.column_stack(fields), starts, axis=0)
        key = "vyy_positive" if name == "train" else name
        np.savez(OUT / f"{key}.npz", x=x, y=y, ids=ids, split=split)
        print(key, len(y), flush=True)


if __name__ == "__main__":
    main()
