"""Forward /api/m11/* from the M1-M5 main app to the M11 service, so the browser uses one address.

Add to m1_m5/app.py inside create_app (after `app = FastAPI(...)`):

    from integration_m11_proxy import add_m11_proxy   # or paste the function body
    add_m11_proxy(app)

and set M11_URL in m1_m5/.env (default http://127.0.0.1:8011). Uses `requests`, which M1-M5
already depends on."""
from __future__ import annotations

import os

import requests
from fastapi import FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse


def add_m11_proxy(app: FastAPI, base_url: str | None = None, timeout: float = 180.0) -> None:
    m11 = (base_url or os.getenv("M11_URL", "http://127.0.0.1:8011")).rstrip("/")

    @app.api_route("/api/m11/{path:path}", methods=["GET", "POST"], include_in_schema=False)
    async def m11_proxy(path: str, request: Request):
        body = await request.body()

        def forward():
            return requests.request(request.method, f"{m11}/api/m11/{path}", params=dict(request.query_params),
                                    data=body, timeout=timeout,
                                    headers={"Content-Type": request.headers.get("content-type", "application/json")})
        try:
            r = await run_in_threadpool(forward)
        except requests.RequestException as e:
            return JSONResponse({"detail": f"M11 service not reachable at {m11}: {type(e).__name__}"}, status_code=502)
        return Response(r.content, status_code=r.status_code, media_type=r.headers.get("content-type"))
