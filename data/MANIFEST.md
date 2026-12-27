# Danh mục dữ liệu (R5)

Truy cập ngày **23/12/2026** từ `raw.githubusercontent.com`. Dữ liệu thô **không** đóng gói cùng dự án (riêng tư, dung lượng); chỉ có dữ liệu dẫn xuất.

## Nguồn thô
| Tệp | Nguồn | Giấy phép / điều kiện | Số dòng | SHA-256 |
|---|---|---|---:|---|
| `rockyou.txt` | SecLists (danh sách mật khẩu lộ công khai dùng cho nghiên cứu) | kho SecLists: MIT | 14 344 391 | `6dfa76aa0e02303994fd1062d0ac983f0b69ece5474d85a5bba36362e19c1076` |
| `xato10m.txt` (xato-net 10 million; bản tải có 5 189 454 dòng) | SecLists | MIT | 5 189 454 | `c95989fecfae9c91aa9f5c730344d5cabd6335bb094c9c60aba16bf1742a72fe` |
| `Viet74K.txt`, `Viet11K.txt` | `duyet/vietnamese-wordlist` | **GPL-2.0** | 73 901 / 11 373 | `b83d49308336f12ca46d06287d8db6e2cdc7a725d9a9dac56930051775fafb90` / `401752a95c8c97638ecf4df8445ded60d9db87a8f1bbca2e7fc3b6d00eb1132e` |
| `google10k.txt` | `first20hours/google-10000-english` (từ kho ngữ liệu LDC/Google, qua Norvig/Kaufman) | theo tệp LICENSE của kho: dùng cho giáo dục/cá nhân/nghiên cứu, không khuyến nghị dùng thương mại (dữ liệu LDC) | 9 894 | `d6b3e04f1ac30be6525d41474166c0bff28486ecd8c48dcb0ab9c7c9cc05ed86` |

`rockyou` ∪ `xato` = 18 695 249 mật khẩu khác nhau.

## Dữ liệu dẫn xuất (đóng gói trong `passaudit/web/data/`)
| Tệp | Sinh bởi | Nội dung | SHA-256 |
|---|---|---|---|
| `bloom.bin` | `scripts/build_bloom.py` | Bloom của 10⁷ mật khẩu (5 189 401 từ xato + 4 810 599 từ rockyou; bỏ 625 529 trùng, 123 dòng UTF-8 lỗi, 2 dòng rỗng); không khôi phục được danh sách | `bd5d353dbf626db57e4000ec7434a888dfcda16bf2c8ed3af5cb8079d7c6acc2` |
| `markov_model.bin`, `markov_rank_table.json` | `scripts/train_markov.py` | chỉ xác suất ký tự theo ngữ cảnh bậc 2 và bảng Monte Carlo | `b102c4b799ab7a37b462ce4d510390bdd878040619d328b19636ec1a745ff690`, `670f6a0acca7b3449e274a65ee6133517996e179ab47cbe79998a79cb9ea52fd` |
| `common_passwords.txt` | `scripts/build_audit_data.py` | **10 000 mật khẩu phổ biến nhất (nguyên văn, dữ liệu công khai)** | `2412dbe158868954cf450b6006318386992212e85dc2aec2697ade420b98200d` |
| `english_words.txt`, `vi_syllables.txt` | `scripts/build_audit_data.py` | từ điển cho bộ chấm | `a8cbd11f1556377285d738c0ff61ea386c831c4ec0edfbe34a6e3146cf76ead1`, `2b59b165aaba9059a5b3cef0153ea2875f7ff93e4e576d5c2d07301114b863a9` |
| `audit_dict.bin` | `scripts/build_dictbin.py` | ba danh sách trên + bảng Aho–Corasick dựng sẵn (cho tiện ích) | `49311de8e1fbadcd099869807bd0c98dcdb7a9ca48683ab3b4198e6489f98bf2` |
| `vi_wordlist.txt` | `scripts/build_wordlist.py` | 4096 âm tiết (xếp theo số mục từ điển chứa âm tiết) | `c99a034b5672375ed3340993f0d90767dc524067538290cae568ac5cad15beab` |
| `pins_stats.json` | `scripts/build_pins_data.py` | thống kê tính toán | `98284f18fd798bd02439421c24768b6d7cd8cdc01bf482570f2dfe119b97dc24` |

**Lưu ý giấy phép:** `vi_wordlist.txt`, `vi_syllables.txt` và `audit_dict.bin` dẫn xuất từ dữ liệu GPL-2.0, nên khi phân phối lại cần giữ giấy phép GPL-2.0 cho các tệp đó.
