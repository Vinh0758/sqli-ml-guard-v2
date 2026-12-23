"""Train four epochs on the V7 split without looking at survey results."""
import hashlib
import json
from pathlib import Path
import runpy
import time

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
v8 = runpy.run_path(str(ROOT / "scripts/107_select_v8.py"))
from sqliguard.tiny_transformer import TinyTransformer, encode, score

OUT = ROOT / "models/v20"


def main(factory=TinyTransformer, limit=128, out=OUT):
    torch.manual_seed(42)
    torch.set_num_threads(4)
    digest = hashlib.sha256(v8["TRAIN"].read_bytes()).hexdigest()
    if digest != json.loads((ROOT / "reports/v8_training.json").read_text())["train_sha256"]:
        raise ValueError("Training split changed")
    frame = pd.read_csv(v8["TRAIN"], keep_default_na=False)
    x = encode(frame.Sentence, limit)
    y = torch.tensor(frame.Label.to_numpy(), dtype=torch.float32)
    net = factory()
    opt = torch.optim.AdamW(net.parameters(), lr=.002)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 4, eta_min=.0002)
    out.mkdir(parents=True, exist_ok=True)
    log = []
    for epoch in range(1, 5):
        start = time.perf_counter()
        total = 0.
        for idx in torch.randperm(len(y)).split(512):
            opt.zero_grad(set_to_none=True)
            loss = torch.nn.functional.binary_cross_entropy_with_logits(net(x[idx]), y[idx])
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.)
            opt.step()
            total += loss.item()*len(idx)
        schedule.step()
        path = out / f"epoch{epoch}.pt"
        torch.save(net.state_dict(), path)
        log.append(dict(epoch=epoch, loss=total/len(y), seconds=time.perf_counter()-start,
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        print(log[-1], flush=True)
    report = dict(train_sha256=digest, n=len(y), parameters=sum(p.numel() for p in net.parameters()), epochs=log)
    (ROOT / f"reports/{out.name}_training.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
