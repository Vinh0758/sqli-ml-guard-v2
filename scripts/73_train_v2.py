"""Train new local checkpoints. Production still uses the original files."""
from pathlib import Path
import json
import runpy
import sys

import joblib
import pandas as pd
from threadpoolctl import threadpool_limits
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from sqliguard.baseline import baselines
from sqliguard.charcnn import ATTACKS, load_checkpoint, predict, encode
from sqliguard.dataio import group_key


def main():
    torch.set_num_threads(2)
    torch.manual_seed(42)
    out = ROOT/"models/v2"
    out.mkdir(exist_ok=True,parents=True)
    train = pd.read_csv(ROOT/"data/processed/v2/train.csv",keep_default_na=False)
    if len(train) != json.loads((ROOT/"reports/v2_split.json").read_text())["train"]:
        raise ValueError("Training split changed")
    if train.groupby(train.Sentence.map(group_key)).Label.nunique().max() > 1:
        raise ValueError("Conflicting group")
    sample = train.Sentence.head(16).tolist()
    with threadpool_limits(limits=2):
        for name, clf in baselines():
            print(name, flush=True)
            clf.fit(train.Sentence,train.Label)
            path = out/f"{name}.joblib"
            joblib.dump(clf,path)
            if not (joblib.load(path).predict(sample) == clf.predict(sample)).all():
                raise ValueError("Reload mismatch")
    trainer = runpy.run_path(str(ROOT/"scripts/40_train_charcnn.py"))["train_model"]
    net,vocab,history = trainer(train,epochs=10)
    path = out/"charcnn.pt"
    torch.save(dict(weights=net.state_dict(), vocab=vocab, attacks=ATTACKS),path)
    restored, saved = load_checkpoint(path)
    torch.testing.assert_close(predict(net,[encode(s,vocab) for s in sample]),
                               predict(restored,[encode(s,saved) for s in sample]))
    report = dict(seed=42, epochs=10, loss=history, train=len(train), vocab=len(vocab),
                  reload_verified=True, torch=str(torch.__version__))
    (ROOT/"reports/v2_training.json").write_text(json.dumps(report,indent=2)+"\n","utf8")


if __name__ == "__main__":
    main()
