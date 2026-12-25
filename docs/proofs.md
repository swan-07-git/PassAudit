# Chứng minh và phân tích — mô-đun đếm và chính sách (T1, T2, T3)

Phụ trách: Nguyễn Thị Thanh Hằng. Phạm vi: F1, F2, F4 (sinh đều), T1, T2 (phần ô-tô-mát tích và đếm bằng ma trận), T3.
Aho–Corasick đầy đủ và tối thiểu hoá Hopcroft thuộc phần của Đỗ Hoài Phương (xem §2.6).

Mọi kết quả được gắn nhãn theo M5: **(a)** mệnh đề đã chứng minh, **(b)** kết quả tính toán trên dữ liệu thử nghiệm, **(c)** nhận định cần kiểm chứng thêm.

---

## 0. Phát biểu hình thức (M1)

| Đối tượng thực tiễn | Đối tượng toán học | Trong mã |
|---|---|---|
| Các loại ký tự (thường, hoa, số, đặc biệt) | Σ = C₁ ⊔ … ⊔ C_m, các C_j khác rỗng và rời nhau | `Policy.classes` |
| Chính sách bắt buộc đủ lớp | R ⊆ {1..m}: lớp bắt buộc | `CharClass.required` |
| Độ dài cho phép | [ℓ₁, ℓ₂] | `min_length`, `max_length` |
| "Không quá r ký tự giống nhau liên tiếp" | không có xâu con aᶜ với c > r, a ∈ Σ | `max_run` |
| "Không chứa tên đăng nhập" | không chứa xâu con nào thuộc tập cấm F ⊂ Σ⁺ | `forbidden`, `casefold` |
| Tập mật khẩu hợp lệ | L(P) = { w ∈ Σ\* : ℓ₁ ≤ \|w\| ≤ ℓ₂, w thoả các ràng buộc trên } | `Policy.is_valid` |

Đại lượng cần tính: N_R(ℓ) = |L(P) ∩ Σ^ℓ|, tổng |L(P)| = Σ_{ℓ=ℓ₁}^{ℓ₂} N_R(ℓ), entropy H = log₂ |L(P)| (khi mật khẩu chọn đều trong L(P)).
Khi R = {1..m} và không có ràng buộc khác, N_R(ℓ) chính là N(ℓ) của đề bài.

Quy ước: 0⁰ = 1 (xâu rỗng không chứa ký tự nào nên "né" mọi lớp).

---

## 1. T1 — công thức bù trừ và mức giảm do bắt buộc lớp

### 1.1 Công thức bù trừ

**Định lý 1 (a).** Với tập lớp bắt buộc R ⊆ {1..m} và mọi ℓ ≥ 0,

$$N_R(\ell)=\sum_{J\subseteq R}(-1)^{|J|}\Bigl(|\Sigma|-\sum_{j\in J}|C_j|\Bigr)^{\ell}.$$

**Bổ đề 1.** Với J ⊆ {1..m}, đặt A_J = { w ∈ Σ^ℓ : w không chứa ký tự nào của ∪_{j∈J} C_j }. Khi đó |A_J| = (|Σ| − Σ_{j∈J}|C_j|)^ℓ.

*Chứng minh.* A_J = (Σ ∖ ∪_{j∈J} C_j)^ℓ. Vì các C_j rời nhau, |Σ ∖ ∪_{j∈J} C_j| = |Σ| − Σ_{j∈J}|C_j|. Số xâu độ dài ℓ trên một bảng chữ cái k ký tự là k^ℓ (quy tắc nhân; k^0 = 1). ∎

*Chứng minh Định lý 1.* Đặt A_j = A_{{j}}. Xâu w ∈ Σ^ℓ hợp lệ khi và chỉ khi w ∉ A_j với mọi j ∈ R. Với hàm chỉ thị 1[·]:

