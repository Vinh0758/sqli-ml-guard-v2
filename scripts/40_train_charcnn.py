"""Train and evaluate one fixed Char-CNN configuration on Kaggle only."""
import json
from pathlib import Path
import sys

import pandas as pd
import torch
from torch.nn.utils.rnn import pad_sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.baseline import evaluate
from sqliguard.charcnn import ATTACKS, CharCNN, encode, load_checkpoint, loss, predict, vocabulary
from sqliguard.dataio import group_key
from sqliguard.split import split_kaggle


def read(name):
    return pd.read_csv(ROOT / "data" / name, keep_default_na=False, dtype={"Sentence": str})


def train_model(train, epochs):
    vocab = vocabulary(train.Sentence)
    x = [encode(s, vocab) for s in train.Sentence]
    labels = torch.tensor(train.Label.to_numpy())
    types = torch.tensor([ATTACKS.index(t) if y else -1 for t, y in zip(train.type, train.Label)])
    net = CharCNN(len(vocab))
    opt = torch.optim.AdamW(net.parameters(), lr=0.003)
    history = []
    for epoch in range(epochs):
        total = 0
        for idx in torch.randperm(len(x)).split(64):
            inputs = pad_sequence([x[j] for j in idx.tolist()], batch_first=True)
            opt.zero_grad()
            cost = loss(net(inputs), labels[idx], types[idx])
            cost.backward()
            opt.step()
            total += cost.item() * len(idx)
        history.append(total / len(x))
        print(epoch + 1, history[-1], flush=True)
    return net, vocab, history


def main():
    torch.set_num_threads(2)
    torch.manual_seed(42)
    parts, summary = split_kaggle(read("interim/kaggle_clean.csv"))
    for name, part in parts.items():
        pd.testing.assert_frame_equal(part.reset_index(drop=True),
                                      read(f"processed/kaggle_{name}.csv"))
    train, val = parts["train"], parts["val"]
    model, vocab, history = train_model(train, epochs=10)
    checkpoint = ROOT / "models/kaggle_charcnn.pt"
    checkpoint.parent.mkdir(exist_ok=True)
    torch.save(dict(weights=model.state_dict(), vocab=vocab, attacks=ATTACKS), checkpoint)
    encoded = [encode(s, vocab) for s in val.Sentence]
    scores, kinds = predict(model, encoded)
    restored, saved_vocab = load_checkpoint(checkpoint)
    second = predict(restored, [encode(s, saved_vocab) for s in val.Sentence])
    torch.testing.assert_close(scores, second[0])
    torch.testing.assert_close(kinds, second[1])
    metrics = evaluate(val.Label, scores.ge(.5).long().numpy(), val.Sentence.map(group_key))
    matrix = pd.crosstab(val.type.to_numpy(), [ATTACKS[i] for i in kinds.tolist()])
    matrix = matrix.reindex(index=ATTACKS, columns=ATTACKS, fill_value=0)
    result = dict(dataset="Kaggle validation", split=summary, torch=str(torch.__version__),
                  seed=42, threshold=.5, bootstrap_groups=2000, epochs=len(history),
                  train_loss=history, vocabulary_size=len(vocab), binary=metrics,
                  weak_type_rows_true_columns_predicted=matrix.to_dict(orient="index"),
                  absent_validation_types=matrix.index[matrix.sum(axis=1).eq(0)].tolist())
    (ROOT / "reports/kaggle_charcnn.json").write_text(json.dumps(result, indent=2)+"\n", "utf8")
    print(metrics)
    print(matrix)


if __name__ == "__main__":
    main()
