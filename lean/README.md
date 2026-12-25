# PassAudit – Lean 4: nguyên lý bao hàm – loại trừ (yêu cầu M6)

Chứng minh hình thức bằng Lean 4 + Mathlib, đã kiểm tra bằng `lake build`; không dùng `sorry`,
`admit`, `native_decide` hay tiên đề thêm. Toolchain: `leanprover/lean4:v4.37.1`;
Mathlib ghim ở tag `v4.37.1` (commit `58f6e1abecd1dd1ec62c854c5c1d0aa266502bcf`, xem `lake-manifest.json`).

## Cách build
    curl -sSfL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --default-toolchain none
    cd lean
    lake exe cache get   # tải .olean dựng sẵn của Mathlib (nếu host cache bị chặn thì bỏ qua, lake sẽ tự biên dịch)
    lake build           # build thư viện PassAudit
    ./check_no_sorry.sh  # quét sorry/admit/axiom + `#print axioms` (chỉ cho phép propext, Classical.choice, Quot.sound)
Đừng chạy `lake update` (sẽ đổi phiên bản đã ghim). Nếu buộc phải chạy, đặt `MATHLIB_NO_CACHE_ON_UPDATE=1`.

## Phát biểu (PassAudit/InclusionExclusion.lean)
`α` là `Fintype` có `DecidableEq`, `cls : α → Fin m`, `C cls j = univ.filter (cls · = j)`,
`N cls ℓ = #{w : Fin ℓ → α | ∀ j, ∃ i, cls (w i) = j}`, `NR cls R ℓ` tương tự nhưng chỉ với `j ∈ R`.

    theorem NR_eq_sum_powerset (cls : α → Fin m) (R : Finset (Fin m)) (ℓ : ℕ) :
      (NR cls R ℓ : ℤ) = ∑ J ∈ R.powerset,
        (-1) ^ J.card * ((Fintype.card α : ℤ) - ∑ j ∈ J, ((C cls j).card : ℤ)) ^ ℓ
    theorem N_eq_sum_powerset (cls : α → Fin m) (ℓ : ℕ) :      -- định lý T1
      (N cls ℓ : ℤ) = ∑ J : Finset (Fin m),
        (-1) ^ J.card * ((Fintype.card α : ℤ) - ∑ j ∈ J, ((C cls j).card : ℤ)) ^ ℓ
Hệ quả: `N_le`, `NR_le` (`N ≤ |α|^ℓ`) và `N_lt`, `NR_lt` (bất đẳng thức chặt: `ℓ ≥ 1` và có lớp `j ∈ R`
với `|C j| < |α|`, hoặc `ℓ = 0` và `R ≠ ∅`). `N_eq_sum_powerset'` là T1 viết thẳng bằng `univ.filter`.
`PassAudit/Examples.lean` kiểm tra số trên ví dụ nhỏ bằng `decide`.

## Ý tưởng chứng minh
1. Tổng quát hoá: chứng minh cho tập lớp bắt buộc `R`, rồi lấy `R = univ` (`N = NR univ`).
2. Đặt `S j` = tập xâu *tránh hẳn* lớp `j`; xâu hợp lệ = `⋂_{j∈R} (S j)ᶜ` (`R.inf (fun j => (S j)ᶜ)`).
3. Áp dụng `Finset.inclusion_exclusion_card_inf_compl` của Mathlib: số xâu hợp lệ = `∑_{J⊆R} (-1)^|J| · |⋂_{j∈J} S j|`.
4. `⋂_{j∈J} S j` = các hàm `Fin ℓ → {a | cls a ∉ J}` = `Fintype.piFinset`, nên lực lượng là `|{a | cls a ∉ J}|^ℓ`.
5. Các lớp đôi một rời nhau nên `|{a | cls a ∉ J}| + ∑_{j∈J} |C j| = |α|` (`Finset.card_biUnion`); chuyển sang `ℤ`.
6. Ghép lại, và `Finset.powerset_univ` cho dạng `∑ J : Finset (Fin m)`.