$$\mathbf 1[w\text{ hợp lệ}]=\prod_{j\in R}\bigl(1-\mathbf 1[w\in A_j]\bigr)=\sum_{J\subseteq R}(-1)^{|J|}\prod_{j\in J}\mathbf 1[w\in A_j]=\sum_{J\subseteq R}(-1)^{|J|}\mathbf 1[w\in A_J],$$

vì w ∈ A_j với mọi j ∈ J ⇔ w ∈ ∩_{j∈J} A_j = A_J. Lấy tổng theo mọi w ∈ Σ^ℓ và dùng Bổ đề 1 (với J = ∅: A_∅ = Σ^ℓ). ∎

*Hệ quả (a).* N_R(ℓ) = 0 khi ℓ < |R| (không thể chạm |R| lớp rời nhau bằng ít hơn |R| ký tự); N_R(0) = 0 nếu R ≠ ∅ và N_∅(ℓ) = |Σ|^ℓ.

**Hình thức hoá Lean 4 (a, được máy kiểm tra).** `lean/PassAudit/InclusionExclusion.lean`, Lean 4.37.1 + Mathlib v4.37.1:

- `NR_eq_sum_powerset`: phiên bản có tập lớp bắt buộc R tuỳ ý (Định lý 1);
- `N_eq_sum_powerset` (và `N_eq_sum_powerset'` không dùng định nghĩa phụ): phiên bản R = tất cả các lớp, đúng công thức của đề bài;
- `NR_le`, `N_le`, `NR_lt`, `N_lt`: N ≤ |Σ|^ℓ và bất đẳng thức ngặt (một phần của Định lý 3).

Tệp không có `sorry`/`axiom`; `check_no_sorry.sh` xác nhận mọi định lý chỉ phụ thuộc `propext`, `Classical.choice`, `Quot.sound`. Phát biểu Lean tách riêng khỏi mã Python nên nó là bằng chứng độc lập với kiểm thử vét cạn.

### 1.2 Cách tính nhanh

**Mệnh đề 2 (a).** Đặt c(s) = Σ_{J⊆R, Σ_{j∈J}|C_j| = s} (−1)^{|J|}. Khi đó N_R(ℓ) = Σ_s c(s)·(|Σ|−s)^ℓ, và c(·) tính bằng quy hoạch động: thêm lần lượt từng lớp k kích thước z, c′(s) = c(s) − c(s − z).

*Chứng minh.* Nhóm các số hạng của Định lý 1 theo s (số hạng chỉ phụ thuộc J qua |J| và s). Với c′: các tập con chứa lớp k có tổng s khi tập con còn lại có tổng s − z và đổi dấu thêm một lần. ∎

Số số hạng còn lại ≤ min(2^{|R|}, |Σ|+1) (các tổng phân biệt nằm trong [0, |Σ|]). Các lớp cùng kích thước triệt tiêu thành hệ số nhị thức. Với 12 lớp kích thước 1..12 và ℓ = 1..128, đo được nhanh hơn 60× (reports/bench_counting.md).

### 1.3 Chính sách bắt buộc lớp làm giảm số mật khẩu, định lượng mức giảm

Đặt p_j = |C_j|/|Σ|, E_j = "xâu độ dài ℓ chọn đều trong Σ^ℓ không chứa ký tự lớp j", Lost(ℓ) = 1 − N_R(ℓ)/|Σ|^ℓ.

**Định lý 3 (a).** Cho R ≠ ∅ và ℓ ≥ 1.

1. **Cận.** max_{j∈R}(1−p_j)^ℓ ≤ Lost(ℓ) ≤ min{1, Σ_{j∈R}(1−p_j)^ℓ}.
2. **Giảm ngặt.** N_R(ℓ) < |Σ|^ℓ ⇔ m ≥ 2 (Σ có ít nhất hai lớp; khi đó mọi C_j ≠ Σ). Khi ℓ = 0 và R ≠ ∅ thì N_R(0) = 0 < 1.
3. **Tiệm cận.** Lost(ℓ) → 0 theo cấp số nhân khi ℓ → ∞; nếu S_ℓ := Σ_{j∈R}(1−p_j)^ℓ ≤ 1/2 thì số bit mất −log₂(1 − Lost(ℓ)) thoả Lost(ℓ)/ln 2 ≤ bit mất ≤ (2/ln 2)·S_ℓ.
4. **Cận chặt hơn (bậc 2).** Lost(ℓ) ≥ Σ_j(1−p_j)^ℓ − Σ_{j<k}(1−p_j−p_k)^ℓ.

