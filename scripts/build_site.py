#!/usr/bin/env python
"""Đóng gói bản web tĩnh vào dist/ (kéo thả lên Netlify Drop; không cần máy chủ; mọi tệp < 10 MB).

Chạy: python scripts/build_site.py /đường/dẫn/pyodide-0.29.3.tar.bz2
"""

from __future__ import annotations

import shutil
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
WHEELS = ("pydantic-", "pydantic_core-", "typing_extensions-", "typing_inspection-", "annotated_types-", "fastapi-", "starlette-", "anyio-", "sniffio-", "idna-", "ssl-", "libopenssl-")
CORE = ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json")


def main(archive: str) -> None:
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(ROOT / "passaudit" / "web", DIST)
    vendor = DIST / "vendor" / "pyodide"
    vendor.mkdir(parents=True)
    with tarfile.open(archive) as tar:
        for m in tar:
            name = m.name.removeprefix("pyodide/")
            if name in CORE or (name.startswith(WHEELS) and name.endswith((".whl", ".zip"))):
                src = tar.extractfile(m)
                assert src is not None
                (vendor / name).write_bytes(src.read())
    with zipfile.ZipFile(DIST / "vendor" / "passaudit.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("passaudit/__init__.py", "")
        z.writestr("passaudit/api/__init__.py", "")
        z.write(ROOT / "passaudit" / "api" / "policy_routes.py", "passaudit/api/policy_routes.py")
        for f in (ROOT / "passaudit" / "policy").glob("*.py"):
            z.write(f, f"passaudit/policy/{f.name}")
    for f in ("pyworker.js", "static-api.js"):
        shutil.copyfile(ROOT / "scripts" / f, DIST / f)
    page = DIST / "policy" / "index.html"
    html = page.read_text(encoding="utf-8")
    html = html.replace('<script src="policy.js"></script>', '<script src="/static-api.js"></script>\n  <script src="policy.js"></script>')
    html = html.replace("Trang này chỉ gửi <em>chính sách</em> lên máy chủ — không bao giờ gửi mật khẩu của bạn.",
                        "Phép đếm chạy ngay trong trình duyệt (lần đầu cần vài giây để nạp). Không có gì được gửi đi.")
    assert "/static-api.js" in html
    page.write_text(html, encoding="utf-8")
    # không tệp nào > 10 MB: chia bộ lọc Bloom thành 3 phần, trang /audit/ ghép lại
    bloom = (DIST / "data" / "bloom.bin").read_bytes()
    assert len(bloom) == 20_000_000, "cập nhật TOTAL trong static-bloom.js"
    step = -(-len(bloom) // 3)
    for i in range(3):
        (DIST / "data" / f"bloom.part{i}.bin").write_bytes(bloom[i * step : (i + 1) * step])
    (DIST / "data" / "bloom.bin").unlink()
    (DIST / "data" / "audit_dict.bin").unlink()  # chỉ tiện ích dùng
    shutil.copyfile(ROOT / "scripts" / "static-bloom.js", DIST / "static-bloom.js")
    audit = DIST / "audit" / "index.html"
    html = audit.read_text(encoding="utf-8")
    tag = '<script type="module" src="/js/audit.js"></script>'
    assert tag in html
    audit.write_text(html.replace(tag, '<script src="/static-bloom.js"></script>\n  ' + tag), encoding="utf-8")
    assert max(p.stat().st_size for p in DIST.rglob("*") if p.is_file()) < 10_000_000
    size = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())
    print(f"dist/ sẵn sàng: {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1])
