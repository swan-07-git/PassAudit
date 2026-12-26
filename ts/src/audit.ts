/**
 * Chấm mật khẩu cục bộ (F3) — bản TypeScript, trùng từng bước với passaudit/audit/engine.py (đặc tả: docs/AUDIT_SPEC.md).
 * Mọi thao tác theo *code point* sau chuẩn hoá NFC; số đoán tính trong miền log10.
 */
import { AhoCorasick, cpLen, foldChar, foldText } from "./aho.js";

export const REF_YEAR = 2026;
export const LMAX = 16;
export const PENALTY_LOG10 = 4.0;
export const MIN_TOKEN = 3;
export const SCORE_BOUNDS = [3.0, 6.0, 8.0, 10.0];

const LEET_A: Record<string, string> = {
  "@": "a", "4": "a", "8": "b", "(": "c", "3": "e", "6": "g", "0": "o", $: "s", "5": "s", "7": "t", "+": "t",
  "2": "z", "1": "i", "!": "i", "|": "i",
};
const LEET_B: Record<string, string> = { ...LEET_A, "1": "l", "!": "l", "|": "l" };

export type PatternType = "dictionary" | "leet" | "keyboard" | "date" | "repeat" | "sequence" | "bruteforce";
export interface Pattern {
  type: PatternType;
  i: number;
  j: number;
  token: string;
  guessesLog10: number;
  extra: Record<string, string | number | boolean>;
}
export interface AuditResult {
  length: number;
  cardinality: number;
  guessesLog10: number;
  score: number;
  patterns: Pattern[];
  sequence: Pattern[];
  warnings: string[];
  crackTime: { online_1e4: string; offline_1e10: string };
}

// ---------------------------------------------------------------- bàn phím QWERTY
const ROWS = ["`1234567890-=", "qwertyuiop[]\\", "asdfghjkl;'", "zxcvbnm,./"];
const SHIFT = ["~!@#$%^&*()_+", "QWERTYUIOP{}|", 'ASDFGHJKL:"', "ZXCVBNM<>?"];
const OFFSET4 = [0, 6, 7, 9];
const kbKey = (y: number, x: number): number => y * 1000 + x;

interface Kb {
  pos: Map<string, [number, number, boolean]>;
  adj: Map<number, Set<number>>;
  avgDeg: number;
  keys: number;
}
function buildKeyboard(): Kb {
  const pos = new Map<string, [number, number, boolean]>();
  for (let y = 0; y < 4; y++) {
    const row = [...ROWS[y]!];
    const sh = [...SHIFT[y]!];
    row.forEach((a, i) => {
      pos.set(a, [y, OFFSET4[y]! + 4 * i, false]);
      pos.set(sh[i]!, [y, OFFSET4[y]! + 4 * i, true]);
    });
  }
  const keys = [...new Set([...pos.values()].map(([y, x]) => kbKey(y, x)))].sort((a, b) => a - b);
  const adj = new Map<number, Set<number>>();
  for (const k of keys) adj.set(k, new Set());
  for (const a of keys) {
    for (const b of keys) {
      if (a === b) continue;
      const [y1, x1] = [Math.floor(a / 1000), a % 1000];
      const [y2, x2] = [Math.floor(b / 1000), b % 1000];
      const dx = Math.abs(x1 - x2);
      if ((y1 === y2 && dx === 4) || (Math.abs(y1 - y2) === 1 && dx < 4)) adj.get(a)!.add(b);
    }
  }
  let sum = 0;
  for (const s of adj.values()) sum += s.size;
  return { pos, adj, avgDeg: sum / adj.size, keys: adj.size };
}
const KB = buildKeyboard();

// ---------------------------------------------------------------- tiện ích số
export function combF(n: number, k: number): number {
  if (k < 0 || k > n) return 0;
  k = Math.min(k, n - k);
  let r = 1.0;
  for (let i = 1; i <= k; i++) r = (r * (n - k + i)) / i;
  return r;
}
export function log10Add(a: number, b: number): number {
  const [hi, lo] = a >= b ? [a, b] : [b, a];
  return hi + Math.log10(1.0 + 10.0 ** (lo - hi));
}
const LOGFACT: number[] = [0, 0];
export function log10Factorial(n: number): number {
  while (LOGFACT.length <= n) LOGFACT.push(LOGFACT[LOGFACT.length - 1]! + Math.log10(LOGFACT.length));
  return LOGFACT[n]!;
}