*Chứng minh.* Xâu không hợp lệ ⇔ thuộc ∪_{j∈R} E_j, nên Lost = P(∪E_j). Theo Bổ đề 1, P(E_j) = (1−p_j)^ℓ và P(E_j ∩ E_k) = (1−p_j−p_k)^ℓ.
(1) P(∪E_j) ≥ P(E_j) với mọi j (đơn điệu) và ≤ Σ P(E_j) (cận hội). Lấy max/min.
(4) Bất đẳng thức Bonferroni bậc 2: P(∪E_j) ≥ ΣP(E_j) − Σ_{j<k}P(E_j ∩ E_k).
(2) (⇐) Nếu m ≥ 2 thì các lớp khác rỗng và rời nhau nên C_j ≠ Σ, tức 1−p_j > 0; vậy (1−p_j)^ℓ > 0 và Lost > 0 theo (1). (⇒) Nếu m = 1 thì C₁ = Σ và R = {1}; mọi xâu khác rỗng đều chạm lớp đó, nên N = |Σ|^ℓ (không giảm).
(3) Lost ≤ S_ℓ → 0 vì 0 ≤ 1−p_j < 1. Với x = Lost ∈ [0, 1/2]: −ln(1−x) ≥ x và −ln(1−x) ≤ x/(1−x) ≤ 2x; −log₂(1−x) tăng theo x nên ≤ (2/ln 2)·S_ℓ khi S_ℓ ≤ 1/2. ∎

**Kết quả tính toán (b)** — Σ = 94 ký tự (26+26+10+32), đủ 4 lớp, trích reports/reduction_table.md:

| ℓ | mất đi | bit mất | cận dưới | cận trên |
|---:|---:|---:|---:|---:|
| 4 | 93,35% | 3,911 | 63,77% | 100% |
| 8 | 53,94% | 1,118 | 40,66% | 59,25% |
| 12 | 30,02% | 0,515 | 25,93% | 30,72% |
| 20 | 10,86% | 0,166 | 10,54% | 10,88% |
| 64 | 0,07% | 0,001 | 0,07% | 0,07% |

Ở ℓ = 8, quy tắc "đủ 4 loại ký tự" loại bỏ hơn một nửa không gian (mất ≈ 1,1 bit entropy); ở ℓ = 20 chỉ còn ≈ 0,17 bit. Tác dụng của quy tắc giảm nhanh khi mật khẩu dài hơn.
Nhận định (c): quy tắc này *cũng* thúc người dùng chọn mẫu dễ đoán ("Password1!"), nên ảnh hưởng thực tế lên độ khó đoán không thể suy ra từ phép đếm — cần dữ liệu hành vi.

### 1.4 Kiểm chứng T1 (b)

- Vét cạn trên **mọi** chính sách (độ dài + lớp bắt buộc) với |Σ| ≤ 6, ℓ ≤ 7: 278 phân hoạch của Σ, mọi R, mọi ℓ — 24 064 so sánh, 0 sai khác (`tests/test_counting.py::test_N1_exhaustive…`, `reports/n1_evidence.md`).
- Đối chứng độc lập bằng quy hoạch động trên mặt nạ lớp và giá trị mốc 94⁸ → N(8) = 2 807 657 387 458 560.
- Hypothesis: cận Bonferroni (Định lý 3.1), đơn điệu theo R, nhóm hệ số = duyệt đủ 2^{|R|} tập con.

---

## 2. T2 — ô-tô-mát tích và đếm bằng ma trận chuyển

### 2.1 Đếm bằng ma trận chuyển

