# T2 (phần ô-tô-mát) — Aho–Corasick và tối thiểu hoá Hopcroft

Mã nguồn: `passaudit/automata/{aho_corasick,hopcroft}.py`; kiểm thử: `tests/test_automata_core.py`; số liệu: `reports/automata_states.md`.
Công thức đếm e⊤A^ℓ f và lũy thừa nhanh ma trận (O(|Q|³ log ℓ) phép toán số lớn) được chứng minh ở `docs/proofs.md` §2.

## 1. Aho–Corasick
**Đặc tả.** Cho tập mẫu P. Gọi Pref(P) là tập mọi tiền tố. Trạng thái sau khi đọc x là σ(x) = hậu tố dài nhất của x thuộc Pref(P).
`fail(u)` = hậu tố thực sự dài nhất của u thuộc Pref(P).

**Định lý 1 (bất biến).** Vòng lặp khớp duy trì trạng thái = σ(x).
*Chứng minh* (quy nạp theo |x|). Đúng với x = ε. Giả sử trạng thái là u = σ(x), đọc thêm c. σ(xc) hoặc là ε, hoặc có dạng vc với v ∈ Pref(P) là hậu tố của x
(vì bỏ ký tự cuối của một tiền tố vẫn được tiền tố). Mọi hậu tố của x thuộc Pref(P) đều nằm trên chuỗi u, fail(u), fail²(u), … (theo định nghĩa fail, sắp giảm theo độ dài).
Thuật toán duyệt chuỗi này từ dài đến ngắn và dừng ở phần tử đầu tiên có cạnh goto theo c, nên lấy đúng v dài nhất. ∎

**Định lý 2 (đầy đủ).** Mọi mẫu kết thúc tại vị trí t đều được báo, và chỉ chúng.
*Chứng minh.* Mẫu p kết thúc tại t ⇔ p là hậu tố của x[..t] và p ∈ Pref(P) ⇔ p là hậu tố của σ(x[..t]) ⇔ p nằm trên chuỗi fail của σ. Liên kết `dict_link`
nhảy qua đúng các nút không kết thúc mẫu nên liệt kê đúng những p đó. ∎

**Độ phức tạp.** Dựng: O(Σ|p|) (mỗi nút xử lý khấu hao như KMP). Khớp: mỗi ký tự tăng độ sâu tối đa 1, mỗi bước fail giảm ít nhất 1 ⇒ tổng bước fail ≤ |T|;
cộng phần liệt kê: O(|T| + #khớp).

## 2. Hopcroft
DFA đầy đủ (Q, Σ, δ, q₀, F). p ≡ q ⇔ ∀w: δ*(p,w) ∈ F ⇔ δ*(q,w) ∈ F (Myhill–Nerode); DFA tối thiểu có các trạng thái là lớp tương đương.

**Thuật toán.** Khởi tạo phân hoạch {F, Q∖F}, hàng đợi W chứa khối nhỏ hơn. Lấy (A) ∈ W; với mỗi ký tự c, X = δ_c⁻¹(A); mỗi khối Y bị X cắt thành Y∩X, Y∖X
được thay bằng hai khối; nếu Y ∈ W thì đưa cả hai, ngược lại đưa khối **nhỏ hơn**.

**Định lý 3 (đúng đắn).** (i) *Không tách nhầm:* bất biến "hai trạng thái tương đương luôn cùng khối" — nếu p ≡ q thì δ(p,c) ≡ δ(q,c), nên chúng cùng thuộc hoặc cùng không thuộc
δ_c⁻¹(A) khi A là hợp các lớp tương đương. (ii) *Tách đủ:* khi W rỗng, phân hoạch ổn định với mọi (khối, ký tự): p,q cùng khối ⇒ δ(p,c), δ(q,c) cùng khối ⇒ theo quy nạp theo |w|, p ≡ q.
Vậy phân hoạch cuối đúng bằng ≡. Việc chỉ đưa nửa nhỏ là đủ: ổn định đối với Y và một nửa thì ổn định đối với nửa còn lại (X∖Y₁ = X ∩ δ⁻¹(Y₂)). ∎

**Độ phức tạp O(|Σ|·|Q| log |Q|).** Một trạng thái chỉ được lấy lại trong một khối ở W khi khối chứa nó đã giảm ít nhất một nửa, nên ≤ log₂|Q| lần cho mỗi ký tự; mỗi lần
tốn thời gian tỉ lệ số cạnh vào.

**Kiểm chứng độc lập.** Cài thêm Moore (O(|Σ||Q|²)) để đối chứng; so khớp số đếm với `count_policy`; kiểm Myhill–Nerode trên mẫu; đối chứng âm (gộp sai trạng thái làm số đếm lệch).
