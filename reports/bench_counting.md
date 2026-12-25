# Benchmark mô-đun đếm chính sách

Cấu hình: Intel(R) Xeon(R) Processor · 2 lõi · Python 3.13.18 · Linux-6.18.44-fc-v4990-x86_64-with-glibc2.39
Mỗi ca lặp 15 lần (sau 2 lần chạy nóng); báo cáo trung vị và khoảng tứ phân vị (IQR). Số liệu do `scripts/bench_counting.py` tạo ra.

| Ca | Trung vị | IQR | Min–Max | Ghi chú |
|---|---:|---:|---:|---|
| `ie_4classes_len1-128` | 0.310 ms | 0.035 ms | 0.27–0.37 ms | N1: bù trừ đã nhóm, |Σ|=94, 4 lớp bắt buộc, ℓ=1..128 · ngưỡng < 1.0 s: ĐẠT |
| `dfa_run2_len1-128` | 3.653 ms | 1.154 ms | 3.28–6.21 ms | ô-tô-mát tích (4 lớp + max_run=2), DP vectơ · |Q|=65, |E|=292; ngưỡng < 1.0 s: ĐẠT |
| `dfa_run2_forbidden_len1-128` | 121.577 ms | 7.863 ms | 116.33–137.41 ms | ô-tô-mát tích (+ cấm 'admin','password', casefold), DP vectơ · |Q|=537, |E|=12680; ngưỡng < 1.0 s: ĐẠT |
| `ie_naive_12classes_len1-128` | 291.091 ms | 12.625 ms | 280.63–309.66 ms | TRƯỚC: duyệt 2^12 tập con cho mỗi ℓ |
| `ie_grouped_12classes_len1-128` | 4.733 ms | 0.181 ms | 4.63–5.13 ms | SAU: hệ số gộp theo tổng kích thước · **nhanh hơn 61.5×** |
| `dfa_forward_unmerged` | 120.108 ms | 11.081 ms | 115.16–148.77 ms | Gộp cung song song — TRƯỚC: duyệt cung chưa gộp (ℓ≤128) |
| `dfa_forward_merged` | 115.285 ms | 1.705 ms | 111.16–117.15 ms | Gộp cung song song — SAU: ma trận chuyển thưa đã gộp · nhanh hơn 1.04× — không đáng kể, KHÔNG tính là tối ưu |
| `dp_single_l128` | 0.597 ms | 0.151 ms | 0.54–1.16 ms | DP vectơ cho N(128), |Q|=17 |
| `matpow_single_l128` | 1.117 ms | 0.081 ms | 1.04–1.19 ms | lũy thừa nhanh ma trận cho N(128), |Q|=17 · matpow/DP = 1.9× |
| `dp_single_l1024` | 9.082 ms | 2.501 ms | 6.93–10.51 ms | DP vectơ cho N(1024), |Q|=17 |
| `matpow_single_l1024` | 4.935 ms | 1.174 ms | 3.61–5.89 ms | lũy thừa nhanh ma trận cho N(1024), |Q|=17 · matpow/DP = 0.5× |

## Profiler (cProfile, sắp theo tottime) — ca `ie_naive_12classes` (căn cứ chọn tối ưu hệ số bù trừ)

```
4194562 function calls in 0.942 seconds

   Ordered by: internal time

   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
   524288    0.413    0.000    0.674    0.000 {built-in method builtins.sum}
      128    0.268    0.002    0.942    0.007 /home/claude/passaudit/passaudit/policy/counting.py:73(count_ie_naive)
  3670016    0.261    0.000    0.261    0.000 /home/claude/passaudit/passaudit/policy/counting.py:79(<genexpr>)
        1    0.000    0.000    0.942    0.942 /home/claude/passaudit/scripts/bench_counting.py:60(<lambda>)
      128    0.000    0.000    0.000    0.000 {built-in method builtins.len}
        1    0.000    0.000    0.000    0.000 {method 'disable' of '_lsprof.Profiler' objects}
```

## Profiler (cProfile, sắp theo tottime) — ca `dfa_run2_forbidden_len1-128`

```
145804 function calls in 0.149 seconds

   Ordered by: internal time
   List reduced from 44 to 6 due to restriction <6>

   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
        1    0.110    0.110    0.112    0.112 /home/claude/passaudit/passaudit/policy/automaton.py:206(forward_counts)
        1    0.017    0.017    0.036    0.036 /home/claude/passaudit/passaudit/policy/automaton.py:143(compile_policy)
    38337    0.004    0.000    0.004    0.000 {method 'get' of 'dict' objects}
    10941    0.003    0.000    0.005    0.000 /home/claude/passaudit/passaudit/policy/schema.py:55(_fold_char)
    12680    0.003    0.000    0.005    0.000 /home/claude/passaudit/passaudit/policy/automaton.py:157(target)
    10941    0.002    0.000    0.008    0.000 /home/claude/passaudit/passaudit/policy/schema.py:127(fold)
```
