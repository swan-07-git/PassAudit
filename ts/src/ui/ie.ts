/** Nguyên lý bù trừ (T1): N(ℓ) = Σ_J (−1)^{|J|} (|Σ| − Σ_{j∈J}|C_j|)^ℓ — số xâu độ dài ℓ chứa ít nhất một ký tự mỗi lớp bắt buộc. */
export function countRequired(sigma: number, requiredSizes: number[], length: number): bigint {
  const m = requiredSizes.length;
  let total = 0n;
  for (let mask = 0; mask < 1 << m; mask++) {
    let removed = 0;
    let bits = 0;
    for (let j = 0; j < m; j++) if (mask >> j & 1) { removed += requiredSizes[j]!; bits++; }
    const term = BigInt(sigma - removed) ** BigInt(length);
    total += bits % 2 === 0 ? term : -term;
  }
  return total;
}
export function log2Big(x: bigint): number {
  if (x <= 0n) return -Infinity;
  const s = x.toString(2);
  const top = s.length > 52 ? s.slice(0, 52) : s;
  return Math.log2(parseInt(top, 2)) + (s.length - top.length);
}
