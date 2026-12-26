"""Offline aggregate inventory. No user data or per-event output in reports."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.dataio import group_key
from sqliguard.normalize import normalize


def audit(d, sets, shape):
    cols = ["event_id", "attack_type", "payload"]
    if d.empty or any(d[c].str.strip().eq("").any() for c in cols) or not d.event_id.is_unique:
        raise ValueError("Missing values or duplicate event IDs")
    keys = d.payload.map(group_key)
    unique = set(keys) - {""}
    prior = set().union(*sets.values())
    fresh = unique - prior
    shapes = {shape(k) for k in fresh}
    label_counts = d.attack_type.groupby(keys).nunique()
    ambiguous = set(label_counts[label_counts > 1].index)
    return dict(rows=len(d), columns=len(d.columns), blank_cells=sum(
        int(d[c].str.strip().eq("").sum()) for c in d),
        labels=d.attack_type.value_counts().to_dict(),
        blocked=d.is_blocked.value_counts().to_dict(),
        distinct=int(d.payload.nunique()), normalized=int(d.payload.map(normalize).nunique()),
        empty_key_rows=int(keys.eq("").sum()), groups=len(unique),
        multi_label_groups=len(ambiguous & unique),
        overlap={name: len(unique & s) for name, s in sets.items()},
        overlap_union=len(unique & prior), fresh_groups=len(fresh),
        fresh_rows=int(keys.isin(fresh).sum()), fresh_shapes=len(shapes),
        unseen_shapes=len(shapes - {shape(k) for k in prior}),
        largest_group_rows=int(keys.value_counts().max()))


def main():
    src = ROOT / "data/raw/user_dataset/sqli_hard.csv"
    d = pd.read_csv(src, dtype=str, keep_default_na=False, engine="python")
    ref = runpy.run_path(str(ROOT / "scripts/194_overlap_v40.py"))
    sets, counts, _, _ = ref["collect_sets"]()
    reports = ROOT / "reports"
    if counts != json.loads((reports / "v40_overlap.json").read_text())["counts"]:
        raise ValueError("V40 inventory changed")
    shape = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))["shape"]
    out = audit(d, sets, shape)
    out["sha256"] = hashlib.sha256(src.read_bytes()).hexdigest()
    out["status"] = "quarantine"
    print(out)
    (reports / "v43_inventory.json").write_text(json.dumps(out, indent=2)+"\n")


if __name__ == "__main__":
    main()
