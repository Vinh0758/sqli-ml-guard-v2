"""Loopback HTTP reverse proxy for a fixed application port."""
import os
from pathlib import Path
import sys

import httpx
import uvicorn
from fastapi import FastAPI, Request
from starlette.responses import Response

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqliguard.runtime import protect

HOP = {b"connection", b"keep-alive", b"proxy-authenticate", b"proxy-authorization",
       b"te", b"trailer", b"transfer-encoding", b"upgrade", b"proxy-connection"}


def cleaned(headers, inbound):
    remove = HOP.copy()
    for key, value in headers:
        if key.lower() == b"connection":
            remove.update(x.strip().lower() for x in value.split(b","))
    if inbound:
        remove.update({b"host", b"content-length", b"forwarded", b"x-real-ip"})
    return [(k.lower(), v) for k, v in headers if k.lower() not in remove
            and not (inbound and k.lower().startswith(b"x-forwarded-"))]


def proxy(port, transport=None):
    if not 1 <= port <= 65535 or port in (8768, 8769):
        raise ValueError("Invalid upstream port")
    origin = httpx.URL(f"http://127.0.0.1:{port}")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.api_route("/{path:path}", methods=["GET", "POST", "HEAD", "PUT", "PATCH",
                                           "DELETE", "OPTIONS"])
    async def relay(request: Request):
        raw = request.scope["raw_path"]
        if not raw.startswith(b"/") or raw.startswith(b"//") or b"#" in raw:
            return Response(status_code=400)
        if request.headers.get("upgrade") or request.headers.get("content-encoding"):
            return Response(status_code=415)
        body = bytearray()
        async for chunk in request.stream():
            if len(body)+len(chunk) > 65536:
                return Response(status_code=413)
            body.extend(chunk)
        try:
            target = origin.copy_with(raw_path=raw).copy_with(query=request.scope["query_string"] or None)
            if target.host != origin.host or target.port != origin.port:
                return Response(status_code=400)
            outgoing = httpx.Request(request.method, target, content=bytes(body),
                                     headers=cleaned(request.headers.raw, True))
            async with httpx.AsyncClient(trust_env=False, transport=transport, timeout=8) as client:
                upstream = await client.send(outgoing, stream=True, follow_redirects=False)
                try:
                    output = bytearray()
                    async for block in upstream.aiter_raw():
                        if len(output)+len(block) > 8 * 1024 * 1024:
                            return Response(status_code=502)
                        output.extend(block)
                    response = Response(bytes(output), status_code=upstream.status_code)
                    response.raw_headers = cleaned(upstream.headers.raw, False)
                    return response
                finally:
                    await upstream.aclose()
        except httpx.InvalidURL:
            return Response(status_code=400)
        except httpx.TimeoutException:
            return Response(status_code=504)
        except httpx.HTTPError:
            return Response(status_code=502)

    return app


if __name__ == "__main__":
    port = int(os.getenv("GUARD_UPSTREAM_PORT", "8770"))
    uvicorn.run(protect(proxy(port), ROOT / "models", "proxy"), host="127.0.0.1",
                port=8769, access_log=False, proxy_headers=False)