Cho DFA M = (Q, Σ, δ, q₀, F). Đặt A_{pq} = |{ c ∈ Σ : δ(p,c) = q }| và f = vectơ chỉ thị của F.

**Định lý 4 (a).** (Aˡ)_{pq} = |{ w ∈ Σˡ : δ\*(p,w) = q }|. Do đó |L(M) ∩ Σˡ| = e_{q₀}ᵀ Aˡ f.

*Chứng minh.* Quy nạp theo ℓ. ℓ = 0: A⁰ = I, và chỉ xâu rỗng đi từ p về p. Bước ℓ → ℓ+1: (A^{ℓ+1})_{pq} = Σ_r (Aˡ)_{pr} A_{rq} = |{(w,c) : δ\*(p,w) = r, δ(r,c) = q, r ∈ Q}|. Do tính đơn định, (w,c) ↦ wc là song ánh lên { u ∈ Σ^{ℓ+1} : δ\*(p,u) = q } (r là trạng thái duy nhất sau w). Cuối cùng cộng theo q ∈ F. ∎

**Mệnh đề 5 — tổng theo khoảng độ dài (a).** Đặt B = [[A, f],[0, 1]] (kích thước |Q|+1). Khi đó Bᵏ = [[Aᵏ, S_k f],[0, 1]] với S_k = Σ_{i<k} Aⁱ, và
Σ_{ℓ=a}^{b} e_{q₀}ᵀAˡf = phần tử cuối của hàng vectơ (e_{q₀}ᵀAᵃ, 0)·B^{b−a+1}.

*Chứng minh.* Quy nạp: B^{k+1} = BᵏB có khối phải-trên A^k f + S_k f = S_{k+1} f. Với hàng (v, 0): (v,0)·Bᵏ = (vAᵏ, v S_k f), và v S_k f = Σ_{i<k} e_{q₀}ᵀ A^{a+i} f. ∎

### 2.2 Ô-tô-mát tích

Chính sách là giao của ba ngôn ngữ (cùng với ràng buộc độ dài, xử lý bằng việc chỉ lấy ℓ ∈ [ℓ₁, ℓ₂]):

1. **Lớp bắt buộc.** DFA trên mặt nạ μ ⊆ R: δ(μ, c) = μ ∪ {lớp của c}. Chấp nhận khi μ = R.
2. **Giới hạn lặp.** DFA trên (ký tự cuối, độ dài dãy lặp k ≤ r): chuyển bằng ký tự cuối thì k+1 (cấm khi k = r), khác thì k = 1.
3. **Xâu cấm.** Ô-tô-mát Aho–Corasick (Aho & Corasick, 1975) trên các xâu cấm; nút u "xấu" nếu xâu ứng với u có một xâu cấm là hậu tố. Ta bỏ mọi cung đi vào nút xấu.

**Bổ đề 6 (a).** Ô-tô-mát tích của DFA (lấy tích Descartes các trạng thái; chấp nhận khi mọi thành phần chấp nhận) nhận đúng giao các ngôn ngữ. Với (3): w tránh mọi xâu cấm ⇔ không tiền tố nào của w dẫn tới nút xấu.

*Chứng minh.* Tích: quỹ đạo của w trong tích là cặp các quỹ đạo thành phần. Với (3): theo tính chất của AC, sau khi đọc tiền tố x, trạng thái là nút ứng với hậu tố dài nhất của x là tiền tố của một xâu cấm; một xâu cấm là hậu tố của x ⇔ nút đó xấu (lan truyền cờ "xấu" theo liên kết thất bại, hậu tố của hậu tố). w chứa xâu cấm ⇔ có tiền tố x của w kết thúc bằng xâu cấm. ∎

Khi `casefold` bật, so khớp áp dụng trên ký tự đã gập chữ thường; ngôn ngữ là { w : gập(w) không chứa gập(p) với mọi p ∈ F }. Xâu cấm có ký tự ngoài Σ không bao giờ xuất hiện trong w ∈ Σ\* nên bị bỏ (và `/validate` cảnh báo).

