import Mathlib.Combinatorics.Enumerative.InclusionExclusion
import Mathlib.Data.Fintype.BigOperators
import Mathlib.Data.Fintype.Lattice
import Mathlib.Data.Fintype.Powerset
import Mathlib.Algebra.Order.BigOperators.Group.Finset

/-!
# PassAudit: nguyên lý bao hàm – loại trừ cho xâu chứa đủ các lớp ký tự (yêu cầu M6)

Bối cảnh: bảng chữ cái `α` (hữu hạn) được tô màu bởi `cls : α → Fin m`; các lớp ký tự
`C j = {a | cls a = j}` chia `α` thành `m` phần rời nhau (ví dụ: chữ thường, chữ hoa,
chữ số, ký tự đặc biệt).  Một mật khẩu là một xâu độ dài `ℓ`, tức hàm `w : Fin ℓ → α`.

Kết quả chính (định lý T1):

  `N ℓ = ∑ J ⊆ {0,…,m-1}, (-1)^|J| * (|α| - ∑_{j ∈ J} |C j|)^ℓ`

với `N ℓ` là số xâu độ dài `ℓ` chứa ít nhất một ký tự của MỖI lớp.

Chúng ta chứng minh phiên bản tổng quát hơn với tập lớp bắt buộc `R ⊆ Fin m`
(chỉ các lớp trong `R` phải xuất hiện), rồi suy ra T1 bằng cách lấy `R = univ`.

Ý tưởng chứng minh: gọi `S j` là tập các xâu *tránh hoàn toàn* lớp `j`.  Xâu hợp lệ
là giao của các phần bù `(S j)ᶜ` với `j ∈ R`.  Áp dụng nguyên lý bao hàm – loại trừ có sẵn
của Mathlib (`Finset.inclusion_exclusion_card_inf_compl`), còn lại phải đếm giao
`⋂_{j ∈ J} S j`: đó đúng là các hàm `Fin ℓ → {a // cls a ∉ J}`, và có
`|{a // cls a ∉ J}| = |α| - ∑_{j ∈ J} |C j|` do các lớp đôi một rời nhau.
-/

open Finset

namespace PassAudit

variable {α : Type*} [Fintype α] {m : ℕ}

/-! ## Định nghĩa -/

/-- Lớp ký tự thứ `j`: tập các ký tự `a : α` có màu `cls a = j`. -/
def C (cls : α → Fin m) (j : Fin m) : Finset α :=
  Finset.univ.filter (fun a => cls a = j)

/-- `a` thuộc lớp `j` khi và chỉ khi `cls a = j`. -/
@[simp] lemma mem_C {cls : α → Fin m} {j : Fin m} {a : α} : a ∈ C cls j ↔ cls a = j := by
  simp [C]

/-- `NR cls R ℓ`: số xâu độ dài `ℓ` chứa ít nhất một ký tự của mỗi lớp trong tập bắt buộc `R`. -/
def NR (cls : α → Fin m) (R : Finset (Fin m)) (ℓ : ℕ) : ℕ :=
  (Finset.univ.filter (fun w : Fin ℓ → α => ∀ j ∈ R, ∃ i : Fin ℓ, cls (w i) = j)).card

/-- `N cls ℓ`: số xâu độ dài `ℓ` chứa ít nhất một ký tự của MỌI lớp `j : Fin m`. -/
def N (cls : α → Fin m) (ℓ : ℕ) : ℕ :=
  (Finset.univ.filter (fun w : Fin ℓ → α => ∀ j : Fin m, ∃ i : Fin ℓ, cls (w i) = j)).card

/-- `N` đúng là lực lượng của tập xâu hợp lệ như phát biểu ở đề bài (đồng nhất theo định nghĩa). -/
lemma N_def (cls : α → Fin m) (ℓ : ℕ) :
    N cls ℓ =
      (Finset.univ.filter (fun w : Fin ℓ → α => ∀ j : Fin m, ∃ i : Fin ℓ, cls (w i) = j)).card :=
  rfl

