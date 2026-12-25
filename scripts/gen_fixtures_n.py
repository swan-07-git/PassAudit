#!/usr/bin/env python
"""Sinh fixture chung Python/TypeScript cho Bloom, murmur3, mẫu mở khóa, cụm từ (tất định)."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from passaudit.bloom import BloomFilter, murmur3_x86_32  # noqa: E402
from passaudit.passphrase import load_wordlist  # noqa: E402
from passaudit.pins.patterns import is_valid_pattern, patterns_by_length, patterns_by_start_class  # noqa: E402

FX = ROOT / "tests" / "fixtures"


def main() -> None:
    FX.mkdir(exist_ok=True)
    rng = random.Random(20261224)
    vec = []
    extra = ["", "a", "password", "mật khẩu", "Yêu em 3000", "😀🔑", "\x00\xff"]
    keys = [s.encode("utf-8", "surrogatepass") for s in extra]
    keys += [bytes(rng.randrange(256) for _ in range(rng.randint(0, 64))) for _ in range(220)]
    for key in keys:
        for seed in (0, 0x9747B28C) if rng.random() < 0.5 else (rng.getrandbits(32),):
            vec.append({"key_hex": key.hex(), "seed": seed, "hash": murmur3_x86_32(key, seed)})
    (FX / "murmur3_vectors.json").write_text(json.dumps(vec) + "\n")

    bf = BloomFilter.create(1 << 16, 7)
    alpha = "abcdefghijklmnopqrstuvwxyz0123456789!@#"
    members = ["".join(rng.choice(alpha) for _ in range(rng.randint(4, 12))) for _ in range(3000)] + ["mật khẩu", "Yêu em"]
    for w in members:
        bf.add(w)
    bf.save(FX / "bloom_tiny.bin")
    queries = []
    for w in rng.sample(members, 300):
        queries.append({"key_hex": w.encode().hex(), "present": w in bf})
    negs = 0
    while negs < 400:
        w = "".join(rng.choice(alpha) for _ in range(rng.randint(4, 12))) + "~"
        queries.append({"key_hex": w.encode().hex(), "present": w in bf})
        negs += 1
    (FX / "bloom_cases.json").write_text(json.dumps({"m": bf.m, "k": bf.k, "n": bf.n, "queries": queries}) + "\n")
    assert sum(1 for q in queries if q["present"]) >= 300

    cases = []
    for _ in range(80):
        l = rng.randint(2, 9)
        p = rng.sample(range(9), l)
        cases.append({"points": p, "valid": is_valid_pattern(p)})
    for p in ([0, 2], [0, 1, 2], [1, 0, 2], [0, 5], [0, 8], [4, 0, 8], [0, 4, 8], [2, 6], [3, 5], [3, 4, 5]):
        cases.append({"points": p, "valid": is_valid_pattern(p)})
    by = patterns_by_length()
    (FX / "patterns_cases.json").write_text(json.dumps({
        "by_length": {str(k): v for k, v in by.items()}, "total_4_9": sum(by[l] for l in range(4, 10)),
        "by_start_class": {c: {str(l): v for l, v in row.items()} for c, row in patterns_by_start_class().items()},
        "cases": cases}) + "\n")

    wl = load_wordlist()
    ph = [{"indices": ix, "phrase": "-".join(wl[i] for i in ix)} for ix in ([0, 1, 2], [4095, 0], [10, 20, 30, 40, 50])]
    (FX / "passphrase_cases.json").write_text(json.dumps({"first": list(wl[:5]), "last": list(wl[-3:]), "cases": ph}, ensure_ascii=False) + "\n")
    print("ok")


if __name__ == "__main__":
    main()
