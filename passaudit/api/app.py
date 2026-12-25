"""Ứng dụng FastAPI độc lập cho phần chính sách (chạy demo bằng một lệnh: ``python -m passaudit.api``).

Khi ghép với API chung của nhóm, chỉ cần::

    from passaudit.api.policy_routes import router as policy_router
    app.include_router(policy_router)
    app.include_router(extra_router)
"""

from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .. import __version__
from .extra_routes import router as extra_router
from .policy_routes import install_error_handlers, router as policy_router

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
# Một số máy Windows khai báo .js là text/plain trong registry, khiến trình duyệt từ chối ES module.
for _type, _ext in (("text/javascript", ".js"), ("text/css", ".css"), ("application/json", ".json")):
    mimetypes.add_type(_type, _ext)


def create_app() -> FastAPI:
    app = FastAPI(
        title="PassAudit — API chính sách mật khẩu",
        version=__version__,
        description="Đếm chính xác, so sánh và sinh đều mật khẩu theo chính sách (Đề tài 15).",
    )
    app.include_router(policy_router)
    app.include_router(extra_router)
    install_error_handlers(app)

    @app.get("/api/health", tags=["meta"])
    def health() -> dict[str, Any]:
        return {"status": "ok", "version": __version__}

    if WEB_DIR.is_dir():
        app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
    return app


app = create_app()