export function stripMarks(s: string): string {
  const d = s.normalize("NFD").replace(/đ/g, "d").replace(/Đ/g, "D");
  return d.replace(/\p{Mn}/gu, "").normalize("NFC");
}

const isDigit = (c: string): boolean => c >= "0" && c <= "9" && c.length === 1;
const isAsciiAlnum = (c: string): boolean =>
  c.length === 1 && ((c >= "0" && c <= "9") || (c >= "a" && c <= "z") || (c >= "A" && c <= "Z"));
const isLetter = (c: string): boolean => /^\p{L}$/u.test(c);

export function caseMult(token: readonly string[]): number {
  const letters = token.filter(isLetter);
  const up = letters.filter((c) => c !== foldChar(c)).length;
  const lo = letters.length - up;
  if (up === 0) return 1.0;
  const t0 = token[0]!;
  if ((up === 1 && t0 !== foldChar(t0)) || lo === 0) return 2.0;
  let s = 0;
  for (let i = 1; i <= Math.min(up, lo); i++) s += combF(up + lo, i);
  return Math.max(2.0, s);
}

export function cardinality(chars: readonly string[]): number {
  let c = 0;
  if (chars.some((ch) => ch >= "a" && ch <= "z")) c += 26;
  if (chars.some((ch) => ch >= "A" && ch <= "Z")) c += 26;
  if (chars.some(isDigit)) c += 10;
  if (chars.some((ch) => ch.charCodeAt(0) < 128 && !isAsciiAlnum(ch))) c += 33;
  if (chars.some((ch) => ch.codePointAt(0)! >= 128)) c += 100;
  return Math.max(c, 1);
}

// ---------------------------------------------------------------- dữ liệu
/** Tra từng xâu con trong bảng băm: khởi tạo nhanh, cho cùng danh sách khớp và cùng thứ tự với Aho–Corasick.
 *  Chỉ dùng cho lần chấm đầu khi service worker vừa khởi động. */
class SubstringScan {
  private readonly words = new Set<string>();
  private longest = 0;
  constructor(patterns: Iterable<string>) {
    for (const p of patterns) {
      const n = cpLen(p);
      if (n < MIN_TOKEN) continue;
      this.words.add(p);
      if (n > this.longest) this.longest = n;
    }
  }
  findAll(text: readonly string[]): ReturnType<AhoCorasick["findAll"]> {
    const out: ReturnType<AhoCorasick["findAll"]> = [];
    const low = text.map((c) => foldText(c));
    for (let end = 1; end <= text.length; end++) {
      for (let start = Math.max(0, end - this.longest); start <= end - MIN_TOKEN; start++) {
        const w = low.slice(start, end).join("");
        if (this.words.has(w)) out.push({ start, endExclusive: end, pattern: w, index: 0 });
      }
    }
    return out;
  }
}

export interface Dict {
  name: string;
  ac: Pick<AhoCorasick, "findAll">;
  rank: Map<string, number>;
}
export interface AuditData {
  dictionaries: Dict[];
}

export function buildAuditData(passwords: string[], english: string[], vietnamese: string[], fast = false): AuditData {
  const matcher = (keys: string[]) => (fast ? new SubstringScan(keys) : new AhoCorasick(keys.filter((w) => cpLen(w) >= MIN_TOKEN), true));
  const dicts: Dict[] = [];
  for (const [name, words] of [["passwords", passwords], ["english", english]] as const) {
    const rank = new Map<string, number>();
    words.forEach((w, i) => {
      if (!rank.has(w)) rank.set(w, i + 1);
    });
    dicts.push({ name, ac: matcher([...rank.keys()]), rank });
  }
  const vr = new Map<string, number>();
  vietnamese.forEach((w, i) => {
    if (!vr.has(w)) vr.set(w, i + 1);
  });
  vietnamese.forEach((w, i) => {
    const s = stripMarks(w);
    if (s !== w && (!vr.has(s) || vr.get(s)! > i + 1)) vr.set(s, i + 1);
  });
  dicts.push({ name: "vietnamese", ac: matcher([...vr.keys()]), rank: vr });
  return { dictionaries: dicts };
}