### 2.3 Gộp ký tự đối xứng ("nguyên tử") — giữ nguyên số đếm

Ô-tô-mát tích đầy đủ có |Q| phụ thuộc |Σ| qua thành phần "ký tự cuối". Ta gộp ký tự thành **nguyên tử**: mỗi ký tự xuất hiện trong xâu cấm là một nguyên tử riêng (trọng số 1); các ký tự còn lại của cùng lớp C_j gộp thành một nguyên tử trọng số = số ký tự. Trạng thái gộp: (nút AC, mặt nạ, nguyên tử cuối, k). Cung từ trạng thái (u, μ, α, k) khi đọc nguyên tử β với trọng số |β|:

- β ≠ α: tới (u′, μ′, β, 1), trọng số |β|;
- β = α (chỉ khi α là nhóm nhiều ký tự hoặc ký tự đơn): "cùng ký tự cuối" trọng số 1, tới (u′, μ′, α, k+1) nếu k+1 ≤ r; "ký tự khác trong nhóm" trọng số |α| − 1, tới (u′, μ′, α, 1).

**Bổ đề 7 (a).** Gọi D là DFA tích đầy đủ (trạng thái s = (u, μ, c, k), c ∈ Σ ký tự cuối) và D′ là ô-tô-mát gộp trên; π : s ↦ (u, μ, nguyên_tử(c), k). Khi đó với mọi ℓ và trạng thái s: số xâu độ dài ℓ được chấp nhận từ s trong D bằng số đó từ π(s) trong D′ (đếm có trọng số).

*Chứng minh.* Chỉ cần chứng minh: với mọi s và mọi trạng thái gộp t′, |{c ∈ Σ : π(δ(s,c)) = t′}| = W(π(s), t′), trong đó W là tổng trọng số cung của D′ — một con số không phụ thuộc cách chọn s trong lớp tương đương. Thật vậy: (i) nếu c thuộc nguyên tử nhóm, nút AC luôn về gốc (ký tự không xuất hiện trong xâu cấm), mặt nạ thêm lớp của c, mọi c cùng nguyên tử cho cùng (u′, μ′); (ii) ký tự đặc biệt là nguyên tử đơn và nút AC do chính ký tự đó quyết định; (iii) phần "ký tự cuối/k" phụ thuộc c chỉ qua việc c = ký tự cuối hay không: trong nguyên tử α chứa ký tự cuối s_c có đúng 1 ký tự bằng s_c và |α|−1 ký tự khác, bất kể s_c cụ thể; trạng thái chấp nhận chỉ phụ thuộc μ. Rồi quy nạp theo ℓ: N_{ℓ+1}(s) = Σ_c N_ℓ(δ(s,c)) = Σ_c N_ℓ(π(δ(s,c))) = Σ_{t′} |{c : π(δ(s,c)) = t′}| N_ℓ(t′) = Σ_{t′} W(π(s),t′) N_ℓ(t′) = N_{ℓ+1}(π(s)). ∎

*Hệ quả (a).* |Q′| ≤ 1 + 2^{|R|}·|𝒜|·r·|AC| với |𝒜| ≤ m + (số ký tự khác nhau trong xâu cấm) — **không phụ thuộc kích thước các lớp**. Ví dụ: 94 ký tự, 4 lớp bắt buộc, r = 2: |Q′| = 65; thêm xâu cấm `admin`, `password` (casefold): |Q′| = 537, 12 680 cung (b).

### 2.4 Độ phức tạp (M3)

Gọi E = số cung đã gộp ≤ |Q′|·|𝒜|. Mọi phép toán dưới đây là phép toán số nguyên lớn (các phần tử của Aˡ không vượt |Σ|^ℓ, tức ≤ ℓ·log₂|Σ| bit).

