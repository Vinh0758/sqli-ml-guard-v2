"""Count unverified labels separately. No raw values, training or model selection."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
http = runpy.run_path(str(ROOT / "scripts/96_http_sources.py"))
from sqliguard.dataio import group_key
from sqliguard.labeling import attack_type


def audit(frame, prior, shape, index_path=None):
    valid_pair = frame.text_label.map({"normal": 0, "SQLi": 2, "XSS": 1})
    if not valid_pair.equals(frame.Label):
        raise ValueError("Inconsistent labels")
    frame = frame[frame.Label.isin([0, 2])].copy()
    frame["key"] = frame.Payload.map(group_key)
    frame["template"] = frame.key.map(shape)
    mixed = frame.groupby("key").Label.transform("nunique").gt(1)
    usable = frame.Payload.str.len().between(1, 1000) & frame.key.ne("") & ~mixed
    unique = frame[usable & ~frame.key.isin(prior)].drop_duplicates("key")
    templates = set(map(shape, prior))
    fresh = unique[~unique.template.isin(templates)]
    positives = fresh.loc[fresh.Label.eq(2), "Payload"]
    if index_path is not None:
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index = fresh[["text_label"]].copy()
        index["heuristic"] = [attack_type(s, int(y == 2)) for s, y in zip(fresh.Payload, fresh.Label)]
        index.to_csv(index_path, index_label="file_row_zero_based")
    return dict(raw_labels=frame.text_label.value_counts().to_dict(), mixed_rows=int(mixed.sum()),
                seen_rows=int(frame.key.isin(prior).sum()),
                new_groups=unique.text_label.value_counts().to_dict(),
                outside_prior_templates=fresh.text_label.value_counts().to_dict(),
                distinct_templates=fresh.template.nunique(),
                heuristic_families=dict(Counter(attack_type(s, 1) for s in positives)))


def main():
    path = ROOT / "data/raw/web_attacks.csv"
    shape = runpy.run_path(str(ROOT / "scripts/72_split_v2.py"))["shape"]
    prior = http["prior_keys"]()
    counts = {k: Counter() for k in ("micro", "bench", "waf_v2")}
    for *_, values in http["records"](counts):
        prior.update(group_key(s) for s in values if isinstance(s, str))
    data = pd.read_csv(path, keep_default_na=False)
    report = audit(data, prior, shape, ROOT / "data/interim/web_attacks_review_index.csv")
    report.update(raw=len(data), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  status="unverified_provenance_and_license")
    print(report)
    (ROOT / "reports/candidate_audit.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