export function parseWordList(text: string): string[] {
  return text.split("\n").filter((w) => w !== "");
}

// ---------------------------------------------------------------- bộ dò
function dictionaryMatches(chars: readonly string[], data: AuditData): Pattern[] {
  const out: Pattern[] = [];
  const rankOf = (d: Dict, pat: string): number => d.rank.get(foldText(pat)) ?? d.rank.get(pat)!;
  for (const d of data.dictionaries) {
    for (const m of d.ac.findAll(chars)) {
      const tok = chars.slice(m.start, m.endExclusive);
      const r = rankOf(d, m.pattern);
      out.push({
        type: "dictionary", i: m.start, j: m.endExclusive - 1, token: tok.join(""),
        guessesLog10: Math.log10(r) + Math.log10(caseMult(tok)), extra: { dictionary: d.name, rank: r },
      });
    }
  }
  const folded = chars.map(foldChar);
  for (const [tag, table] of [["a", LEET_A], ["b", LEET_B]] as const) {
    const un = chars.map((c) => table[foldChar(c)] ?? c);
    if (un.every((c, k) => c === folded[k])) continue;
    for (const d of data.dictionaries) {
      for (const m of d.ac.findAll(un)) {
        const tok = chars.slice(m.start, m.endExclusive);
        let subs = 0;
        for (let k = m.start; k < m.endExclusive; k++) {
          const f = folded[k]!;
          if (f in table && table[f] !== f) subs++;
        }
        if (subs === 0) continue;
        const r = rankOf(d, m.pattern);
        out.push({
          type: "leet", i: m.start, j: m.endExclusive - 1, token: tok.join(""),
          guessesLog10: Math.log10(r) + Math.log10(caseMult(tok)) + subs * Math.log10(2.0),
          extra: { dictionary: d.name, rank: r, subs, map: tag },
        });
      }
    }
  }
  return out;
}

function keyboardMatches(chars: readonly string[]): Pattern[] {
  const out: Pattern[] = [];
  const n = chars.length;
  let i = 0;
  while (i < n - 1) {
    let j = i;
    let turns = 1;
    let lastDir: [number, number] | null = null;
    while (j + 1 < n && KB.pos.has(chars[j]!) && KB.pos.has(chars[j + 1]!)) {
      const a = KB.pos.get(chars[j]!)!;
      const b = KB.pos.get(chars[j + 1]!)!;
      if (!KB.adj.get(kbKey(a[0], a[1]))!.has(kbKey(b[0], b[1]))) break;
      const d: [number, number] = [b[0] - a[0], b[1] - a[1]];
      if (lastDir !== null && (d[0] !== lastDir[0] || d[1] !== lastDir[1])) turns++;
      lastDir = d;
      j++;
    }
    if (j - i + 1 >= MIN_TOKEN) {
      const tok = chars.slice(i, j + 1);
      const length = tok.length;
      let total = 0.0;
      for (let L = 2; L <= length; L++) {
        for (let t = 1; t <= Math.min(turns, L - 1); t++) total += combF(L - 1, t - 1) * KB.keys * KB.avgDeg ** t;
      }
      const shifted = tok.filter((c) => KB.pos.get(c)![2]).length;
      const unshifted = length - shifted;
      if (shifted) {
        if (unshifted === 0) total *= 2.0;
        else {
          let s = 0;
          for (let k = 1; k <= Math.min(shifted, unshifted); k++) s += combF(length, k);
          total *= Math.max(2.0, s);
        }
      }
      out.push({ type: "keyboard", i, j, token: tok.join(""), guessesLog10: Math.log10(total), extra: { turns, shifted } });
      i = j;
    } else {
      i = Math.max(j, i + 1);
    }
  }
  return out;
}

