"""Offline weight sensitivity study. Preserve all V44 evaluation inputs."""
import importlib
import json
import numpy as np
from threadpoolctl import threadpool_limits

study = importlib.import_module("202_validate_v44")
v = study.v


def split_fp(keys, y, pred):
    starts = keys.str.match(r"^select\b").to_numpy(dtype=bool)
    out = {}
    for name, mask in (("select", starts), ("other", ~starts)):
        rows = mask & (y == 0)
        out[name] = dict(n=int(rows.sum()), fp=int(pred[rows].sum()))
    return out


def evaluate(sets, keys, predictions):
    out = {}
    for name, (_, truth) in sets.items():
        pred = predictions[name]
        out[name] = dict(zip(("tn", "fp", "fn", "tp"),
                             np.bincount(2*truth+pred, minlength=4).tolist()))
    out["normal_groups"] = split_fp(keys, sets["mendeley"][1], predictions["mendeley"])
    return out


@threadpool_limits.wrap(limits=2)
def main():
    hashes, sets, keys, x, y, xx, yy = study.prepare()
    ref = json.loads((v.REPORT/"v44_results.json").read_text())
    if hashes != ref["sha256"]:
        raise ValueError("V44 data changed")
    runs = {}
    for seed in (42, 7, 2026):
        runs[seed] = {}
        for weight in (None, .5, .05, .1, .25):
            clf = v.SGDClassifier(loss="log_loss", alpha=1e-5, max_iter=25,
                                  tol=None, random_state=seed)
            if weight is None:
                clf.fit(x, y)
            else:
                weights = np.ones(len(yy), dtype=np.float32)
                weights[len(y):] = weight
                clf.fit(xx, yy, sample_weight=weights)
            result = evaluate(sets, keys, {k: clf.predict(m) for k, (m, _) in sets.items()})
            if weight in (None, .5):
                key = "baseline" if weight is None else "v43"
                if any(result[k] != ref["runs"][str(seed)][k][key] for k in sets):
                    raise ValueError("V44 counts changed")
            runs[seed]["baseline" if weight is None else str(weight)] = result
            print(seed, weight, result["kaggle"]["tp"], result["mendeley"]["tp"],
                  result["normal_groups"], flush=True)
    (v.REPORT/"v45_results.json").write_text(
        json.dumps(dict(sha256=hashes, runs=runs), indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
