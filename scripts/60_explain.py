"""Validate explanations and render a standalone, synthetic-only demo."""
from collections import Counter
from html import escape
import json
import math
from pathlib import Path
import sys
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.cascade import Cascade
from sqliguard.charcnn import load_checkpoint
from sqliguard.explain import explain
from sqliguard.normalize import normalize
from sqliguard.split import split_kaggle


def card(model, text):
    e = explain(model, text)
    n = normalize(text)
    linear = e.decision.source == "lr"
    method = "LR · đóng góp vào logit" if linear else "Char-CNN · thay đổi điểm khi che"
    scale = max((abs(s.value) for s in e.spans), default=0) or 1
    marks = []
    for s in e.spans:
        color = "254,154,113" if s.value > 0 else "69,197,185"
        marks.append(f'<span tabindex="0" data-v="{s.value:+.5f}" '
                     f'style="background:rgba({color},{abs(s.value)/scale:.3f})">'
                     f'{escape(n[s.start:s.end])}</span>')
    label = "Cảnh báo" if e.decision.label else "Không cảnh báo"
    detail = (f"Logit gốc {e.intercept:+.4f} · tổng đóng góp {sum(s.value for s in e.spans):+.4f}"
              if linear else "Che từng đoạn tối đa 5 ký tự. Các mức thay đổi không cộng dồn.")
    return f"""<section><small>{method}</small><h2>{escape(text)}</h2>
    <b>{label} · điểm {e.decision.score:.4f}</b>
    <pre>{''.join(marks)}</pre><footer>{detail}</footer></section>"""


def demo(model):
    examples = ["O’Brien", "SELECT", "SELECT là gì?", "select a book"]
    body = "".join(card(model, t) for t in examples)
    page = """<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SQLi Guard · Giải thích dự đoán</title>
<style>
body{background:#edf3f5;color:#163342;font:16px/1.55 'Segoe UI',sans-serif;margin:0}
main{max-width:960px;margin:5vh auto;padding:16px}article{display:grid;gap:18px;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr))}
section{padding:24px;border-radius:16px;background:white;border:1px solid #d5e1e6}
h1,h2{margin:6px 0}small,footer{color:#466372}b{color:#134e60}
pre{padding:30px 0 14px;font-size:20px;white-space:pre-wrap;overflow-wrap:anywhere}
span{position:relative;padding:5px 0}span:hover:after,span:focus:after{content:attr(data-v);position:absolute;bottom:100%;left:0;background:#102f41;color:white;padding:4px;font-size:14px}
em{font-style:normal;padding:2px 6px;border-radius:4px}
</style><main><b>SQLi Guard / Cascade 0,2–0,8</b><h1>Vì sao mô hình cảnh báo?</h1>
<p>Bốn ví dụ minh họa do AI soạn, không dùng để đánh giá. Một câu hỏi hợp lệ về SQL cũng có thể bị cảnh báo.</p>
<p>Rê chuột hoặc dùng Tab trên chuỗi đã chuẩn hóa.
<em style="background:#fe9a71">Cam · tăng điểm SQLi</em>
<em style="background:#45c5b9">Xanh · giảm điểm SQLi</em></p>
<p>Độ đậm được tính riêng trên mỗi thẻ. LR chia đều đóng góp của cụm ký tự cho các vị trí.
CNN so sánh điểm gốc với điểm sau khi che bằng mã ký tự lạ. Đây là dấu hiệu mô hình sử dụng, không xác nhận ý định người nhập.</p>
<article>""" + body + "</article></main></html>"
    (ROOT / "reports/xai_demo.html").write_text(page+"\n", encoding="utf8")


def main():
    torch.set_num_threads(2)
    cnn, vocab = load_checkpoint(ROOT / "models/kaggle_charcnn.pt")
    model = Cascade(joblib.load(ROOT / "models/kaggle_lr.joblib"), cnn, vocab, .2, .8)
    clean = pd.read_csv(ROOT / "data/interim/kaggle_clean.csv", keep_default_na=False,
                        dtype={"Sentence": str})
    val = pd.read_csv(ROOT / "data/processed/kaggle_val.csv", keep_default_na=False,
                      dtype={"Sentence": str})
    parts, _ = split_kaggle(clean)
    pd.testing.assert_frame_equal(parts["val"].reset_index(drop=True), val)
    texts = val.Sentence.tolist()
    baseline = model.classify(texts)
    times = {"lr": [], "cnn": []}
    errors = []
    counts = Counter()
    for text, ref in zip(texts, baseline, strict=True):
        start = perf_counter()
        result = explain(model, text)
        times[ref.source].append((perf_counter()-start)*1000)
        decision = result.decision
        if (decision.source, decision.label, decision.attack_type) != (
                ref.source, ref.label, ref.attack_type) or abs(decision.score-ref.score) > 1e-5:
            raise ValueError("Decision changed")
        if result.intercept is not None:
            logit = result.intercept + math.fsum(s.value for s in result.spans)
            errors.append(abs(1/(1+math.exp(-logit))-ref.score))
        if not all(math.isfinite(s.value) for s in result.spans):
            raise ValueError("Invalid contribution")
        counts[result.method] += 1
    if max(errors) > 1e-9:
        raise ValueError("Logit reconstruction failed")
    report = dict(dataset="Kaggle validation", routing=[.2, .8], matched=len(texts),
                  methods=counts, max_lr_score_error=max(errors),
                  ms_including_decision={k:dict(zip(["p50","p95"],np.percentile(v,[50,95]).tolist()))
                                         for k,v in times.items()})
    demo(model)
    (ROOT / "reports/kaggle_xai.json").write_text(json.dumps(report, indent=2)+"\n", "utf8")
    print(report)


if __name__ == "__main__":
    main()