const validDate = (day: number, month: number): boolean =>
  month >= 1 && month <= 12 && day >= 1 && day <= (month === 2 ? 29 : [4, 6, 9, 11].includes(month) ? 30 : 31);
const yearOf = (s: string): number => {
  const v = parseInt(s, 10);
  return s.length === 4 ? v : v >= 50 ? 1900 + v : 2000 + v;
};

function dateMatches(chars: readonly string[]): Pattern[] {
  const n = chars.length;
  const best = new Map<number, { i: number; j: number; g: number; fmt: string; year: number; sep: boolean }>();
  const key = (i: number, j: number): number => i * 100000 + j;
  const slice = (a: number, b: number): string => chars.slice(a, b).join("");
  const digits = (a: number, b: number): boolean => {
    for (let k = a; k < b; k++) if (!isDigit(chars[k]!)) return false;
    return true;
  };
  const offer = (i: number, j: number, fmt: string, year: number, sep: boolean): void => {
    const g = Math.log10(365.0 * Math.max(Math.abs(year - REF_YEAR), 20)) + (sep ? Math.log10(4.0) : 0.0);
    const cur = best.get(key(i, j));
    if (cur === undefined || g < cur.g - 1e-12) best.set(key(i, j), { i, j, g, fmt, year, sep });
  };
  for (let i = 0; i < n; i++) {
    if (!isDigit(chars[i]!)) continue;
    if (i + 4 <= n && digits(i, i + 4)) {
      const y4 = parseInt(slice(i, i + 4), 10);
      if (y4 >= 1900 && y4 <= 2099) {
        const g = Math.log10(Math.max(Math.abs(y4 - REF_YEAR), 20));
        const cur = best.get(key(i, i + 3));
        if (cur === undefined || g < cur.g) best.set(key(i, i + 3), { i, j: i + 3, g, fmt: "year", year: y4, sep: false });
      }
    }
    for (const ln of [6, 8]) {
      if (i + ln <= n && digits(i, i + ln)) {
        const s = slice(i, i + ln);
        const yl = ln === 6 ? 2 : 4;
        for (const fmt of ["dmy", "mdy", "ymd"]) {
          let dS: string, mS: string, yS: string;
          if (fmt === "ymd") {
            yS = s.slice(0, yl); mS = s.slice(yl, yl + 2); dS = s.slice(yl + 2, yl + 4);
          } else if (fmt === "dmy") {
            dS = s.slice(0, 2); mS = s.slice(2, 4); yS = s.slice(4);
          } else {
            dS = s.slice(2, 4); mS = s.slice(0, 2); yS = s.slice(4);
          }
          if (validDate(parseInt(dS, 10), parseInt(mS, 10))) {
            const y = yearOf(yS);
            if (yS.length === 4 && !(y >= 1900 && y <= 2099)) continue;
            offer(i, i + ln - 1, fmt, y, false);
          }
        }
      }
    }
    for (const l1 of [1, 2, 4]) {
      const p = i + l1;
      if (p >= n || !digits(i, p) || !"-/._ ".includes(chars[p]!)) continue;
      const sep = chars[p]!;
      for (const l2 of [1, 2]) {
        const q = p + 1 + l2;
        if (q >= n || !digits(p + 1, q) || chars[q] !== sep) continue;
        for (const l3 of [2, 4]) {
          const e = q + 1 + l3;
          if (e > n || !digits(q + 1, e)) continue;
          const a = slice(i, p), b = slice(p + 1, q), c = slice(q + 1, e);
          if (l1 === 4) {
            if (l3 === 4) continue;
            if (validDate(parseInt(c, 10), parseInt(b, 10)) && parseInt(a, 10) >= 1900 && parseInt(a, 10) <= 2099) {
              offer(i, e - 1, "ymd", parseInt(a, 10), true);
            }
          } else {
            const y = yearOf(c);
            if (l3 === 4 && !(y >= 1900 && y <= 2099)) continue;
            if (validDate(parseInt(a, 10), parseInt(b, 10))) offer(i, e - 1, "dmy", y, true);
            if (validDate(parseInt(b, 10), parseInt(a, 10))) offer(i, e - 1, "mdy", y, true);
          }
        }
      }
    }
  }
  return [...best.values()]
    .sort((x, y) => x.i - y.i || x.j - y.j)
    .map((v) => ({
      type: "date" as const, i: v.i, j: v.j, token: slice(v.i, v.j + 1), guessesLog10: v.g,
      extra: { format: v.fmt, year: v.year, separator: v.sep },
    }));
}

