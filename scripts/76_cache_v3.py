"""Cache only scores, group digests and source labels for V3 research."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import joblib
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from sqliguard.charcnn import encode, load_checkpoint, predict
from sqliguard.dataio import group_key

CACHE = ROOT/"data/processed/v3"


def scores(texts, lr, net, vocab):
    order = np.argsort([len(s) for s in texts], kind="stable")
    out = np.zeros((len(order), 2))
    for i in range(0, len(order), 1024):
        idx = order[i:i+1024]
        batch = [texts[j] for j in idx]
        out[idx, 0] = lr.predict_proba(batch)[:,1]
        out[idx, 1] = predict(net, [encode(s,vocab) for s in batch])[0].numpy()
    return out


def main():
    torch.set_num_threads(2)
    CACHE.mkdir(exist_ok=True, parents=True)
    base = runpy.run_path(str(ROOT/"scripts/74_compare_v2.py"))
    shape = runpy.run_path(str(ROOT/"scripts/72_split_v2.py"))["shape"]
    ref = json.loads((ROOT/"reports/comparison_v2.json").read_text())
    folder = ROOT/"models/v2"
    for name, digest in ref["sha256"].items():
        if hashlib.sha256((folder/name).read_bytes()).hexdigest() != digest:
            raise ValueError("V2 checkpoint mismatch")
    lr = joblib.load(folder/"lr.joblib")
    net, vocab = load_checkpoint(folder/"charcnn.pt")
    known = set(base["read"](base["CACHE"]/"train.csv").Sentence.map(group_key))
    for name, frame in base["sources"]():
        print(name, len(frame), flush=True)
        keys = frame.Sentence.map(group_key)
        if known.intersection(keys):
            raise ValueError("Overlapping data")
        known.update(keys)
        if name == "rb":
            keys = keys.map(shape)
        groups = keys.map(lambda s: hashlib.sha256(s.encode()).hexdigest()[:16])
        p = scores(frame.Sentence.tolist(),lr,net,vocab)
        old = np.where((p[:,0]>=.2)&(p[:,0]<=.8),p[:,1],p[:,0]) >= .5
        check = ref["sources"][name]
        if len(frame) != check["rows"] or old.sum() != check["alerts"]["cascade"]:
            raise ValueError("V2 benchmark changed")
        y = frame.Label.to_numpy() if "Label" in frame else np.full(len(frame),-1)
        np.savez(CACHE/f"{name}.npz", scores=p, y=y, groups=groups.to_numpy(dtype="U16"))


if __name__ == "__main__":
    main()
