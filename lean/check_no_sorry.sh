#!/usr/bin/env bash
# Kiểm tra tính "sạch" của phần chứng minh Lean (yêu cầu M6):
#   (1) không có sorry / admit / axiom / native_decide trong mọi tệp .lean dưới PassAudit/;
#   (2) sau khi build, `#print axioms` cho các định lý chính chỉ được liệt kê
#       propext, Classical.choice, Quot.sound.
# Dùng: ./check_no_sorry.sh          (quét + lake build + kiểm tra tiên đề)
#       SKIP_AXIOMS=1 ./check_no_sorry.sh   (chỉ quét văn bản, không build)
# Lưu ý: quét theo từ khoá thuần văn bản (kể cả trong chú thích) nên chủ ý bảo thủ:
# các tệp nguồn không được chứa các từ bị cấm, ngay cả trong comment.
set -euo pipefail

cd "$(dirname "$0")"
export PATH="$HOME/.elan/bin:$PATH"

# ---------- (1) quét văn bản ----------
echo "[1/2] Quét từ khoá bị cấm trong PassAudit/ và PassAudit.lean ..."
files=$(find PassAudit -name '*.lean' -print; echo PassAudit.lean)
# shellcheck disable=SC2086
if grep -nwE 'sorry|admit|axiom|native_decide' $files; then
  echo "LỖI: tìm thấy từ khoá bị cấm (sorry/admit/axiom/native_decide) ở trên." >&2
  exit 1
fi
echo "OK: không có sorry/admit/axiom/native_decide."

if [ "${SKIP_AXIOMS:-0}" = "1" ]; then
  echo "Bỏ qua bước (2) vì SKIP_AXIOMS=1."
  exit 0
fi

# ---------- (2) build + #print axioms ----------
echo "[2/2] lake build PassAudit rồi kiểm tra #print axioms ..."
lake build PassAudit

check=${CHECK_FILE:-scripts/AxiomsCheck.lean}
out=$(lake env lean "$check" 2>&1) || { echo "$out" >&2; echo "LỖI: không chạy được $check" >&2; exit 1; }
echo "$out"

expected=$(grep -c '^#print axioms' "$check")
got=$(grep -c "^'PassAudit\." <<<"$out" || true)
if [ "$expected" != "$got" ]; then
  echo "LỖI: kỳ vọng $expected dòng kết quả #print axioms, nhận được $got." >&2
  exit 1
fi

allowed=" propext Classical.choice Quot.sound "
bad=0
while IFS= read -r line; do
  case "$line" in
    *"depends on axioms: ["*)
      list=${line#*\[}; list=${list%\]*}
      IFS=',' read -ra axs <<<"$list"
      for a in "${axs[@]}"; do
        a=$(echo "$a" | tr -d '[:space:]')
        case "$allowed" in
          *" $a "*) ;;
          *) echo "LỖI: tiên đề không được phép: $a  (trong: $line)" >&2; bad=1 ;;
        esac
      done ;;
    *"does not depend on any axioms"*) ;;
    "'PassAudit."*) echo "LỖI: dòng không nhận dạng được: $line" >&2; bad=1 ;;
  esac
done <<<"$out"

if [ "$bad" != "0" ]; then exit 1; fi
echo "OK: mọi định lý chỉ phụ thuộc vào {propext, Classical.choice, Quot.sound}."
