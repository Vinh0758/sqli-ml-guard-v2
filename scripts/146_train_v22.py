"""Matched fine-tuning controls for source weighting and V13 distillation."""
import hashlib
import json
from pathlib import Path
import runpy
import time

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
teacher = runpy.run_path(str(ROOT / "scripts/145_teacher_v22.py"))
selection = runpy.run_path(str(ROOT / "scripts/141_select_v20.py"))
from sqliguard.hybrid import Hybrid, LIMIT
from sqliguard.tiny_transformer import encode

OUT = ROOT / "models/v22"
ARMS = ("labels", "balanced", "distill", "both")


def weights(sources):
    _, ids, counts = np.unique(sources, return_inverse=True, return_counts=True)
    return torch.tensor(len(ids)/(len(counts)*counts[ids]), dtype=torch.float32)


def objective(logits, labels, margins, weight, distill):
    hard = F.binary_cross_entropy_with_logits(logits, labels, reduction="none")
    if distill:
        soft = F.binary_cross_entropy_with_logits(logits/2, (margins/2).sigmoid(), reduction="none")
        hard = .5*hard + 2*soft
    return (weight*hard).mean()


def dataset():
    torch.set_num_threads(4)
    path = teacher["v8"]["TRAIN"]
    frame = pd.read_csv(path, keep_default_na=False)
    with np.load(teacher["OUT"]) as data:
        if (data["digest"].item() != hashlib.sha256(path.read_bytes()).hexdigest()
                or data["hashes"].tolist() != teacher["base"]["REF"]["hashes"]
                or not np.array_equal(data["idx"], teacher["sample"](frame))):
            raise ValueError("Stale teacher scores")
        frame = frame.iloc[data["idx"]]
        margins = torch.tensor(data["margins"], dtype=torch.float32)
    if not torch.isfinite(margins).all():
        raise ValueError("Invalid teacher scores")
    return frame, margins


def fit(frame, margins, variants, out):
    x = encode(frame.Sentence, LIMIT)
    y = torch.tensor(frame.Label.to_numpy(), dtype=torch.float32)
    out.mkdir(exist_ok=True, parents=True)
    report = dict(sources=frame.source.value_counts().to_dict(), epochs=[])
    for arm, (w, distill) in variants.items():
        torch.manual_seed(42)
        net = selection["load"](3, Hybrid, ROOT / "models/v21").train()
        opt = torch.optim.AdamW(net.parameters(), lr=.0004)
        for epoch in (1, 2):
            start = time.perf_counter()
            total = 0.
            for idx in torch.randperm(len(y)).split(512):
                opt.zero_grad(set_to_none=True)
                loss = objective(net(x[idx]), y[idx], margins[idx], w[idx], distill)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 1.)
                opt.step()
                total += loss.item()*len(idx)
            file = out / f"{arm}_{epoch}.pt"
            torch.save(net.state_dict(), file)
            row = dict(arm=arm, epoch=epoch, loss=total/len(y), seconds=time.perf_counter()-start,
                       sha256=hashlib.sha256(file.read_bytes()).hexdigest())
            print(row, flush=True)
            report["epochs"].append(row)
    (ROOT / f"reports/{out.name}_training.json").write_text(json.dumps(report, indent=2)+"\n")


def main():
    frame, margins = dataset()
    variants = {arm: (weights(frame.source) if arm in ("balanced", "both") else torch.ones(len(frame)),
                      arm in ("both", "distill")) for arm in ARMS}
    fit(frame, margins, variants, OUT)


if __name__ == "__main__":
    main()