function repeatMatches(chars: readonly string[]): Pattern[] {
  const out: Pattern[] = [];
  const n = chars.length;
  const eq = (a: number, b: number, len: number): boolean => {
    for (let t = 0; t < len; t++) if (chars[a + t] !== chars[b + t]) return false;
    return true;
  };
  for (let i = 0; i < n; i++) {
    for (let u = 1; u <= Math.floor((n - i) / 2); u++) {
      if (!eq(i, i + u, u)) continue;
      let k = 2;
      while (i + (k + 1) * u <= n && eq(i + (k - 1) * u, i + k * u, u)) k++;
      const unit = chars.slice(i, i + u);
      const g = u * Math.log10(cardinality(unit)) + Math.log10(k);
      out.push({ type: "repeat", i, j: i + u * k - 1, token: chars.slice(i, i + u * k).join(""), guessesLog10: g, extra: { unit: unit.join(""), times: k } });
      break;
    }
  }
  return out.filter((p) => p.j - p.i + 1 >= MIN_TOKEN);
}

function sequenceMatches(chars: readonly string[]): Pattern[] {
  const out: Pattern[] = [];
  const n = chars.length;
  let i = 0;
  const ord = (c: string): number => c.codePointAt(0)!;
  while (i < n - 1) {
    if (!isAsciiAlnum(chars[i]!)) {
      i++;
      continue;
    }
    const delta = isAsciiAlnum(chars[i + 1]!) ? ord(chars[i + 1]!) - ord(chars[i]!) : 0;
    if (!(Math.abs(delta) >= 1 && Math.abs(delta) <= 5)) {
      i++;
      continue;
    }
    let j = i + 1;
    while (j + 1 < n && isAsciiAlnum(chars[j + 1]!) && ord(chars[j + 1]!) - ord(chars[j]!) === delta) j++;
    if (j - i + 1 >= MIN_TOKEN) {
      const first = chars[i]!;
      let base = "azAZ019".includes(first) ? 4.0 : isDigit(first) ? 10.0 : 26.0;
      if (delta < 0) base *= 2;
      out.push({ type: "sequence", i, j, token: chars.slice(i, j + 1).join(""), guessesLog10: Math.log10(base * (j - i + 1)), extra: { step: delta } });
    }
    i = j;
  }
  return out;
}

