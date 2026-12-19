"""Local explanations for the binary decision, indexed on normalized characters."""
from collections import defaultdict
from dataclasses import dataclass

from .cascade import Result
from .charcnn import encode, predict
from .normalize import normalize


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    value: float


@dataclass(frozen=True)
class Explanation:
    decision: Result
    method: str
    spans: tuple[Span, ...]
    intercept: float | None = None


def linear_spans(pipeline, text, normalized):
    vectorizer, classifier = pipeline.steps[0][1], pipeline.steps[1][1]
    vector = vectorizer.transform([text]).tocsr()
    positions = defaultdict(list)
    low, high = vectorizer.ngram_range
    for size in range(low, high + 1):
        for start in range(len(normalized) - size + 1):
            token = normalized[start:start + size]
            idx = vectorizer.vocabulary_.get(token)
            if idx is not None:
                positions[idx].append((start, size))
    # Share one feature's weight across occurrences and then across characters.
    weights = [0.] * len(normalized)
    for idx, tfidf in zip(vector.indices, vector.data):
        hits = positions[idx]
        if not hits:
            raise ValueError("Tokenizer does not match normalized text")
        contribution = float(classifier.coef_[0, idx] * tfidf) / len(hits)
        for start, size in hits:
            for i in range(start, start + size):
                weights[i] += contribution / size
    return tuple(Span(i, i+1, v) for i, v in enumerate(weights))


def explain(model, text):
    normalized = normalize(text)
    if len(normalized) > 1000:
        raise ValueError("Explanation limit is 1000 normalized characters")
    decision = model.classify([text])[0]
    if decision.source == "lr":
        return Explanation(decision, "linear_logit",
                           linear_spans(model.lr, text, normalized),
                           float(model.lr[-1].intercept_[0]))
    # Freeze the chosen head. Mask only in memory, never resubmit text to an API.
    tokens = encode(text, model.vocab)
    blocks = []
    masked = []
    for start in range(0, len(normalized), 5):
        end = min(start + 5, len(normalized))
        batch_item = tokens.clone()
        batch_item[start:end] = 1
        masked.append(batch_item)
        blocks.append((start, end))
    spans = ()
    if masked:
        scores, _ = predict(model.cnn, masked)
        spans = tuple(Span(a, b, decision.score - float(score))
                      for (a, b), score in zip(blocks, scores, strict=True))
    return Explanation(decision, "cnn_occlusion", spans)
