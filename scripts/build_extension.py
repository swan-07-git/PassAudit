#!/usr/bin/env python
"""Hoàn thiện thư mục extension/: sao chép dữ liệu cục bộ từ passaudit/web/data, CSS và sinh biểu tượng.

Chạy sau `npm run build` (ts/). Tiện ích KHÔNG có quyền mạng: không host_permissions, CSP chỉ cho connect-src 'self'.
"""

from __future__ import annotations

import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "extension"
DATA = ROOT / "passaudit" / "web" / "data"
FILES = ["bloom.bin", "markov_model.bin", "markov_rank_table.json", "audit_dict.bin"]


def icon(size: int):  # chỉ cần Pillow khi phải vẽ lại biểu tượng
    from PIL import Image, ImageDraw

    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=s // 5, fill=(11, 110, 102, 255))
    cx = s // 2
    # ổ khoá: thân + quai
    d.rounded_rectangle([s * .27, s * .45, s * .73, s * .82], radius=s // 14, fill=(255, 255, 255, 255))
    d.arc([s * .33, s * .17, s * .67, s * .62], 180, 360, fill=(255, 255, 255, 255), width=max(2, s // 11))
    d.ellipse([cx - s * .06, s * .55, cx + s * .06, s * .67], fill=(11, 110, 102, 255))
    d.rectangle([cx - s * .025, s * .62, cx + s * .025, s * .75], fill=(11, 110, 102, 255))
    return im.resize((size, size), Image.LANCZOS)


def main() -> None:
    (EXT / "data").mkdir(parents=True, exist_ok=True)
    for old in (EXT / "data").iterdir():  # bỏ tệp của bản đóng gói cũ
        if old.name not in FILES:
            old.unlink()
    for f in FILES:
        shutil.copyfile(DATA / f, EXT / "data" / f)
    css = (ROOT / "passaudit" / "web" / "site.css").read_text(encoding="utf-8")
    css += "\nbody.popup { width: 440px; min-height: 200px; } body.popup main { padding: 12px; } body.popup h1 { font-size: 1.2rem; }\n"
    css += ".meter { width: 120px; } .kv { grid-template-columns: 1fr 1fr; font-size: .88rem; } .ch { font-size: .9rem; padding: 2px 5px; }\n"
    (EXT / "popup.css").write_text(css, encoding="utf-8")
    (EXT / "icons").mkdir(exist_ok=True)
    for n in (16, 32, 48, 128):
        if (EXT / "icons" / f"icon{n}.png").exists():
            continue
        icon(n).save(EXT / "icons" / f"icon{n}.png")
    print("extension sẵn sàng:", sorted(p.name for p in EXT.iterdir()))


if __name__ == "__main__":
    main()