| Việc | Thời gian (số phép toán số nguyên lớn) | Bộ nhớ |
|---|---|---|
| Dựng ô-tô-mát | O(\|Q′\|·\|𝒜\|) + dựng AC | O(\|Q′\|·\|𝒜\|) |
| N(0..L) cho mọi độ dài (DP vectơ) | O(L·E) | O(\|Q′\|) số lớn |
| N(ℓ) một độ dài, lũy thừa nhanh | **O(\|Q′\|³ log ℓ)** (⌈log₂ ℓ⌉ phép bình phương) + O(\|Q′\|² log ℓ) | O(\|Q′\|²) |
| Σ_{ℓ=a}^{b} N(ℓ), một lũy thừa (Mệnh đề 5) | O((\|Q′\|+1)³ log b) | O(\|Q′\|²) |
| Công thức bù trừ nhóm theo tổng | O(S·L) phép nhân số lớn, S ≤ \|Σ\|+1 | O(S) |

Khớp yêu cầu T2: lũy thừa nhanh ma trận với O(|Q|³ log ℓ) phép toán số nguyên lớn. Nếu tính chi phí theo bit, mỗi phép toán là M(ℓ·log|Σ|) (M = chi phí nhân số nguyên). Số phép DP < số phép lũy thừa khi L·E < |Q′|³ log ℓ; đo được (b) với |Q′| = 17, DP nhanh hơn ở ℓ = 128 (0,57 ms so với 1,07 ms) còn lũy thừa nhanh hơn ở ℓ = 1024 (3,5 ms so với 7,0 ms); điểm giao nằm giữa hai mốc này (chưa đo mịn hơn) (`reports/bench_counting.md`).

### 2.5 Kiểm chứng T2 (b)

- DFA gộp, đếm DP, lũy thừa ma trận và DFA tường minh (không gộp) đều khớp vét cạn trên 250 chính sách ngẫu nhiên cố định seed (có r, xâu cấm, casefold) và trên chính sách do Hypothesis sinh.
- Số trạng thái gộp không đổi khi tăng kích thước lớp (`test_lumped_state_count_independent_of_alphabet_size`).
- Không phải vét cạn mọi chính sách có r/xâu cấm: đó là chứng minh (Bổ đề 6, 7) cộng kiểm thử, không phải liệt kê hết.

### 2.6 Phân công với phần của Đỗ Hoài Phương

`automaton.py` chứa một Aho–Corasick tối giản (chỉ cờ "xấu" và hàm chuyển) đủ để dựng tích. Hopcroft O(|Q||Σ| log |Q|), AC đầy đủ (output, từ điển, mẫu bàn phím) do mô-đun của Phương đảm nhiệm. Giao diện bàn giao:
`PolicyDFA` (`adj`, `edges`, `accepting`, `start`, đã gộp nguyên tử) và `ExplicitDFA` (`delta[q][ký tự]`, `accepting`, `start`; bảng chuyển trên ký tự cụ thể, phù hợp làm đầu vào Hopcroft). `ExplicitDFA.count_matpow` là đối chứng độc lập cho mọi bước tối thiểu hoá: DFA sau tối thiểu hoá phải cho cùng N(ℓ).

---

## 3. T3 — sinh đều và so sánh với lấy mẫu loại bỏ

### 3.1 Bộ sinh theo số đếm

Cho D′ (ô-tô-mát gộp), tiền xử lý B[0][q] = 1[q ∈ F], B[k][q] = Σ_{(q→q′,w)} w·B[k−1][q′]; N(ℓ) = B[ℓ][q₀]. Lấy mẫu: chọn ℓ với xác suất N(ℓ)/T (T = Σ_{ℓ=ℓ₁}^{ℓ₂}N(ℓ) = |L(P)|); từ q còn k ký tự, chọn cung e = (q→q′, w) với xác suất w·B[k−1][q′]/B[k][q], rồi chọn đều một trong w ký tự của cung (cùng nguyên tử; "cùng ký tự cuối" là 1 ký tự; "ký tự khác" là các ký tự còn lại của nhóm).

**Định lý 8 (a).** Mỗi mật khẩu hợp lệ x ∈ L(P) được sinh với xác suất đúng bằng 1/|L(P)|.

