"""Paired offline detection and weak family-label diagnostics at a fixed threshold."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.charcnn import ATTACKS, encode, load_checkpoint, predict
from sqliguard.dataio import group_key
from sqliguard.labeling import attack_type
from sqliguard.routing import dev_mask


def evaluate(y, families, scores, kinds):
    pos = y == 1
    detected = scores >= .5
    tp = int((pos & detected).sum())
    fp = int((~pos & detected).sum())
    fn = int((pos & ~detected).sum())
    rows = {}
    for i, family in enumerate(ATTACKS):
        mask = pos & (families == family)
        n = int(mask.sum())
        hits = int((mask & detected).sum())
        rows[family] = dict(n=n, missed=n-hits, recall=hits/n if n else None,
                            correct_type=int((mask & detected & (kinds == i)).sum()))
    if sum(r["n"] for r in rows.values()) != pos.sum():
        raise ValueError("Unmapped family")
    return dict(n=len(y), fp=fp, fn=fn, tp=tp, tn=len(y)-tp-fn-fp,
                f1=2*tp/(2*tp+fp+fn), families=rows)


def main():
    torch.set_num_threads(2)
    training = json.loads((ROOT / "reports/v4_training.json").read_text())
    models = {}
    for version, key in [("v2", "parent_sha256"), ("v4", "model_sha256")]:
        path = ROOT / f"models/{version}/charcnn.pt"
        if hashlib.sha256(path.read_bytes()).hexdigest() != training[key]:
            raise ValueError("Model changed")
        models[version], vocab = load_checkpoint(path)
        if version == "v2":
            original = vocab
        elif original != vocab:
            raise ValueError("Vocabulary changed")
    report = {}
    for name, texts, y, families in evaluation_sets(ROOT / "data/processed/v2/train.csv"):
        order = np.argsort(list(map(len, texts)), kind="stable")
        scores = {v: np.zeros(len(y)) for v in models}
        kinds = {v: np.zeros(len(y), dtype=int) for v in models}
        for start in range(0, len(order), 1024):
            idx = order[start:start+1024]
            inputs = [encode(texts[i], vocab) for i in idx]
            for version, model in models.items():
                p, k = predict(model, inputs)
                scores[version][idx], kinds[version][idx] = p.numpy(), k.numpy()
        report[name] = {v: evaluate(y, families, scores[v], kinds[v]) for v in models}
        print(name, [(v, r["fp"], r["fn"]) for v, r in report[name].items()], flush=True)
    (ROOT / "reports/v4_evaluation.json").write_text(json.dumps(report, indent=2)+"\n", "utf8")


def evaluation_sets(train_path, *, development=False):
    base = runpy.run_path(str(ROOT / "scripts/74_compare_v2.py"))
    shape = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))["shape"]
    train = base["read"](train_path)
    known = set(train.Sentence.map(group_key))
    train_shapes = {shape(k) for k in train.loc[train.source.eq("rbsqli"), "Sentence"].map(group_key)}
    for name, frame in base["sources"]():
        if name not in ("kaggle", "rb", "mendeley"):
            continue
        keys = frame.Sentence.map(group_key)
        if known.intersection(keys):
            raise ValueError("Group overlap")
        known.update(keys)
        if name == "rb":
            keys = keys.map(shape)
            if train_shapes.intersection(keys):
                raise ValueError("Template overlap")
        groups = keys.map(lambda k: hashlib.sha256(k.encode()).hexdigest()[:16]).to_numpy()
        with np.load(ROOT / f"data/processed/v3/{name}.npz") as cached:
            np.testing.assert_array_equal(groups, cached["groups"])
            np.testing.assert_array_equal(frame.Label, cached["y"])
        mask = dev_mask(groups)
        if not development:
            mask = ~mask
        data = frame.loc[mask]
        y = data.Label.to_numpy()
        texts = data.Sentence.tolist()
        families = data.type.to_numpy() if name == "rb" else np.array([attack_type(s, int(label)) for s, label in zip(texts, y)])
        yield name, texts, y, families


if __name__ == "__main__":
    main()