/-- `C cls j` đúng là `Finset.univ.filter (fun a => cls a = j)` (đồng nhất theo định nghĩa). -/
lemma C_def (cls : α → Fin m) (j : Fin m) :
    C cls j = Finset.univ.filter (fun a => cls a = j) :=
  rfl

/-- Khi `R = univ` thì ràng buộc "mọi lớp trong `R`" chính là "mọi lớp": `N = NR univ`. -/
lemma N_eq_NR (cls : α → Fin m) (ℓ : ℕ) : N cls ℓ = NR cls Finset.univ ℓ := by
  unfold N NR
  simp

/-! ## Bổ đề đếm: các xâu tránh một họ lớp -/

/-- Số ký tự nằm ngoài mọi lớp thuộc `J`, cộng với tổng kích thước các lớp trong `J`,
bằng `|α|`.  (Các lớp đôi một rời nhau nên hợp của chúng có đúng cỡ bằng tổng.) -/
lemma card_notMem_add_sum [DecidableEq α] (cls : α → Fin m) (J : Finset (Fin m)) :
    (Finset.univ.filter (fun a => cls a ∉ J)).card + ∑ j ∈ J, (C cls j).card
      = Fintype.card α := by
  -- hợp của các lớp trong `J` là tập các ký tự có màu thuộc `J`
  have hU : J.biUnion (C cls) = Finset.univ.filter (fun a => cls a ∈ J) := by
    ext a
    simp [mem_biUnion]
  -- các lớp đôi một rời nhau
  have hdisj : (J : Set (Fin m)).PairwiseDisjoint (C cls) := by
    intro i _ j _ hij
    rw [Function.onFun, Finset.disjoint_left]
    intro a hai haj
    exact hij ((mem_C.1 hai).symm.trans (mem_C.1 haj))
  have h := Finset.card_filter_add_card_filter_not (s := (Finset.univ : Finset α))
    (fun a => cls a ∈ J)
  rw [← Finset.card_biUnion hdisj, hU]
  rw [Finset.card_univ] at h
  omega

/-- Số xâu độ dài `ℓ` mà MỌI ký tự đều có màu ngoài `J` (tức là tránh toàn bộ các lớp trong `J`)
bằng `(|α| - ∑_{j ∈ J} |C j|)^ℓ`.  Phát biểu trong `ℤ` để tránh trừ tự nhiên. -/
lemma card_avoid [DecidableEq α] (cls : α → Fin m) (J : Finset (Fin m)) (ℓ : ℕ) :
    ((Finset.univ.filter (fun w : Fin ℓ → α => ∀ i, cls (w i) ∉ J)).card : ℤ)
      = ((Fintype.card α : ℤ) - ∑ j ∈ J, ((C cls j).card : ℤ)) ^ ℓ := by
  -- các xâu như vậy chính là các hàm `Fin ℓ → {a | cls a ∉ J}`
  have h1 : (Finset.univ.filter (fun w : Fin ℓ → α => ∀ i, cls (w i) ∉ J))
      = Fintype.piFinset (fun _ : Fin ℓ => Finset.univ.filter (fun a => cls a ∉ J)) := by
    ext w
    simp [Fintype.mem_piFinset]
  have h2 : ((Finset.univ.filter (fun a => cls a ∉ J)).card : ℤ)
      = (Fintype.card α : ℤ) - ∑ j ∈ J, ((C cls j).card : ℤ) := by
    have h := card_notMem_add_sum cls J
    have h3 : (((Finset.univ.filter (fun a => cls a ∉ J)).card + ∑ j ∈ J, (C cls j).card : ℕ) : ℤ)
        = (Fintype.card α : ℤ) := by exact_mod_cast h
    push_cast at h3
    omega
  rw [h1, Fintype.card_piFinset_const, Nat.cast_pow, h2]

/-! ## Định lý chính (phiên bản có tập lớp bắt buộc `R`) -/

