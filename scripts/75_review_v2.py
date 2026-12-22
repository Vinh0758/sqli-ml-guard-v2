"""Prepare reproducible blind review queues. Never overwrite recorded decisions."""
import hashlib
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"data/processed/v2"


def review_queue(frame, path):
    chosen = frame.sample(n=(len(frame)+9)//10, random_state=42)
    ids = chosen.Sentence.map(lambda s: hashlib.sha256(s.encode()).hexdigest()[:24])
    if not ids.is_unique:
        raise ValueError("Duplicate review IDs")
    if path.exists():
        existing = pd.read_json(path, lines=True, dtype=False)
        if existing.id.tolist() != ids.tolist() or existing.text.tolist() != chosen.Sentence.tolist():
            raise ValueError("Queue changed; preserve existing review decisions")
        return
    records = pd.DataFrame({"id":ids, "text":chosen.Sentence, "decision":"", "note":""})
    with path.open("x",encoding="utf8") as f:
        records.to_json(f,orient="records",lines=True,force_ascii=False)


def main():
    train = pd.read_csv(DATA/"train.csv",keep_default_na=False,dtype=str)
    dev = pd.read_csv(DATA/"rb_dev.csv",keep_default_na=False,dtype=str)
    for name, block in [("rb_train",train[train.source=="rbsqli"]),
                        ("wiki_train",train[train.source=="viwiki"]),("rb_dev",dev)]:
        review_queue(block, DATA/(name+"_review.jsonl"))
        print(name,(len(block)+9)//10)


if __name__ == "__main__":
    main()
