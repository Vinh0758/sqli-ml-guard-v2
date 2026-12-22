import asyncio
from types import SimpleNamespace

import pytest

from sqliguard.middleware import SQLiGuardMiddleware


def run(mode, query=b"", chunks=(), mime=b"application/json", fail=False):
    state = {}
    seen = []
    sent = []
    received = []
    incoming = iter(dict(type="http.request", body=b, more_body=i+1<len(chunks))
                    for i, b in enumerate(chunks))

    class Model:
        def classify(self, values):
            seen.extend(values)
            if fail:
                raise RuntimeError()
            return [SimpleNamespace(score=.5 if v == "marker" else .1,
                                    source="lr", attack_type=None) for v in values]

    async def receive():
        return next(incoming)

    async def send(event):
        sent.append(event)

    async def endpoint(scope, receive, send):
        for _ in chunks:
            received.append((await receive())["body"])
        await send(dict(type="http.response.start", status=200))

    guard = SQLiGuardMiddleware(endpoint, model=Model(), mode=mode)
    scope = dict(type="http", state=state, query_string=query,
                 headers=[(b"content-type", mime)] if chunks else [])
    asyncio.run(guard(scope, receive, send))
    return sent[0]["status"], state.get("sqliguard"), seen, received


def test_off_does_not_consume():
    assert run("off", b"q=marker", [b"x"]) == (200, None, [], [b"x"])


def test_monitor_replays_and_redacts(caplog):
    chunks = [b'{"x":[1,', b'{"private":"marker"}]}']
    code, event, seen, body = run("monitor", b"q=a&q=b", chunks, b"application/test+json")
    assert code == 200 and body == chunks and seen == ["a", "b", "marker"]
    assert event["location"] == "json" and event["action"] == "log"
    assert "marker" not in caplog.text and "private" not in caplog.text


def test_block_before_endpoint():
    assert run("block", b"q=a&q=marker", [b"{}"])[0] == 403
    assert run("block", chunks=[b'["marker"]'])[0] == 403
    assert run("block", b"q=abc")[1]["action"] == "pass"


@pytest.mark.parametrize("chunks,status", [
    ([b"{"], 400), ([b" " * 65536, b" ", b"{}"], 413),
    ([b'"' + b"x"*1001 + b'"'], 413)])
def test_limits(chunks, status):
    assert run("block", chunks=chunks)[0] == status
    assert run("monitor", chunks=chunks)[3] == chunks


def test_classifier_failure():
    assert run("block", b"x=test", fail=True)[0] == 503
    assert run("monitor", b"x=test", fail=True)[1]["action"] == "incomplete"
