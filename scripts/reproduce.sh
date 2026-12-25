#!/usr/bin/env bash
# Chạy lại kiểm tra và các thực nghiệm không cần dữ liệu thô (R4). Mọi bộ sinh ngẫu nhiên dùng seed cố định.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python}"

echo "== 1/7 mypy --strict ==";             "$PY" -m mypy
echo "== 2/7 pytest + độ phủ nhánh ≥ 85 % =="
"$PY" -m pytest --cov=passaudit --cov-branch --cov-report=term-missing --cov-fail-under=85 -p no:warnings
echo "== 3/7 bằng chứng N1, bảng T1/T3, T2 =="
"$PY" scripts/n1_report.py > /dev/null; "$PY" scripts/reduction_table.py > /dev/null; "$PY" scripts/report_automata.py > /dev/null
echo "== 4/7 benchmark =="
"$PY" scripts/bench_counting.py --repeats 15 --profile > /dev/null; "$PY" scripts/bench_new.py > /dev/null
echo "== 5/7 TypeScript (trùng Python trên fixture) =="
if command -v npm >/dev/null 2>&1; then (cd ts && npm ci --no-audit --no-fund && npm run typecheck && npm test); else echo "(bỏ qua: chưa cài Node)"; fi
echo "== 6/7 Lean 4 =="
if command -v lake >/dev/null 2>&1; then (cd lean && lake build && ./check_no_sorry.sh); else echo "(bỏ qua: chưa cài lake/elan)"; fi
echo "== 7/7 bảng nghiệm thu ==";           "$PY" scripts/build_acceptance.py
echo "XONG."
