#!/usr/bin/env bash
# Kiểm thử đột biến (R3) trên một mô-đun, chạy trong BẢN SAO của repo để không đụng cấu hình gốc.
# Dùng:  scripts/run_mutation.sh <tên> <đường-dẫn-mô-đun,...> <test1.py,test2.py,...>
#   vd.: scripts/run_mutation.sh bloom passaudit/bloom/filter.py,passaudit/bloom/theory.py tests/test_bloom_core.py
set -euo pipefail
NAME="$1"; MODS="$2"; TESTS="$3"
SRC="$(cd "$(dirname "$0")/.." && pwd)"
DST="${TMPDIR:-/tmp}/mut_$NAME"
rm -rf "$DST"; mkdir -p "$DST"
cp -r "$SRC/passaudit" "$SRC/pyproject.toml" "$DST/"
mkdir -p "$DST/tests"; cp -r "$SRC/tests/fixtures" "$SRC/tests/conftest.py" "$DST/tests/" 2>/dev/null || true
IFS=',' read -ra T <<< "$TESTS"; for t in "${T[@]}"; do cp "$SRC/$t" "$DST/tests/"; done
rm -rf "$DST/passaudit/web/data/bloom.bin"   # nhẹ bản sao; test lõi không cần tệp 20 MB
python3 - "$DST/pyproject.toml" "$MODS" <<'PY'
import re, sys
p, mods = sys.argv[1], sys.argv[2].split(",")
s = open(p, encoding="utf-8").read()
s = re.sub(r"\[tool\.mutmut\].*?(?=\n\[|\Z)", "", s, flags=re.S)
s += '\n[tool.mutmut]\npaths_to_mutate = [' + ", ".join(f'"{m}"' for m in mods) + ']\ntests_dir = ["tests/"]\nalso_copy = ["passaudit/", "pyproject.toml"]\npytest_add_cli_args = ["-p", "no:warnings", "-p", "no:cacheprovider"]\nmutate_only_covered_lines = false\n'
open(p, "w", encoding="utf-8").write(s)
PY
cd "$DST"
PY="${PYTHON:-/home/claude/venv/bin/python}"
"$PY" -m mutmut run --max-children 2 || true
"$PY" -m mutmut results | tee "$DST/results.txt" | tail -40
