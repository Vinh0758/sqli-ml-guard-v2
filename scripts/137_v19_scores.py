"""Compute aligned field scores offline. No request contents in score files."""
import hashlib
import json
from pathlib import Path
import runpy

import joblib
import numpy as np
import torch
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
survey = runpy.run_path(str(ROOT / "scripts/136_compare_http.py"))
neural = runpy.run_path(str(ROOT / "scripts/130_train_v16.py"))
v, sel, micro = survey["v"], survey["sel"], survey["micro"]
from sqliguard.dataio import group_key

OUT = ROOT / "data/processed/v19"


def load():
    bundle = v["ev"]["v8"]["models"]()
    if bundle[-1] != sel["base"]["REF"]["hashes"]:
        raise ValueError("Different base checkpoints")
    models = []
    for name in ("16", "18", "18_low"):
        ref = json.loads((ROOT / f"reports/v{name}_selection.json").read_text())
        path = neural["MODEL"] if name == "16" else ROOT / f'models/v18/{ref["selected"]["leaves"]}.joblib'
        if hashlib.sha256(path.read_bytes()).hexdigest() != (ref if name == "16" else ref["selected"])["sha256"]:
            raise ValueError("Checkpoint mismatch")
        models.append((joblib.load(path), ref["selected"]))
    return bundle, joblib.load(v["MODEL"]), models


def save(name, rows, models):
    bundle, mono, ((mlp, rule), (char, _), (word, _)) = models
    texts = [t for a, _ in rows for t in a]
    starts = np.cumsum([0]+[len(a) for a, _ in rows[:-1]])
    cnn, lr = v["ev"]["v8"]["score"](texts, bundle)
    x = sel["base"]["design"](dict(cnn=cnn, lr=lr), mono)
    m, c = neural["adjust"]([(x[:, 0], neural["correction"](mlp, x))], rule["gate"])[0]
    groups = [json.dumps(sorted(micro["prior"]["shape"](group_key(t)) for t in a)) for a, _ in rows]
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / f"{name}.npz", original=m, adjusted=m+rule["scale"]*c-rule["cutoff"],
             char=sel["predict"](char, texts), word=sel["predict"](word, texts),
             starts=starts, y=np.array([y for _, y in rows]), ids=np.unique(groups, return_inverse=True)[1])
    print(name, len(rows), flush=True)


@threadpool_limits.wrap(limits=2)
def main():
    torch.set_num_threads(2)
    models = load()
    p = runpy.run_path(str(ROOT / "scripts/113_http_v10.py"))["development"]()[0]
    n = runpy.run_path(str(ROOT / "scripts/110_http_dev.py"))["development"]()[0]
    save("dev", [([t], y) for t, y in p]+[(a, 0) for a in n], models)
    old = survey["ecml"]["screened"]()[0]
    save("ecml", old, models)
    save("vyy", survey["new_rows"](old)[0], models)
    _, texts, y, starts = next(v["ev"]["datasets"]())
    save("http", [(texts[i:j], label) for i, j, label in zip(starts, np.r_[starts[1:], len(texts)], y)], models)
    save("modsec", micro["e"]["wp"]["screened"]()[2], models)
    save("micro", micro["screening"]()[3], models)


if __name__ == "__main__":
    main()