/-- **Bao hàm – loại trừ với tập lớp bắt buộc `R`.**
Số xâu độ dài `ℓ` chứa ít nhất một ký tự của mỗi lớp `j ∈ R` bằng
`∑_{J ⊆ R} (-1)^|J| * (|α| - ∑_{j ∈ J} |C j|)^ℓ`. -/
theorem NR_eq_sum_powerset [DecidableEq α] (cls : α → Fin m) (R : Finset (Fin m)) (ℓ : ℕ) :
    (NR cls R ℓ : ℤ)
      = ∑ J ∈ R.powerset,
          (-1) ^ J.card * ((Fintype.card α : ℤ) - ∑ j ∈ J, ((C cls j).card : ℤ)) ^ ℓ := by
  -- `S j` : các xâu tránh hoàn toàn lớp `j`
  let S : Fin m → Finset (Fin ℓ → α) :=
    fun j => Finset.univ.filter (fun w => ∀ i, cls (w i) ≠ j)
  -- xâu hợp lệ = giao các phần bù `(S j)ᶜ`, `j ∈ R`
  have hinf : R.inf (fun j => (S j)ᶜ)
      = Finset.univ.filter (fun w : Fin ℓ → α => ∀ j ∈ R, ∃ i : Fin ℓ, cls (w i) = j) := by
    ext w
    simp [S, Finset.mem_inf]
  -- giao các `S j`, `j ∈ J` = các xâu tránh mọi lớp trong `J`
  have hinf2 : ∀ J : Finset (Fin m),
      J.inf S = Finset.univ.filter (fun w : Fin ℓ → α => ∀ i, cls (w i) ∉ J) := by
    intro J
    ext w
    simp only [S, Finset.mem_inf, Finset.mem_filter, Finset.mem_univ, true_and]
    constructor
    · intro h i hi
      exact h _ hi i rfl
    · intro h j hj i hij
      exact h i (hij ▸ hj)
  -- nguyên lý bao hàm – loại trừ của Mathlib
  have key := Finset.inclusion_exclusion_card_inf_compl R S
  rw [hinf] at key
  unfold NR
  rw [key]
  refine Finset.sum_congr rfl (fun J _ => ?_)
  rw [hinf2 J, card_avoid]

/-! ## Định lý chính T1 (mọi lớp đều phải xuất hiện) -/

/-- **Định lý T1 (bao hàm – loại trừ cho mật khẩu chứa đủ mọi lớp ký tự).**
`N ℓ = ∑_{J ⊆ Fin m} (-1)^|J| * (|α| - ∑_{j ∈ J} |C j|)^ℓ`. -/
theorem N_eq_sum_powerset [DecidableEq α] (cls : α → Fin m) (ℓ : ℕ) :
    (N cls ℓ : ℤ)
      = ∑ J : Finset (Fin m),
          (-1) ^ J.card * ((Fintype.card α : ℤ) - ∑ j ∈ J, ((C cls j).card : ℤ)) ^ ℓ := by
  rw [N_eq_NR, NR_eq_sum_powerset, Finset.powerset_univ]

/-- Phát biểu T1 viết hoàn toàn bằng `Finset.univ.filter`, không qua định nghĩa phụ `N`, `C`
(dạng đúng như đề bài). -/
theorem N_eq_sum_powerset' [DecidableEq α] (cls : α → Fin m) (ℓ : ℕ) :
    ((Finset.univ.filter
        (fun w : Fin ℓ → α => ∀ j : Fin m, ∃ i : Fin ℓ, cls (w i) = j)).card : ℤ)
      = ∑ J : Finset (Fin m),
          (-1) ^ J.card * ((Fintype.card α : ℤ)
            - ∑ j ∈ J, ((Finset.univ.filter (fun a => cls a = j)).card : ℤ)) ^ ℓ :=
  N_eq_sum_powerset cls ℓ

/-! ## Hệ quả: chặn trên và chặn trên chặt -/

