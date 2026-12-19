"""Offline evidence review, no training labels or request replay."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy

import joblib
import pandas as pd

audit = runpy.run_path(str(Path(__file__).with_name("13_external_audit.py")))
ROOT = audit["ROOT"]
from sqliguard.dataio import group_key, read_kaggle


def evidence(n):
    """Review hints only. Independent of model output and WAF rule number."""
    words = set(re.findall(r"\b[a-z_]+\b", n))
    logic = bool(words & {"and", "or", "xor"})
    comparison = bool(re.search(r"[=<>]", n))
    quoted = "'" in n or '"' in n
    if re.search(r"\b(?:pg_sleep|sleep|benchmark|randomblob)\(", n) and (
        logic or words & {"select", "if"}):
        return "strong", "delay_context"
    if ({"waitfor", "delay"} <= words and quoted) or (
        "dbms_pipe" in words and "chr" in words):
        return "strong", "delay_context"
    if {"union", "select"} <= words:
        return "strong", "combined_query"
    if words & {"extractvalue", "updatexml"} and words & {"concat", "select", "version"}:
        return "strong", "xml_expression"
    if {"select", "from"} <= words and words & {"information_schema", "version"}:
        return "strong", "metadata_query"
    if logic and comparison and quoted and re.search(
            r"""\b(?:and|or)\b\s*\(*\s*['"]?\w+['"]?\s*[=<>]""", n):
        return "probable", "conditional_expression"
    if "select" in words or (logic and comparison):
        return "uncertain", "partial_structure"
    if comparison and quoted and re.search(r"<[a-z]+\b", n):
        return "uncertain", "markup_like"
    if comparison and quoted:
        return "uncertain", "ambiguous_comparison"
    return "uncertain", "insufficient"


def preview(value):
    value = re.sub(r"(?i)https?://[^\s'\"<>]+", "[URL]", value)
    value = re.sub(r"[\w.+-]+@[\w.-]+", "[EMAIL]", value)
    value = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "[IP]", value)
    return re.sub(r"\d{9,}|[A-Za-z0-9_-]{32,}", "[MASK]", value)


def load_rows():
    raw = audit["RAW"]
    archive = raw / "zenodo_17178461.zip"
    ref = json.loads((ROOT / "reports/external_audit.json").read_text())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ref["sha256"][archive.name]:
        raise ValueError("Archive changed")
    known = set(read_kaggle(raw / "sqli.csv").Sentence.map(group_key))
    values = audit["logs"](archive, {"alerts_transactions": 0})
    df, _ = audit["candidates"](values, known)
    df = df.reset_index(drop=True)
    df["id"] = df.norm.map(lambda n: hashlib.sha256(n.encode()).hexdigest()[:16])
    if not df.id.is_unique or len(df) != ref["zenodo_get"]["rows_outside_kaggle"]:
        raise ValueError("Candidate population changed")
    return df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blind", action="store_true")
    args = parser.parse_args()
    df = load_rows()
    sample = df.sample(n=(len(df)+9)//10, random_state=42)
    out = ROOT / "data/interim/zenodo_manual.csv"
    if not out.exists():
        sample[["id"]].assign(decision="", note="").to_csv(out, index=False, mode="x")
    manual = pd.read_csv(out, dtype=str, keep_default_na=False)
    if manual.id.tolist() != sample.id.tolist():
        raise ValueError("Manual review IDs changed. Preserve prior decisions.")
    if args.blind:
        for row in sample.itertuples():
            print(row.id, json.dumps(preview(row.s), ensure_ascii=True))
        return
    df[["evidence", "reason"]] = [evidence(n) for n in df.norm]
    for key in ["lr", "svm"]:
        model = joblib.load(ROOT / f"models/kaggle_{key}.joblib")
        df[key] = model.predict(df.s)
    df["flags"] = df.lr.astype(str) + df.svm.astype(str)
    df["sample"] = df.id.isin(sample.id)
    df["group"] = pd.factorize(df.key)[0] + 1
    report = ROOT / "reports"
    df.sort_values(["flags", "id"])[["id", "group", "evidence", "reason", "lr", "svm",
                                     "sample"]].to_csv(report / "zenodo_review.csv", index=False)
    counts = pd.crosstab([df.evidence, df.reason], df["flags"], margins=True)
    print(counts.to_string())
    print(pd.crosstab(df.evidence, df["flags"], margins=True))
    print("Distinct groups with neither flag:", df[df["flags"] == "00"].key.nunique())
    counts.to_csv(report / "zenodo_summary.csv")


if __name__ == "__main__":
    main()
