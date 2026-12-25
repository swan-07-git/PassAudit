#!/usr/bin/env python
"""N2/F5: Markov + Monte Carlo vs zxcvbn trên ≥ 10^5 mật khẩu thử; so với entropy lý thuyết của chính sách.

Tất định (seed cố định). Dữ liệu thô ở /home/claude/data_raw (không đóng gói). Chạy: python scripts/n2_report.py
→ reports/n2_evidence.md, reports/n2_evidence.json. Thời gian ghi nhận lúc máy bận chỉ để tham khảo.
"""

from __future__ import annotations

import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from passaudit.markov import MarkovModel, MonteCarloEstimator, train_numpy  # noqa: E402
from passaudit.markov.model import clean_lines, line_strings  # noqa: E402
from passaudit.markov.stats import rank_average, spearman, spearman_ci_bootstrap, spearman_ci_fisher  # noqa: E402
from passaudit.policy import CharClass, Policy, count_policy, entropy_bits  # noqa: E402

RAW = Path("/home/claude/data_raw")
N_TEST1, N_TEST2, N_MC = 100_000, 20_000, 2_000_000
SEED = 20261224
LOG: list[str] = []


def log(msg: str) -> None:
    print(msg, flush=True)
    LOG.append(msg)


def shape_mask(pw: str) -> str:
    return "".join("L" if c.isupper() else "l" if c.islower() else "d" if c.isdigit() else "s" for c in pw)


