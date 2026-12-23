"""Count training disagreements without exporting input text or revising labels."""
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
train = runpy.run_path(str(ROOT / "scripts/146_train_v22.py"))


def main():
    frame, margins = train["dataset"]()
    audit = json.loads((ROOT / "reports/v23_audit.json").read_text())["subset"]
    frame = frame.assign(teacher=(margins.numpy() >= 0).astype(int))
    result = {}
    for name, g in frame.groupby("source"):
        row = dict(n=len(g), label_positive=int(g.Label.sum()),
                   teacher_only=int(((g.Label == 0) & (g.teacher == 1)).sum()),
                   label_only=int(((g.Label == 1) & (g.teacher == 0)).sum()))
        if row["teacher_only"] + row["label_only"] != audit[name]["teacher_disagreements"]:
            raise ValueError("Audit mismatch")
        result[name] = row
    print(result)
    (ROOT / "reports/v23_disagreements.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