*Chứng minh.* Với x = x₁…x_ℓ, ô-tô-mát gộp có đúng một đường đi q₀ → q₁ → … → q_ℓ (mỗi ký tự thuộc đúng một cung từ trạng thái hiện tại: các cung khác nhau ứng với các tập ký tự rời nhau), q_ℓ ∈ F, và cung e_i có trọng số w_i. Xác suất chọn ký tự x_i khi ở q_{i−1} còn k = ℓ−i+1 ký tự là (w_i·B[k−1][q_i]/B[k][q_{i−1}])·(1/w_i) = B[ℓ−i][q_i]/B[ℓ−i+1][q_{i−1}] — các w_i triệt tiêu. Tích thu gọn:

$$\prod_{i=1}^{\ell}\frac{B[\ell-i][q_i]}{B[\ell-i+1][q_{i-1}]}=\frac{B[0][q_\ell]}{B[\ell][q_0]}=\frac{1}{N(\ell)}.$$

Nhân với xác suất chọn độ dài N(ℓ)/T được 1/T. (Tổng xác suất các cung từ q bằng 1 vì Σ w·B[k−1][q′] = B[k][q] theo định nghĩa của B, và B[k][q] > 0 vì trạng thái đang xét còn đường tới chấp nhận.) ∎

Chi phí: tiền xử lý O(ℓ₂·E) phép toán số lớn, bộ nhớ O(ℓ₂·|Q′|) số lớn; mỗi mẫu O(ℓ·deg) so sánh số lớn.

### 3.2 Lấy mẫu loại bỏ

Đề xuất đều từ U = ⊔_{ℓ=ℓ₁}^{ℓ₂} Σ^ℓ (chọn ℓ với xác suất |Σ|^ℓ/|U|, rồi ký tự đều); chấp nhận nếu hợp lệ.

**Định lý 9 (a).** Mẫu được chấp nhận phân phối đều trên L(P); số lần thử T là biến hình học tham số p = |L(P)|/|U|, nên E[T] = |U|/|L(P)| và Var[T] = (1−p)/p².

*Chứng minh.* Với mọi x ∈ L(P): P(đề xuất x) = 1/|U| như nhau, nên có điều kiện chấp nhận thì đều. Các lần thử độc lập, xác suất thành công mỗi lần p. ∎

**Kết quả tính toán (b)** (reports/reduction_table.md): đủ 4 lớp, ℓ = 8, |Σ| = 94: E[T] = 2,17; thêm r = 1: 2,31; ℓ = 12: 1,43; với chính sách rất chặt (8 lớp một ký tự, ℓ = 8, tức hoán vị) E[T] = 8⁸/8! ≈ 416 trong khi bộ sinh theo số đếm vẫn chỉ dựng đúng một mẫu. Lấy mẫu loại bỏ gọn hơn và đủ tốt cho chính sách rộng rãi; bộ sinh theo số đếm đáng giá khi chính sách chặt hoặc E[T] lớn.

**Kiểm định χ² (b)** (reports/n1_evidence.md): 4 chính sách ≤ 10⁴ mật khẩu (có r, xâu cấm, casefold, xâu rỗng), 3 seed cố định, mỗi ô kỳ vọng ≥ 20 mẫu: mọi p-value > 0,05. Đối chứng âm: bộ sinh chọn độ dài *đều* bị bác bỏ với p < 10⁻⁶. p-value lớn không chứng minh tính đều — chứng minh là Định lý 8.

---

## 4. F2 — ước lượng thời gian dò vét cạn

**Mệnh đề 10 (a).** Nếu mật khẩu đích chọn đều trong tập S (|S| = N) và kẻ tấn công duyệt S theo một thứ tự cố định, không lặp, với tốc độ v lần thử/giây, thì thời gian để trúng đích T = rank/v với rank đều trên {1..N}: xấu nhất N/v, kỳ vọng (N+1)/(2v).

