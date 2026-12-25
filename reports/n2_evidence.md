# N2/F5 — Markov + Monte Carlo so với zxcvbn (đo thật)

Sinh bởi `scripts/n2_report.py` (seed cố định). Dữ liệu: rockyou (huấn luyện) và xato10m (chuyển miền); không đóng gói dữ liệu thô. Thời gian chỉ tham khảo.

* Huấn luyện: 14,229,011 mật khẩu (rockyou trừ 100 000 giữ ra làm tập thử), N Monte Carlo = 2,000,000.
* zxcvbn: gói Python `zxcvbn` 4.5.0 (chỉ để đối chiếu, không dùng trong lõi).

## Tương quan hạng Spearman giữa log₁₀(số đoán Markov-MC) và log₁₀(số đoán zxcvbn)

| Bậc | Bộ thử | n | Spearman | CI 95 % bootstrap | CI 95 % Fisher | trung vị log₁₀ Markov | trung vị log₁₀ zxcvbn |
|---|---|---|---|---|---|---|---|
| 2 | test1 | 100,000 | **0.6530** | [0.6492; 0.6566] | [0.6491; 0.6569] | 9.70 | 6.88 |
| 2 | test2 | 20,000 | **0.7051** | [0.6981; 0.7121] | [0.6972; 0.7128] | 10.69 | 7.00 |
| 3 | test1 | 100,000 | **0.6945** | [0.6909; 0.6978] | [0.6909; 0.6980] | 9.23 | 6.88 |
| 3 | test2 | 20,000 | **0.7183** | [0.7113; 0.7251] | [0.7107; 0.7258] | 10.44 | 7.00 |

Cross-entropy trên ký tự (bit; thấp hơn = mô hình tốt hơn):

| Bậc | test1 | test2 |
|---|---|---|
| 1 | 4.236 | 4.928 |
| 2 | 3.999 | 4.845 |
| 3 | 3.750 | 4.833 |

## Khoảng tin cậy Monte Carlo

* bậc 2, test1: nửa bề rộng CI95 tương đối trung vị (2000 mật khẩu đầu) = 0.006
* bậc 2, test2: nửa bề rộng CI95 tương đối trung vị (2000 mật khẩu đầu) = 0.006
* bậc 3, test1: nửa bề rộng CI95 tương đối trung vị (2000 mật khẩu đầu) = 0.005
* bậc 3, test2: nửa bề rộng CI95 tương đối trung vị (2000 mật khẩu đầu) = 0.006

## Ca lệch lớn nhất — test1 (bậc 3)

Chỉ in nguyên văn mật khẩu thuộc 100 000 mật khẩu phổ biến nhất của rockyou; còn lại che thành dạng ký tự (L hoa, l thường, d số, s ký hiệu).

**Markov cho là dễ đoán hơn zxcvbn nhiều** (phần trăm hạng: Markov < zxcvbn):

| mật khẩu | log₁₀ Markov | log₁₀ zxcvbn | hạng % Markov | hạng % zxcvbn |
|---|---|---|---|---|
| `«ẩn: dạng lllllllsllldd, dài 13»` | 6.92 | 12.34 | 0.11 | 0.979 |
| `«ẩn: dạng lllllllll, dài 9»` | 6.43 | 9.0 | 0.055 | 0.867 |
| `«ẩn: dạng lllllllsd, dài 9»` | 6.22 | 8.5 | 0.039 | 0.815 |
| `«ẩn: dạng lllllllll, dài 9»` | 6.86 | 9.0 | 0.102 | 0.867 |
| `«ẩn: dạng llllllllll, dài 10»` | 6.99 | 9.0 | 0.117 | 0.877 |
| `«ẩn: dạng llllllllll, dài 10»` | 7.42 | 10.0 | 0.175 | 0.929 |
| `«ẩn: dạng lllllllld, dài 9»` | 6.95 | 9.0 | 0.113 | 0.867 |
| `«ẩn: dạng llllllllld, dài 10»` | 7.19 | 9.15 | 0.141 | 0.883 |
| `«ẩn: dạng lllllllldd, dài 10»` | 7.41 | 9.68 | 0.174 | 0.914 |
| `«ẩn: dạng lllllslll, dài 9»` | 6.13 | 8.11 | 0.034 | 0.757 |
| `«ẩn: dạng LLLLLLLLLL, dài 10»` | 7.13 | 8.86 | 0.134 | 0.851 |
| `«ẩn: dạng lllllllldd, dài 10»` | 6.65 | 8.31 | 0.078 | 0.791 |
| `«ẩn: dạng llllllldd, dài 9»` | 7.32 | 9.0 | 0.16 | 0.867 |
| `«ẩn: dạng llllllldd, dài 9»` | 7.38 | 9.0 | 0.168 | 0.867 |
| `«ẩn: dạng llllllllddd, dài 11»` | 7.72 | 9.96 | 0.227 | 0.924 |

