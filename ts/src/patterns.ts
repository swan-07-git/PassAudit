/** Mẫu mở khóa Android 3×3 (F7, T6): quy hoạch động trên (tập đã dùng, điểm cuối), trùng passaudit/pins/patterns.py. */
const gcd = (a: number, b: number): number => (b === 0 ? a : gcd(b, a % b));

/** SKIP[a][b] = điểm bị nhảy qua (hoặc −1), suy ra từ hình học. */
export const SKIP: number[][] = Array.from({ length: 9 }, (_, a) =>
  Array.from({ length: 9 }, (_, b) => {
    if (a === b) return -1;
    const [ra, ca, rb, cb] = [Math.floor(a / 3), a % 3, Math.floor(b / 3), b % 3];
    const [dr, dc] = [rb - ra, cb - ca];
    return gcd(Math.abs(dr), Math.abs(dc)) <= 1 ? -1 : (ra + dr / 2) * 3 + (ca + dc / 2);
  }),
);

export function validStep(mask: number, a: number, b: number): boolean {
  if (a === b || (mask >> b) & 1) return false;
  const s = SKIP[a]![b]!;
  return s < 0 || ((mask >> s) & 1) === 1;
}

export function isValidPattern(points: readonly number[]): boolean {
  if (!points.length || points.some((p) => !Number.isInteger(p) || p < 0 || p > 8) || new Set(points).size !== points.length) return false;
  let mask = 1 << points[0]!;
  for (let k = 1; k < points.length; k++) {
    if (!validStep(mask, points[k - 1]!, points[k]!)) return false;
    mask |= 1 << points[k]!;
  }
  return true;
}

export function patternsByLength(maxLen = 9, start?: number): Record<number, number> {
  let cur = new Map<number, number>();
  for (let p = 0; p < 9; p++) if (start === undefined || p === start) cur.set((1 << p) * 16 + p, 1);
  const out: Record<number, number> = {};
  const sum = (m: Map<number, number>): number => [...m.values()].reduce((x, y) => x + y, 0);
  out[1] = sum(cur);
  for (let l = 2; l <= maxLen; l++) {
    const nxt = new Map<number, number>();
    for (const [key, c] of cur) {
      const mask = Math.floor(key / 16);
      const a = key % 16;
      for (let b = 0; b < 9; b++) {
        if (validStep(mask, a, b)) {
          const k2 = (mask | (1 << b)) * 16 + b;
          nxt.set(k2, (nxt.get(k2) ?? 0) + c);
        }
      }
    }
    out[l] = sum(nxt);
    cur = nxt;
  }
  return out;
}

export function totalPatterns(lo = 4, hi = 9): number {
  const by = patternsByLength(9);
  let s = 0;
  for (let l = Math.max(lo, 1); l <= Math.min(hi, 9); l++) s += by[l]!;
  return s;
}

export const startClass = (p: number): "tâm" | "góc" | "cạnh" => (p === 4 ? "tâm" : [0, 2, 6, 8].includes(p) ? "góc" : "cạnh");

/** Số bước "nhảy" hợp lệ (đi qua điểm đã dùng) trong một mẫu — mẫu có nhảy khó đoán hơn mẫu chỉ đi giữa các điểm kề. */
export function countJumps(points: readonly number[]): number {
  let j = 0;
  for (let k = 1; k < points.length; k++) if (SKIP[points[k - 1]!]![points[k]!]! >= 0) j++;
  return j;
}