*Chứng minh.* Vị trí của đích trong thứ tự cố định đều trên {1..N} (đích chọn đều); E[rank] = Σ_{i=1}^{N} i/N = (N+1)/2. ∎

Cài đặt dùng `Fraction` (số hữu tỉ chính xác) nên không tràn khi N ≈ 10²⁵² (94¹²⁸) (tests/test_compare.py).
Giới hạn (c): v do người dùng nhập; thực tế kẻ tấn công *không* duyệt đều mà duyệt theo xác suất giảm dần (từ điển, mẫu thói quen), nên đây là cận về một mô hình tấn công vét cạn, không phải dự báo thời gian bị phá thật.

---

## 5. Phạm vi kết luận (M5) và giới hạn

| Loại | Nội dung |
|---|---|
| (a) đã chứng minh | Định lý 1 (cả bản Lean), 3, 4, 8, 9; Bổ đề 1, 6, 7; Mệnh đề 2, 5, 10 |
| (b) tính toán trên dữ liệu thử | 24 064 so sánh vét cạn (N1); 250 chính sách ngẫu nhiên + Hypothesis cho ô-tô-mát; χ² 12 lần chạy; bảng mức giảm; benchmark (cấu hình máy ghi trong reports/) |
| (c) cần kiểm chứng thêm | entropy chỉ đúng khi mật khẩu chọn *đều*: người dùng thật không như vậy, nên log₂\|L(P)\| là cận trên độ khó đoán; tác động hành vi của quy tắc lớp ký tự; thời gian dò theo tốc độ người dùng nhập |

Chưa làm / ngoài phạm vi: tối thiểu hoá Hopcroft và AC đầy đủ (phần Phương); vét cạn "mọi" chính sách có max_run/xâu cấm (chỉ ngẫu nhiên cố định seed + Hypothesis); Lean cho ô-tô-mát hoặc cho chính hàm Python (mới hình thức hoá Định lý 1); kiểm thử đột biến ngoài `counting.py` (kết quả cho `counting.py`: `reports/mutation_counting.md`).

**Cận dưới / độ khó (M7).** Kết quả đếm có Θ(ℓ·log|Σ|) bit nên mọi thuật toán in ra N(ℓ) chính xác cần Ω(ℓ·log|Σ|) thời gian; ta *không* tuyên bố thuật toán tối ưu tiệm cận. Đếm chính xác xâu được DFA chấp nhận thuộc P (Định lý 4); với NFA bài toán là #P-khó theo đề bài (Arenas và cộng sự, 2021), đó là lý do chính sách phải được biên dịch thành DFA (đơn định) như ở §2.2.

## 6. Truy vết: định lý ↔ kiểm thử

| Kết quả | Kiểm thử |
|---|---|
| Định lý 1 | `test_N1_exhaustive…`, `test_ie_matches_independent_dp`, Lean `N_eq_sum_powerset` |
| Mệnh đề 2 | `test_grouped_equals_naive_random`, `test_grouped_ie_equals_naive` (Hypothesis) |
| Định lý 3 | `test_reduction_report_bounds_and_strictness`, `test_bonferroni_bounds` (Hypothesis), Lean `N_lt` |
| Định lý 4, Mệnh đề 5 | `test_dp_equals_matrix_power`, `test_range_matpow_is_sum_of_lengths`, `test_vec_power_is_homomorphism` |
| Bổ đề 6 | `test_dfa_matpow_explicit_all_match_bruteforce`, `test_aho_corasick_overlap_and_nesting` |
| Bổ đề 7 | `test_dfa_matpow_explicit_all_match_bruteforce` (DFA gộp so với tường minh), `test_lumped_state_count_independent_of_alphabet_size` |
| Định lý 8 | `test_chi_square_uniformity_passes`, `test_chi_square_detects_biased_sampler`, `test_length_distribution_proportional_to_counts`, `test_sampler_output_valid` |
| Định lý 9 | `test_rejection_sampler_valid_and_expected_trials` |
| Mệnh đề 10 | `test_known_space_and_rate`, `test_exact_arithmetic_for_huge_space` |
