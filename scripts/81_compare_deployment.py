"""Compare fixed candidates offline on matched inputs. Never load frozen data."""
from pathlib import Path
import sys
import json
import runpy

import numpy as np
import torch
import joblib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from sqliguard.cascade import Cascade, Result
from sqliguard.charcnn import load_checkpoint, predict, encode, ATTACKS
from sqliguard.routing import load_candidate, V2, route, dev_mask
from sqliguard.evaluation import grouped


class Standalone:
    def __init__(self, model):
        self.model = model

    def classify(self, values):
        x = [encode(s,self.model.vocab) for s in values]
        prob, kind = predict(self.model.cnn,x)
        return [Result(int(p>=.5),"cnn",p,ATTACKS[k] if p>=.5 else None)
                for p,k in zip(prob.tolist(),kind.tolist())]


def main():
    torch.set_num_threads(2)
    models = ROOT/"models"
    v3 = load_candidate(models)
    v2 = Cascade(v3.lr,v3.cnn,v3.vocab,*V2)
    net,vocab = load_checkpoint(models/"kaggle_charcnn.pt")
    v1 = Cascade(joblib.load(models/"kaggle_lr.joblib"),net,vocab,*V2)
    methods = {"v1":v1,"v2":v2,"v3":v3,"cnn":Standalone(v3)}
    result = {"holdout":{}, "http":{}, "timing_ms":{}, "seed":42, "bootstrap":2000}
    http = runpy.run_path(str(ROOT/"scripts/78_http_v3.py"))
    _,_,pool,_ = http["fixtures"]()
    for label in ("benign","malicious"):
        rows = [v for v,y in pool if y==label]
        counts = {"n":len(rows)}
        for name,model in methods.items():
            counts[name] = sum(any(r.label for r in model.classify(v)) for v in rows)
        result["http"][label] = counts
        print(label,counts,flush=True)
    rng = np.random.default_rng(42)
    samples = [pool[i][0] for i in rng.permutation(len(pool))[:300]]
    for name,model in methods.items():
        result["timing_ms"][name] = http["benchmark"](model.classify,samples)
    sources = runpy.run_path(str(ROOT/"scripts/74_compare_v2.py"))
    for name,d in sources["sources"]():
        if name not in ("kaggle","rb","mendeley"):
            continue
        with np.load(ROOT/f"data/processed/v3/{name}.npz") as a:
            mask = ~dev_mask(a["groups"])
            scores,y,groups = a["scores"][mask],a["y"][mask],a["groups"][mask]
        np.testing.assert_array_equal(y,d.Label.to_numpy()[mask])
        with np.load(ROOT/f"data/processed/v2/{name}_paired.npz") as a:
            import hashlib
            import pandas as pd
            digest = hashlib.sha256(pd.util.hash_pandas_object(
                d[["Sentence","Label"]],index=False).values.tobytes()).hexdigest()
            if str(a["digest"]) != digest:
                raise ValueError("Mismatched V1 inputs")
            first = a["pred"][mask,3]
        pred = {"v1":first, "v2":route(scores,V2)[0],
                "v3":route(scores,(v3.low,v3.high))[0], "cnn":(scores[:,1]>=.5).astype(int)}
        pred["new_v3"] = pred["cnn"]
        metrics = grouped(y,pred,groups)
        metrics.pop("new_v3")
        metrics["cnn_minus_v3_f1"] = metrics.pop("paired_changes")["v3"]
        result["holdout"][name] = {"n":len(y),"metrics":metrics}
        print(name,[(k,m["fp"],m["fn"]) for k,m in metrics.items() if "fp" in m],flush=True)
    (ROOT/"reports/deployment_comparison.json").write_text(
        json.dumps(result,indent=2,allow_nan=False)+"\n","utf8")


if __name__ == "__main__":
    main()
