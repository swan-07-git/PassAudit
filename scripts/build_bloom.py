#!/usr/bin/env python
"""Dựng passaudit/web/data/bloom.bin từ 10⁷ mật khẩu đã lộ (F6/N3). Tái lập: python scripts/build_bloom.py"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from passaudit.bloom import BloomFilter  # noqa: E402
from passaudit.bloom.corpus import RAW_DIR, SOURCES, CorpusStats, iter_unique, sha256_file  # noqa: E402
from passaudit.bloom.sizing import choose  # noqa: E402

N = 10_000_000
OUT = ROOT / "passaudit" / "web" / "data" / "bloom.bin"
MANIFEST = ROOT / "data" / "bloom_manifest.json"


def main() -> None:
    size = choose(N, 20_000_000)
    bf = BloomFilter.create(size.m, size.k)
    stats = CorpusStats()
    t0 = time.perf_counter()
    for i, key in enumerate(iter_unique(N, RAW_DIR, stats), 1):
        bf.add(key)
        if i % 1_000_000 == 0:
            print(f"  nạp {i:>10,} / {N:,}  ({time.perf_counter() - t0:6.1f} s)", flush=True)
    assert bf.n == N == stats.taken
    digest = bf.save(OUT)
    manifest = {
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "m_bits": bf.m, "k": bf.k, "n": bf.n, "file_bytes": OUT.stat().st_size, "sha256": digest,
        "hash": "murmur3_x86_32 double hashing (seeds 0, 0x9747b28c), vị trí i = (h1 + i*h2) mod m",
        "bits_per_item": bf.m / bf.n, "fill_ratio": bf.fill_ratio(),
        "theoretical_fpr_approx": size.fpr,
        "skipped": {"duplicates": stats.duplicates, "bad_utf8": stats.bad_utf8, "empty": stats.empty},
        "taken_per_source": stats.per_source,
        "sources": {name: {"sha256": sha256_file(RAW_DIR / name)} for name in SOURCES},
        "build_seconds_busy_machine": round(time.perf_counter() - t0, 1),
    }
    MANIFEST.parent.mkdir(exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
