from pathlib import Path
import runpy

matched = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/13_external_audit.py"))["matched_values"]


def test_only_named_argument_once():
    record = (b"GET /?a=red+blue&b=other HTTP/1.1\n"
              b'Message: [id "942100"] found within ARGS:a: test\n')
    assert list(matched(record)) == ["red blue"]
    assert not list(matched(record.replace(b"&b=", b"&a=")))
    assert not list(matched(record.replace(b"942100", b"941100")))
    assert not list(matched(record.replace(b"GET ", b"POST ")))
    assert not list(matched(record.replace(b"ARGS:", b"ARGS_NAMES:")))
review = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/14_review_zenodo.py"))


def test_review_requires_context():
    evidence = review["evidence"]
    assert evidence("select")[0] == "uncertain"
    assert evidence("sleep(1)")[0] == "uncertain"
    assert evidence('<a title="book">')[1] == "markup_like"
    assert evidence("plain text")[1] == "insufficient"


def test_blind_preview_masks_identifiers():
    assert review["preview"]("a@example.org 127.0.0.1 123456789 https://example.org") == (
        "[EMAIL] [IP] [MASK] [URL]")