// ---------------------------------------------------------------- quy hoạch động
export function bestCover(n: number, cands: Pattern[], card: number): { total: number; seq: Pattern[] } {
  if (n === 0) return { total: 0, seq: [] };
  const INF = Infinity;
  const bf = Math.log10(card);
  const ends: Pattern[][] = Array.from({ length: n }, () => []);
  for (const p of cands) ends[p.j]!.push(p);
  const W = LMAX + 1;
  const opt = new Float64Array((n + 1) * W).fill(INF);
  const bfv = new Float64Array((n + 1) * W).fill(INF);
  const backPat: (Pattern | null)[] = new Array((n + 1) * W).fill(null);
  const bfNew = new Uint8Array((n + 1) * W); // 1: bruteforce mới bắt đầu ở k−1; 0: kéo dài
  opt[0] = 0.0;
  for (let k = 1; k <= n; k++) {
    for (let l = 1; l <= LMAX; l++) {
      const a = opt[(k - 1) * W + l - 1]! + bf;
      const b = bfv[(k - 1) * W + l]! + bf;
      const id = k * W + l;
      if (a <= b) { bfv[id] = a; bfNew[id] = 1; } else { bfv[id] = b; bfNew[id] = 0; }
      let best = bfv[id]!;
      let pat: Pattern | null = null;
      for (const p of ends[k - 1]!) {
        const v = opt[p.i * W + l - 1]! + p.guessesLog10;
        if (v < best - 1e-12) { best = v; pat = p; }
      }
      opt[id] = best;
      backPat[id] = pat;
    }
  }
  let bestTotal = INF;
  let bestL = 0;
  for (let l = 1; l <= LMAX; l++) {
    const o = opt[n * W + l]!;
    if (o === INF) continue;
    const total = log10Add(log10Factorial(l) + o, PENALTY_LOG10 * (l - 1));
    if (total < bestTotal - 1e-12) { bestTotal = total; bestL = l; }
  }
  const seq: Pattern[] = [];
  let k = n;
  let l = bestL;
  while (k > 0) {
    const pat = backPat[k * W + l];
    if (pat) {
      seq.push(pat);
      k = pat.i;
      l -= 1;
    } else {
      const end = k;
      for (;;) {
        const isNew = bfNew[k * W + l] === 1;
        k -= 1;
        if (isNew) { l -= 1; break; }
      }
      seq.push({ type: "bruteforce", i: k, j: end - 1, token: "", guessesLog10: (end - k) * bf, extra: {} });
    }
  }
  seq.reverse();
  return { total: bestTotal, seq };
}

export function scoreOf(g: number): number {
  for (let s = 0; s < SCORE_BOUNDS.length; s++) if (g < SCORE_BOUNDS[s]!) return s;
  return 4;
}

export function crackTimeText(log10Guesses: number, rate: number): string {
  const logSec = log10Guesses - Math.log10(rate);
  if (logSec < 0) return "dưới 1 giây";
  const units: [number, string][] = [[60, "giây"], [3600, "phút"], [86400, "giờ"], [31 * 86400, "ngày"], [365 * 86400, "tháng"]];
  let prev = 1.0;
  for (const [limit, name] of units) {
    if (logSec < Math.log10(limit)) return `${Math.trunc(10.0 ** logSec / prev)} ${name}`;
    prev = limit;
  }
  const logYears = logSec - Math.log10(365 * 86400.0);
  if (logYears < 2) return `${Math.trunc(10.0 ** logYears)} năm`;
  if (logYears < 6) return "hơn 100 năm";
  return "hàng triệu năm trở lên";
}

export function analyze(password: string, data: AuditData): AuditResult {
  const chars = Array.from(password.normalize("NFC"));
  const n = chars.length;
  const card = cardinality(chars);
  let cands: Pattern[] = [];
  if (n) cands = [...dictionaryMatches(chars, data), ...keyboardMatches(chars), ...dateMatches(chars), ...repeatMatches(chars), ...sequenceMatches(chars)];
  cands = cands.filter((p) => p.j - p.i + 1 >= 3 || p.type === "date");
  cands.sort((a, b) => a.i - b.i || a.j - b.j || (a.type < b.type ? -1 : a.type > b.type ? 1 : 0) || a.guessesLog10 - b.guessesLog10);
  const { total, seq } = bestCover(n, cands, card);
  const types = new Set(seq.map((p) => p.type));
  const warns = new Set<string>();
  for (const p of seq) {
    if (p.type === "dictionary" && p.extra.dictionary === "passwords" && p.j - p.i + 1 === n) {
      warns.add((p.extra.rank as number) <= 100 ? "top100_password" : "common_password");
    }
  }
  for (const t of ["dictionary", "leet", "keyboard", "date", "repeat", "sequence"] as const) if (types.has(t)) warns.add(t);
  if (n < 8) warns.add("short");
  if (n && chars.every(isDigit)) warns.add("digits_only");
  return {
    length: n, cardinality: card, guessesLog10: total, score: n ? scoreOf(total) : 0, patterns: cands, sequence: seq,
    warnings: [...warns].sort(),
    crackTime: { online_1e4: crackTimeText(total, 1e4), offline_1e10: crackTimeText(total, 1e10) },
  };
}