**Markov cho là khó đoán hơn zxcvbn nhiều:**

| mật khẩu | log₁₀ Markov | log₁₀ zxcvbn | hạng % Markov | hạng % zxcvbn |
|---|---|---|---|---|
| `«ẩn: dạng ddddddddddddddddddddddddddddd, dài 29»` | 21.3 | 2.54 | 0.994 | 0.001 |
| `«ẩn: dạng llllllllllllllllllll, dài 20»` | 20.2 | 3.32 | 0.991 | 0.004 |
| `«ẩn: dạng lllllllll, dài 9»` | 19.85 | 3.48 | 0.99 | 0.005 |
| `«ẩn: dạng lllllllllllllllllllllllllllllllll, dài 33»` | 18.45 | 2.6 | 0.982 | 0.001 |
| `«ẩn: dạng llllllllllllllllllllllllllllllllllllllll, dài 40»` | 18.12 | 2.68 | 0.98 | 0.001 |
| `«ẩn: dạng LLsLLdLL, dài 8»` | 18.55 | 3.56 | 0.983 | 0.005 |
| `«ẩn: dạng llllllllllll, dài 12»` | 16.74 | 3.6 | 0.968 | 0.006 |
| `«ẩn: dạng llllllllllllll, dài 14»` | 15.9 | 3.41 | 0.956 | 0.004 |
| `«ẩn: dạng LLLLLLLLLLLL, dài 12»` | 15.96 | 3.6 | 0.957 | 0.006 |
| `«ẩn: dạng llllllllllll, dài 12»` | 17.12 | 4.08 | 0.972 | 0.021 |
| `«ẩn: dạng lllllllll, dài 9»` | 15.86 | 3.93 | 0.956 | 0.014 |
| `«ẩn: dạng Llllllll, dài 8»` | 17.0 | 4.19 | 0.971 | 0.032 |
| `«ẩn: dạng lllllllll, dài 9»` | 15.13 | 3.48 | 0.943 | 0.005 |
| `«ẩn: dạng lLslL, dài 5»` | 15.2 | 3.8 | 0.945 | 0.007 |
| `«ẩn: dạng dllldlll, dài 8»` | 18.48 | 4.3 | 0.983 | 0.047 |

## Ca lệch lớn nhất — test2 (bậc 3)

Chỉ in nguyên văn mật khẩu thuộc 100 000 mật khẩu phổ biến nhất của rockyou; còn lại che thành dạng ký tự (L hoa, l thường, d số, s ký hiệu).

**Markov cho là dễ đoán hơn zxcvbn nhiều** (phần trăm hạng: Markov < zxcvbn):

| mật khẩu | log₁₀ Markov | log₁₀ zxcvbn | hạng % Markov | hạng % zxcvbn |
|---|---|---|---|---|
| `«ẩn: dạng llllldllll, dài 10»` | 6.45 | 8.0 | 0.031 | 0.768 |
| `«ẩn: dạng lllllldddd, dài 10»` | 7.51 | 8.0 | 0.119 | 0.763 |
| `«ẩn: dạng lllllllld, dài 9»` | 7.77 | 8.27 | 0.155 | 0.797 |
| `«ẩn: dạng llllllddd, dài 9»` | 7.99 | 8.64 | 0.187 | 0.826 |
| `«ẩn: dạng lllllldd, dài 8»` | 6.74 | 8.0 | 0.05 | 0.685 |
| `«ẩn: dạng llllllldddd, dài 11»` | 8.07 | 8.75 | 0.197 | 0.832 |
| `«ẩn: dạng llllllddd, dài 9»` | 7.7 | 8.0 | 0.146 | 0.763 |
| `«ẩn: dạng llllllllll, dài 10»` | 8.66 | 9.4 | 0.278 | 0.883 |
| `«ẩn: dạng lllllllll, dài 9»` | 8.15 | 8.42 | 0.208 | 0.81 |
| `«ẩn: dạng llllllll, dài 8»` | 7.26 | 8.0 | 0.092 | 0.685 |
| `«ẩn: dạng lllllldd, dài 8»` | 7.29 | 8.0 | 0.096 | 0.685 |
| `«ẩn: dạng llllllddd, dài 9»` | 7.94 | 8.0 | 0.179 | 0.763 |
| `«ẩn: dạng lllllllll, dài 9»` | 8.65 | 9.0 | 0.275 | 0.854 |
| `«ẩn: dạng lllllddd, dài 8»` | 7.4 | 8.0 | 0.107 | 0.685 |
| `«ẩn: dạng lllllllddd, dài 10»` | 8.12 | 8.11 | 0.204 | 0.781 |

**Markov cho là khó đoán hơn zxcvbn nhiều:**

