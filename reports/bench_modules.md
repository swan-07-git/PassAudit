# Benchmark các mô-đun (R8)

Máy: 2 lõi, Linux-6.18.44-fc-v5705-x86_64-with-glibc2.39, Python 3.13.18. Mỗi ca 15 lần sau 2 lần chạy nóng.
Sinh bởi `scripts/bench_new.py`. Phần đếm chính sách xem `bench_counting.md`; độ trễ trong trình duyệt xem `n3_browser.md`.

| Ca | trung vị | IQR | min–max |
|---|---:|---:|---:|
| audit: một mật khẩu 8–20 ký tự | 0.1488 ms | 0.00182 ms | 0.1465–0.1699 ms |
| audit: một mật khẩu 200 ký tự | 2.861 ms | 0.0467 ms | 2.816–2.96 ms |
| Aho–Corasick: dựng 10000 mẫu | 28.87 ms | 4.07 ms | 25.43–46.3 ms |
| Aho–Corasick: quét văn bản 20 000 ký tự | 2.789 ms | 0.0592 ms | 2.717–2.845 ms |
| Hopcroft: |Q| = 87 | 1.009 ms | 0.0116 ms | 0.98–1.045 ms |
| Bloom: một truy vấn (n = 10⁷) | 0.005347 ms | 5.91e-05 ms | 0.00529–0.005403 ms |
| Markov: chi phí một mật khẩu | 0.005879 ms | 6.54e-05 ms | 0.005754–0.005939 ms |
| mẫu mở khóa: DP cả 9 độ dài | 2.203 ms | 0.0307 ms | 2.168–2.272 ms |
