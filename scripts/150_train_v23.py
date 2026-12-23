"""Audit repeated groups and reduce dominant template weights within each source."""
import json
from pathlib import Path
import runpy

import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/146_train_v22.py"))
shape = train["teacher"]["base"]["prep"]["micro"]["prior"]["shape"]
from sqliguard.dataio import group_key

OUT = ROOT / "models/v23"


def reweight(frame, power):
    frequency = frame.groupby(["source", "Label", "template"]).Label.transform("size")
    mass = frequency.astype(float)**(-power)
    # Preserve the V22 source totals and class proportions within source.
    cell = [frame.source, frame.Label]
    mass /= mass.groupby(cell).transform("mean")
    return train["weights"](frame.source)*torch.tensor(mass.to_numpy(), dtype=torch.float32)


def main():
    frame, margins = train["dataset"]()
    all_rows = pd.read_csv(train["teacher"]["v8"]["TRAIN"], keep_default_na=False)
    keys = all_rows.Sentence.map(group_key)
    conflicts = int((all_rows.groupby(keys).Label.nunique() > 1).sum())
    if conflicts:
        raise ValueError("Conflicting training groups")
    full = dict(rows=len(keys), unique=int(keys.nunique()), conflicts=conflicts)
    frame = frame.assign(template=keys.loc[frame.index].map(shape))
    audit = {}
    for name, group in frame.groupby("source"):
        freq = group.groupby(["Label", "template"]).size()
        audit[name] = dict(rows=len(group), cells=len(freq), largest=int(freq.max()),
                           teacher_disagreements=int(((margins.numpy()[frame.source.eq(name).to_numpy()] >= 0)
                                                       != group.Label.to_numpy()).sum()))
    result = dict(training=full, subset=audit)
    print(result, flush=True)
    (ROOT / "reports/v23_audit.json").write_text(json.dumps(result, indent=2)+"\n")
    variants = {arm: (reweight(frame, power), True) for arm, power in
                (("mild", .25), ("sqrt", .5), ("equal", 1.))}
    train["fit"](frame, margins, variants, OUT)


if __name__ == "__main__":
    main()