| mật khẩu | log₁₀ Markov | log₁₀ zxcvbn | hạng % Markov | hạng % zxcvbn |
|---|---|---|---|---|
| `«ẩn: dạng lddlddlddlddldd, dài 15»` | 27.46 | 3.7 | 0.977 | 0.004 |
| `«ẩn: dạng LlllLlllLlll, dài 12»` | 26.54 | 4.48 | 0.974 | 0.052 |
| `«ẩn: dạng Lllllllll, dài 9»` | 19.06 | 4.46 | 0.903 | 0.051 |
| `«ẩn: dạng ldlddlldlddl, dài 12»` | 16.44 | 2.29 | 0.844 | 0.0 |
| `«ẩn: dạng ddddddddddddddddl, dài 17»` | 16.9 | 4.05 | 0.857 | 0.02 |
| `«ẩn: dạng llllllllll, dài 10»` | 16.96 | 4.18 | 0.859 | 0.027 |
| `«ẩn: dạng lddlldlddlld, dài 12»` | 16.17 | 3.72 | 0.835 | 0.004 |
| `«ẩn: dạng ddLlllllll, dài 10»` | 23.83 | 5.21 | 0.96 | 0.135 |
| `«ẩn: dạng LllllLllll, dài 10»` | 28.24 | 5.3 | 0.978 | 0.156 |
| `«ẩn: dạng slldllldld, dài 10»` | 16.63 | 4.34 | 0.85 | 0.042 |
| `«ẩn: dạng lllslldll, dài 9»` | 16.9 | 4.47 | 0.857 | 0.051 |
| `«ẩn: dạng Llllllllldddd, dài 13»` | 23.28 | 5.31 | 0.956 | 0.158 |
| `«ẩn: dạng lllllllllld, dài 11»` | 20.22 | 5.12 | 0.921 | 0.128 |
| `«ẩn: dạng lllllllllllllll, dài 15»` | 16.71 | 4.66 | 0.852 | 0.064 |
| `«ẩn: dạng llLlL, dài 5»` | 17.82 | 5.0 | 0.88 | 0.097 |

## F5 — số lần đoán ước lượng so với entropy lý thuyết của chính sách (bậc 3, bộ thử 1)

Entropy lý thuyết H = log₂|L(P)| (mật khẩu chọn đều). Với mật khẩu *thật* hợp lệ theo chính sách, số đoán ước lượng bởi Markov thường thấp hơn 2^H rất nhiều.

| Chính sách | H (bit) | số mật khẩu thử hợp lệ | trung vị log₂ đoán | p10 | p90 | % có log₂ đoán < H−10 | % đoán trong 10⁹ | % đoán trong 10¹² |
|---|---|---|---|---|---|---|---|---|
| 8–16, đủ 4 lớp (94 ký tự) | 104.6 | 331 | 49.2 | 33.5 | 74.4 | 97.9 | 2.4 | 25.7 |
| 12–16, thường+hoa+số | 95.2 | 335 | 54.4 | 40.2 | 75.7 | 95.8 | 0.0 | 7.8 |
| đúng 6 chữ thường | 28.2 | 4,154 | 24.1 | 20.1 | 29.7 | 2.3 | 90.6 | 99.8 |
| 8–12, tuỳ ý 94 ký tự (chỉ độ dài) | 78.7 | 59,752 | 32.5 | 26.2 | 43.1 | 99.6 | 30.6 | 83.3 |
| đúng 4 chữ số (PIN) | 13.3 | 44 | 14.0 | 12.1 | 15.3 | 0.0 | 100.0 | 100.0 |

## Nhật ký chạy

```
rockyou: 14,329,011 dòng hợp lệ (ASCII in được, 1–64 ký tự) / 14 344 391
huấn luyện bậc 3 trên 14,229,011 mật khẩu (16 s)
bộ thử 1: 100,000 (rockyou giữ ra); bộ thử 2: 20,000 (xato10m, không có trong rockyou; 4,351,054 ứng viên)
bậc 1: cross-entropy/ký tự (bit) test1=4.236 test2=4.928
bậc 2: cross-entropy/ký tự (bit) test1=3.999 test2=4.845
bậc 3: cross-entropy/ký tự (bit) test1=3.750 test2=4.833
zxcvbn xong (61 s)
Monte Carlo bậc 2: N=2,000,000, giữ 1,999,878 mẫu (88 s)
Monte Carlo bậc 3: N=2,000,000, giữ 1,999,963 mẫu (127 s)
bậc 2 / test1: Spearman = 0.6530  CI95 bootstrap [0.6492; 0.6566]  Fisher [0.6491; 0.6569]
bậc 2 / test2: Spearman = 0.7051  CI95 bootstrap [0.6981; 0.7121]  Fisher [0.6972; 0.7128]
bậc 3 / test1: Spearman = 0.6945  CI95 bootstrap [0.6909; 0.6978]  Fisher [0.6909; 0.6980]
bậc 3 / test2: Spearman = 0.7183  CI95 bootstrap [0.7113; 0.7251]  Fisher [0.7107; 0.7258]
```