def main() -> None:
    t0 = time.perf_counter()
    data = (RAW / "rockyou.txt").read_bytes()
    starts, lens = clean_lines(data)
    log(f"rockyou: {len(starts):,} dòng hợp lệ (ASCII in được, 1–64 ký tự) / 14 344 391")
    rng = np.random.default_rng(SEED)
    held = np.sort(rng.choice(len(starts), N_TEST1, replace=False))
    model3, _, _ = train_numpy(data, 3, exclude=held)
    log(f"huấn luyện bậc 3 trên {model3.n_train:,} mật khẩu ({time.perf_counter() - t0:.0f} s)")
    test1 = line_strings(data, starts, lens, held)
    top_common = {data[int(starts[i]) : int(starts[i] + lens[i])].decode("ascii") for i in range(100_000)}  # 100k dòng đầu = phổ biến nhất

    # bộ thử 2: xato10m không có trong rockyou
    xdata = (RAW / "xato10m.txt").read_bytes()
    xs, xl = clean_lines(xdata)
    rock_hash = {hash(data[int(s) : int(s + l)]) for s, l in zip(starts, lens)}
    cand = [i for i in range(len(xs)) if hash(xdata[int(xs[i]) : int(xs[i] + xl[i])]) not in rock_hash]
    pick = np.sort(np.random.default_rng(SEED + 1).choice(len(cand), N_TEST2, replace=False))
    test2 = line_strings(xdata, xs, xl, np.array(cand)[pick])
    del rock_hash
    log(f"bộ thử 1: {len(test1):,} (rockyou giữ ra); bộ thử 2: {len(test2):,} (xato10m, không có trong rockyou; {len(cand):,} ứng viên)")

    models = {n: (model3 if n == 3 else model3.truncate(n)) for n in (1, 2, 3)}
    ce = {}
    for n, m in models.items():
        ce[n] = {name: float(np.mean([-m.log2_prob(p) / (len(p) + 1) for p in tset[:20_000]]))
                 for name, tset in (("test1", test1), ("test2", test2))}
        log(f"bậc {n}: cross-entropy/ký tự (bit) test1={ce[n]['test1']:.3f} test2={ce[n]['test2']:.3f}")

    from zxcvbn import zxcvbn

    zx1 = np.array([zxcvbn(p)["guesses"] for p in test1], dtype=np.float64)
    zx2 = np.array([zxcvbn(p)["guesses"] for p in test2], dtype=np.float64)
    log(f"zxcvbn xong ({time.perf_counter() - t0:.0f} s)")

    results: dict[str, object] = {"seed": SEED, "n_train": model3.n_train, "n_mc": N_MC, "cross_entropy": ce, "sets": {}}
    estimators = {}
    for n in (2, 3):
        estimators[n] = MonteCarloEstimator.from_model(models[n], N_MC, SEED + n)
        log(f"Monte Carlo bậc {n}: N={N_MC:,}, giữ {len(estimators[n].nlp):,} mẫu ({time.perf_counter() - t0:.0f} s)")

    sets = {"test1": (test1, zx1), "test2": (test2, zx2)}
    for n in (2, 3):
        est, m = estimators[n], models[n]
        for name, (pws, zx) in sets.items():
            nlp = np.array([-m.log2_prob(p) for p in pws])
            g = np.array([est.guesses_from_nlp(v) for v in nlp])
            lg, lz = np.log10(np.maximum(g, 1.0)), np.log10(np.maximum(zx, 1.0))
            rho = spearman(lg, lz)
            ci_b = spearman_ci_bootstrap(lg, lz, reps=300, seed=n)
            ci_f = spearman_ci_fisher(rho, len(pws))
            sd = float(np.std(lg - lz))
            ests = [est.estimate(float(v)) for v in nlp[:2000]]
            rel = [(e.ci95[1] - e.ci95[0]) / (2 * e.guesses) for e in ests if e.guesses > 0]
            entry = {"order": n, "set": name, "n": len(pws), "spearman": rho, "ci95_bootstrap": ci_b, "ci95_fisher": ci_f,
                     "median_log10_markov": float(np.median(lg)), "median_log10_zxcvbn": float(np.median(lz)),
                     "mean_diff_log10": float(np.mean(lg - lz)), "sd_diff_log10": sd,
                     "mc_rel_halfwidth_median": float(np.median(rel)) if rel else None}
            results["sets"][f"order{n}_{name}"] = entry  # type: ignore[index]
            log(f"bậc {n} / {name}: Spearman = {rho:.4f}  CI95 bootstrap [{ci_b[0]:.4f}; {ci_b[1]:.4f}]  Fisher [{ci_f[0]:.4f}; {ci_f[1]:.4f}]")

            if n == 3:
                pm, pz = rank_average(lg) / len(lg), rank_average(lz) / len(lz)
                diff = pm - pz
                order_idx = np.argsort(diff)
                def row(i: int) -> dict[str, object]:
                    p = pws[i]
                    shown = p if p in top_common else f"«ẩn: dạng {shape_mask(p)}, dài {len(p)}»"
                    return {"password": shown, "markov_log10": round(float(lg[i]), 2), "zxcvbn_log10": round(float(lz[i]), 2),
                            "pct_markov": round(float(pm[i]), 3), "pct_zxcvbn": round(float(pz[i]), 3)}
                entry["markov_weaker"] = [row(int(i)) for i in order_idx[:15]]      # Markov cho là dễ đoán hơn zxcvbn
                entry["markov_stronger"] = [row(int(i)) for i in order_idx[::-1][:15]]  # Markov cho là khó đoán hơn zxcvbn

    # F5: so với entropy lý thuyết của chính sách (bậc 3, bộ thử 1)
    m3, e3 = models[3], estimators[3]
    nlp1 = {p: -m3.log2_prob(p) for p in test1}
    def pol(name, classes, lo, hi, **kw):
        return name, Policy(tuple(classes), lo, hi, **kw)
    lower, upper, digit = CharClass("thường", "abcdefghijklmnopqrstuvwxyz"), CharClass("hoa", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"), CharClass("số", "0123456789")
    symbol = CharClass("ký hiệu", "".join(chr(c) for c in range(0x21, 0x7F) if not chr(c).isalnum()))
    policies = [
        pol("8–16, đủ 4 lớp (94 ký tự)", [lower, upper, digit, symbol], 8, 16),
        pol("12–16, thường+hoa+số", [lower, upper, digit], 12, 16),
        pol("đúng 6 chữ thường", [CharClass("thường", lower.chars)], 6, 6),
        pol("8–12, tuỳ ý 94 ký tự (chỉ độ dài)", [CharClass("94", lower.chars + upper.chars + digit.chars + symbol.chars, False)], 8, 12),
        pol("đúng 4 chữ số (PIN)", [CharClass("số", digit.chars)], 4, 4),
    ]
    ptable = []
    for name, p in policies:
        total = count_policy(p).total
        H = entropy_bits(total) or 0.0
        valid = [w for w in test1 if p.is_valid(w)]
        if not valid:
            ptable.append({"policy": name, "entropy_bits": H, "n_valid": 0})
            continue
        lg2 = np.array([math.log2(max(e3.guesses_from_nlp(nlp1[w]), 1.0)) for w in valid])
        ptable.append({
            "policy": name, "entropy_bits": H, "n_valid": len(valid), "fraction_of_test": len(valid) / len(test1),
            "median_log2_guesses": float(np.median(lg2)), "p10_log2_guesses": float(np.quantile(lg2, 0.10)),
            "p90_log2_guesses": float(np.quantile(lg2, 0.90)),
            "frac_below_H_minus_10": float(np.mean(lg2 < H - 10)), "frac_within_1e9": float(np.mean(lg2 < math.log2(1e9))),
            "frac_within_1e12": float(np.mean(lg2 < math.log2(1e12)))})
    results["policy_table"] = ptable
    results["elapsed_seconds_busy_machine"] = time.perf_counter() - t0
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "n2_evidence.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / "reports" / "n2_evidence.md").write_text(render(results, LOG), encoding="utf-8")
    log("xong")


def render(r: dict[str, object], logs: list[str]) -> str:
    sets = r["sets"]
    assert isinstance(sets, dict)
    L = ["# N2/F5 — Markov + Monte Carlo so với zxcvbn (đo thật)", "",
         "Sinh bởi `scripts/n2_report.py` (seed cố định). Dữ liệu: rockyou (huấn luyện) và xato10m (chuyển miền); "
         "không đóng gói dữ liệu thô. Thời gian chỉ tham khảo.", "",
         f"* Huấn luyện: {r['n_train']:,} mật khẩu (rockyou trừ 100 000 giữ ra làm tập thử), N Monte Carlo = {r['n_mc']:,}.",
         "* zxcvbn: gói Python `zxcvbn` 4.5.0 (chỉ để đối chiếu, không dùng trong lõi).", "",
         "## Tương quan hạng Spearman giữa log₁₀(số đoán Markov-MC) và log₁₀(số đoán zxcvbn)", "",
         "| Bậc | Bộ thử | n | Spearman | CI 95 % bootstrap | CI 95 % Fisher | trung vị log₁₀ Markov | trung vị log₁₀ zxcvbn |", "|---|---|---|---|---|---|---|---|"]
    for k in sorted(sets):
        e = sets[k]
        L.append(f"| {e['order']} | {e['set']} | {e['n']:,} | **{e['spearman']:.4f}** | [{e['ci95_bootstrap'][0]:.4f}; {e['ci95_bootstrap'][1]:.4f}] | "
                 f"[{e['ci95_fisher'][0]:.4f}; {e['ci95_fisher'][1]:.4f}] | {e['median_log10_markov']:.2f} | {e['median_log10_zxcvbn']:.2f} |")
    L += ["", "Cross-entropy trên ký tự (bit; thấp hơn = mô hình tốt hơn):", "", "| Bậc | test1 | test2 |", "|---|---|---|"]
    for n, v in r["cross_entropy"].items():  # type: ignore[union-attr]
        L.append(f"| {n} | {v['test1']:.3f} | {v['test2']:.3f} |")
    L += ["", "## Khoảng tin cậy Monte Carlo", ""]
    for k in sorted(sets):
        e = sets[k]
        L.append(f"* bậc {e['order']}, {e['set']}: nửa bề rộng CI95 tương đối trung vị (2000 mật khẩu đầu) = {e['mc_rel_halfwidth_median']:.3f}")
    for k in sorted(sets):
        e = sets[k]
        if "markov_weaker" in e:
            L += ["", f"## Ca lệch lớn nhất — {e['set']} (bậc 3)", "",
                  "Chỉ in nguyên văn mật khẩu thuộc 100 000 mật khẩu phổ biến nhất của rockyou; còn lại che thành dạng ký tự (L hoa, l thường, d số, s ký hiệu).", "",
                  "**Markov cho là dễ đoán hơn zxcvbn nhiều** (phần trăm hạng: Markov < zxcvbn):", "",
                  "| mật khẩu | log₁₀ Markov | log₁₀ zxcvbn | hạng % Markov | hạng % zxcvbn |", "|---|---|---|---|---|"]
            L += [f"| `{x['password']}` | {x['markov_log10']} | {x['zxcvbn_log10']} | {x['pct_markov']} | {x['pct_zxcvbn']} |" for x in e["markov_weaker"]]
            L += ["", "**Markov cho là khó đoán hơn zxcvbn nhiều:**", "",
                  "| mật khẩu | log₁₀ Markov | log₁₀ zxcvbn | hạng % Markov | hạng % zxcvbn |", "|---|---|---|---|---|"]
            L += [f"| `{x['password']}` | {x['markov_log10']} | {x['zxcvbn_log10']} | {x['pct_markov']} | {x['pct_zxcvbn']} |" for x in e["markov_stronger"]]
    L += ["", "## F5 — số lần đoán ước lượng so với entropy lý thuyết của chính sách (bậc 3, bộ thử 1)", "",
          "Entropy lý thuyết H = log₂|L(P)| (mật khẩu chọn đều). Với mật khẩu *thật* hợp lệ theo chính sách, số đoán ước lượng bởi Markov thường thấp hơn 2^H rất nhiều.", "",
          "| Chính sách | H (bit) | số mật khẩu thử hợp lệ | trung vị log₂ đoán | p10 | p90 | % có log₂ đoán < H−10 | % đoán trong 10⁹ | % đoán trong 10¹² |", "|---|---|---|---|---|---|---|---|---|"]
    for p in r["policy_table"]:  # type: ignore[union-attr]
        if p["n_valid"] == 0:
            L.append(f"| {p['policy']} | {p['entropy_bits']:.1f} | 0 | — | — | — | — | — | — |")
        else:
            L.append(f"| {p['policy']} | {p['entropy_bits']:.1f} | {p['n_valid']:,} | {p['median_log2_guesses']:.1f} | {p['p10_log2_guesses']:.1f} | {p['p90_log2_guesses']:.1f} | "
                     f"{100 * p['frac_below_H_minus_10']:.1f} | {100 * p['frac_within_1e9']:.1f} | {100 * p['frac_within_1e12']:.1f} |")
    L += ["", "## Nhật ký chạy", "", "```", *logs, "```", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
