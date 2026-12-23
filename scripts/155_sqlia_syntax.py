"""Optional offline SQL syntax audit. Never execute statements or print raw data."""
from collections import Counter
import json
import logging
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/146_train_v22.py"))
sys.path.insert(0, str(ROOT / "data/interim/v24_parser"))
import sqlglot
from sqlglot import exp


def category(text):
    for dialect in ("mysql", "postgres", "tsql", "sqlite"):
        try:
            trees = [t for t in sqlglot.parse(text, read=dialect, error_level=sqlglot.ErrorLevel.RAISE)
                     if t is not None and not isinstance(t, exp.Semicolon)]
        except (sqlglot.errors.SqlglotError, RecursionError, ValueError):
            continue
        if len(trees) == 1 and isinstance(trees[0], (exp.Query, exp.Insert, exp.Delete,
                                                   exp.Update, exp.Create, exp.Drop, exp.Alter)):
            return type(trees[0]).__name__
    return "unresolved"


def main():
    if sqlglot.__version__ != "26.33.0":
        raise ValueError("Use the pinned parser")
    logging.getLogger("sqlglot").disabled = True
    frame, margins = train["dataset"]()
    audit = json.loads((ROOT / "reports/v24_audit.json").read_text())
    rows = frame.assign(alert=margins.numpy() >= 0)
    result = {}
    for flag, g in rows[(rows.source == "sqlia") & (rows.Label == 0)].groupby("alert"):
        key = "alert" if flag else "no_alert"
        if len(g) != audit[key]["n"]:
            raise ValueError("Audit mismatch")
        result[key] = Counter(map(category, g.Sentence))
    print(result)
    (ROOT / "reports/v24_syntax.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