/-- Số xâu hợp lệ không vượt quá tổng số xâu: `NR ≤ |α|^ℓ`. -/
theorem NR_le (cls : α → Fin m) (R : Finset (Fin m)) (ℓ : ℕ) :
    NR cls R ℓ ≤ Fintype.card α ^ ℓ := by
  unfold NR
  calc _ ≤ (Finset.univ : Finset (Fin ℓ → α)).card := Finset.card_filter_le _ _
    _ = Fintype.card α ^ ℓ := by simp

/-- Số xâu hợp lệ (đủ mọi lớp) không vượt quá tổng số xâu: `N ≤ |α|^ℓ`. -/
theorem N_le (cls : α → Fin m) (ℓ : ℕ) : N cls ℓ ≤ Fintype.card α ^ ℓ := by
  rw [N_eq_NR]
  exact NR_le cls _ ℓ

/-- Bất đẳng thức chặt: `NR < |α|^ℓ` nếu (`ℓ ≥ 1` và có lớp bắt buộc `j ∈ R` thật sự nhỏ hơn
cả bảng chữ cái) hoặc (`ℓ = 0` và `R ≠ ∅`). -/
theorem NR_lt (cls : α → Fin m) (R : Finset (Fin m)) (ℓ : ℕ)
    (h : (1 ≤ ℓ ∧ ∃ j ∈ R, (C cls j).card < Fintype.card α) ∨ (ℓ = 0 ∧ R.Nonempty)) :
    NR cls R ℓ < Fintype.card α ^ ℓ := by
  have hcard : (Finset.univ : Finset (Fin ℓ → α)).card = Fintype.card α ^ ℓ := by simp
  unfold NR
  rw [← hcard]
  apply Finset.card_lt_card
  rw [Finset.ssubset_iff_of_subset (Finset.filter_subset _ _)]
  rcases h with ⟨-, j, hj, hlt⟩ | ⟨rfl, j, hj⟩
  · -- có ký tự `a` nằm ngoài lớp `j`; xâu hằng `a a … a` không chứa lớp `j`
    obtain ⟨a, ha⟩ : ∃ a, cls a ≠ j := by
      by_contra hcon
      have hcon : ∀ a, cls a = j := fun a => by_contra fun h => hcon ⟨a, h⟩
      have hC : C cls j = Finset.univ := Finset.eq_univ_iff_forall.2 (fun a => by simp [hcon a])
      rw [hC, Finset.card_univ] at hlt
      exact lt_irrefl _ hlt
    refine ⟨fun _ => a, Finset.mem_univ _, ?_⟩
    simp only [Finset.mem_filter, Finset.mem_univ, true_and, not_forall, not_exists]
    exact ⟨j, hj, fun _ => ha⟩
  · -- `ℓ = 0`: xâu rỗng không chứa ký tự nào nên không phủ được lớp `j ∈ R`
    refine ⟨fun i => i.elim0, Finset.mem_univ _, ?_⟩
    simp only [Finset.mem_filter, Finset.mem_univ, true_and, not_forall, not_exists]
    exact ⟨j, hj, fun i => i.elim0⟩

/-- Bất đẳng thức chặt cho T1 (`R = univ`): `N < |α|^ℓ` nếu (`ℓ ≥ 1` và có lớp `j` thật sự
nhỏ hơn cả bảng chữ cái) hoặc (`ℓ = 0` và `m ≥ 1`). -/
theorem N_lt (cls : α → Fin m) (ℓ : ℕ)
    (h : (1 ≤ ℓ ∧ ∃ j : Fin m, (C cls j).card < Fintype.card α) ∨ (ℓ = 0 ∧ 0 < m)) :
    N cls ℓ < Fintype.card α ^ ℓ := by
  rw [N_eq_NR]
  apply NR_lt
  rcases h with ⟨h1, j, hj⟩ | ⟨h0, hm⟩
  · exact Or.inl ⟨h1, j, Finset.mem_univ _, hj⟩
  · exact Or.inr ⟨h0, Finset.univ_nonempty_iff.2 ⟨⟨0, hm⟩⟩⟩

end PassAudit
