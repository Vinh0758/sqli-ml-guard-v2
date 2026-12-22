"""Reusable ASGI guard for query values and JSON string values."""
import json
import logging
import math
from collections import deque
from time import perf_counter

from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers, QueryParams
from starlette.responses import JSONResponse

from .config import Settings

logger = logging.getLogger("sqliguard")
MAX_FIELDS = 128
MAX_CHARS = 1000


def json_values(body):
    stack = [json.loads(body)]
    while stack:
        obj = stack.pop()
        if isinstance(obj, dict):
            stack.extend(obj.values())
        elif isinstance(obj, list):
            stack.extend(obj)
        elif isinstance(obj, str):
            obj.encode("utf8")
            yield obj


class SQLiGuardMiddleware:
    def __init__(self, app, *, model=None, mode=None, settings=None, record=None):
        self.app = app
        self.record = record
        self.config = settings or Settings()
        self.mode = self.config.mode if mode is None else mode
        if self.mode not in ("off", "monitor", "block"):
            raise ValueError("Unknown guard mode")
        if self.mode != "off" and model is None:
            raise ValueError("An active guard needs a classifier")
        self.model = model

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or self.mode == "off":
            return await self.app(scope, receive, send)
        start = perf_counter()
        buffered = deque()

        async def replay():
            if buffered:
                return buffered.popleft()
            return await receive()

        async def finish(action, status=0, **details):
            event = dict(mode=self.mode, action=action, **details,
                         latency_ms=round((perf_counter()-start)*1000, 3))
            scope.setdefault("state", {})["sqliguard"] = event
            if action != "pass":
                logger.warning("guard %s", event)
            if self.record is not None:
                try:
                    await run_in_threadpool(self.record, scope["method"], event.copy())
                except Exception:
                    logger.error("Could not persist guard event")
            if status:
                return await JSONResponse({"detail": "Request rejected"}, status)(
                    scope, replay, send)
            return await self.app(scope, replay, send)

        async def incomplete(reason, status):
            if self.mode == "block":
                return await finish("block", status, reason=reason)
            return await finish("incomplete", reason=reason)

        query = scope.get("query_string", b"")
        if len(query) > self.config.max_body:
            return await incomplete("query_limit", 414)
        fields = [("query", v) for _, v in QueryParams(query).multi_items() if v]
        mime = Headers(scope=scope).get("content-type", "").split(";")[0].strip().lower()
        if mime == "application/json" or mime.endswith("+json"):
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                buffered.append(message)
                chunk = message.get("body", b"")
                if len(body)+len(chunk) > self.config.max_body:
                    return await incomplete("body_limit", 413)
                body.extend(chunk)
                if not message.get("more_body"):
                    break
            if body:
                try:
                    fields.extend(("json", v) for v in json_values(body) if v)
                except (ValueError, RecursionError):
                    return await incomplete("invalid_json", 400)
        if len(fields) > MAX_FIELDS or any(len(v) > MAX_CHARS for _, v in fields):
            return await incomplete("field_limit", 413)
        if not fields:
            return await finish("pass", inspected=0)
        try:
            results = await run_in_threadpool(self.model.classify, [v for _, v in fields])
            if len(results) != len(fields) or not all(
                math.isfinite(r.score) and 0 <= r.score <= 1 for r in results
            ):
                raise ValueError("Invalid prediction")
            idx = max(range(len(results)), key=lambda i: results[i].score)
            best = results[idx]
        except Exception:
            return await incomplete("classifier_unavailable", 503)
        blocked = self.mode == "block" and best.score >= self.config.th_block
        action = "block" if blocked else "log" if best.score >= self.config.th_monitor else "pass"
        return await finish(action, 403 if blocked else 0, inspected=len(fields),
                            location=fields[idx][0], stage=best.source, score=float(best.score),
                            attack_type=best.attack_type)
