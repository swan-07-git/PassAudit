import PassAudit.InclusionExclusion

/-!
# Ví dụ số nhỏ kiểm tra phát biểu (chỉ để kiểm thử, không dùng trong chứng minh chính)

Bảng chữ cái `Fin 3 = {0, 1, 2}`, hai lớp: lớp 0 = `{0}` (1 ký tự), lớp 1 = `{1, 2}` (2 ký tự).
Mọi đẳng thức dưới đây được kernel kiểm tra bằng `decide` thuần tuý (không dùng trình biên dịch gốc).
-/

namespace PassAudit.Examples

/-- Tô màu: ký tự `0` thuộc lớp 0, hai ký tự còn lại thuộc lớp 1. -/
def clsEx : Fin 3 → Fin 2 := fun a => if a.val = 0 then 0 else 1

/-- Độ dài 1: không thể chứa đủ cả hai lớp. -/
example : N clsEx 1 = 0 := by decide

/-- Độ dài 2: `0` đứng trước hoặc sau một ký tự lớp 1: `2 * 1 * 2 = 4` xâu. -/
example : N clsEx 2 = 4 := by decide

/-- Độ dài 3: `27 - 2^3 - 1^3 + 0^3 = 18` xâu. -/
example : N clsEx 3 = 18 := by decide

/-- Vế phải của định lý T1 với `ℓ = 2`: `9 - 4 - 1 + 0 = 4`, khớp với vế trái ở trên. -/
example :
    (∑ J : Finset (Fin 2), (-1 : ℤ) ^ J.card *
      ((Fintype.card (Fin 3) : ℤ) - ∑ j ∈ J, ((C clsEx j).card : ℤ)) ^ 2) = 4 := by
  decide

/-- Dùng chính định lý T1 để suy ra giá trị `N clsEx 2 = 4` (đối chiếu hai chiều). -/
example : N clsEx 2 = 4 := by
  have h := N_eq_sum_powerset clsEx 2
  have h2 : (∑ J : Finset (Fin 2), (-1 : ℤ) ^ J.card *
      ((Fintype.card (Fin 3) : ℤ) - ∑ j ∈ J, ((C clsEx j).card : ℤ)) ^ 2) = 4 := by decide
  rw [h2] at h
  exact_mod_cast h

end PassAudit.Examples
