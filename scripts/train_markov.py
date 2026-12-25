#!/usr/bin/env python
"""Huấn luyện mô hình Markov bậc 2 (Witten–Bell) cho trình duyệt và xuất bảng xếp hạng Monte Carlo (F5).

Tất định (seed cố định). Đầu vào: dữ liệu thô rockyou (không đóng gói). Đầu ra:
passaudit/web/data/markov_model.bin, markov_rank_table.json, data/markov_manifest.json, tests/fixtures/markov_cases.json.
Chạy: python scripts/train_markov.py [--raw /đường/dẫn/data_raw] [--samples 1000000]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from passaudit.markov import MonteCarloEstimator, train_numpy  # noqa: E402
from passaudit.markov.export import guesses_log10_from_table, write_browser_files  # noqa: E402
from passaudit.markov.model import clean_lines  # noqa: E402

SEED = 20261224


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=Path("/home/claude/data_raw"))
    ap.add_argument("--samples", type=int, default=1_000_000)
    args = ap.parse_args()
    t0 = time.perf_counter()
    raw = args.raw / "rockyou.txt"
    data = raw.read_bytes()
    starts, _ = clean_lines(data)
    model, _, _ = train_numpy(data, 2)
    print(f"huấn luyện bậc 2 trên {model.n_train:,} mật khẩu ({time.perf_counter() - t0:.0f} s)", flush=True)
    est = MonteCarloEstimator.from_model(model, args.samples, SEED)
    print(f"{args.samples:,} mẫu Monte Carlo, giữ {len(est.nlp):,} ({time.perf_counter() - t0:.0f} s)", flush=True)
    out = ROOT / "passaudit" / "web" / "data"
    table = write_browser_files(model, est, out)
    mat = model.cost_matrix()

    # ca thử cho bản TypeScript: mật khẩu → chi phí nguyên → log10 số đoán (tra bảng, nội suy)
    cases_src = [w for w in (ROOT / "passaudit/web/data/common_passwords.txt").read_text(encoding="utf-8").split("\n") if w][:60]
    cases_src += ["", "a", "ab1", "Password1!", "P@ssw0rd", "correcthorsebatterystaple", "xK#9vLm2$qZ!", "~~~~~~~~~~~~", "tiếng Việt",
                  "mật khẩu 123", "\t", "   ", "zzzzzzzzzzzzzzzzzzzzzzzzzzzzzz"]
    rng = random.Random(SEED)
    alpha = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*()-_=+[]{};:,.<>/?"
    for _ in range(140):
        cases_src.append("".join(rng.choice(alpha) for _ in range(rng.randint(1, 24))))
    cases = []
    for pw in cases_src:
        cost = model.cost_int(pw, mat)
        cases.append({"password": pw, "cost": cost, "guesses_log10": round(guesses_log10_from_table(table, cost), 6)})
    (ROOT / "tests" / "fixtures" / "markov_cases.json").write_text(json.dumps(cases, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")

    manifest = {
        "source": "rockyou.txt (SecLists, MIT) truy cập 23/12/2026", "order": 2, "n_train": model.n_train, "n_mc_samples": args.samples,
        "seed": SEED, "smoothing": "Witten–Bell", "files": {n: {"bytes": (out / n).stat().st_size, "sha256": sha256(out / n)}
                                                          for n in ("markov_model.bin", "markov_rank_table.json")},
        "note": "Mô hình chỉ chứa bảng chi phí nguyên (xác suất ký tự theo ngữ cảnh), không chứa mật khẩu nào.",
    }
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "markov_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest["files"], indent=1), flush=True)
    print(f"xong ({time.perf_counter() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
