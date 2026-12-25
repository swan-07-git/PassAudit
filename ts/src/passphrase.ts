/** Sinh cụm mật khẩu tiếng Việt (F4) và mật khẩu ngẫu nhiên đều theo chính sách; dùng crypto.getRandomValues. */
export function secureRandBelow(n: number): number {
  if (!Number.isInteger(n) || n < 1 || n > 2 ** 32) throw new RangeError("n phải trong 1..2^32");
  const limit = Math.floor(2 ** 32 / n) * n; // loại bỏ phần dư để không chệch
  const buf = new Uint32Array(1);
  for (;;) {
    crypto.getRandomValues(buf);
    if (buf[0]! < limit) return buf[0]! % n;
  }
}

import { stripMarks } from "./audit.js";

export interface PassphraseOptions {
  words?: number;
  sep?: string;
  capitalize?: boolean;
  addDigit?: boolean;
  stripDiacritics?: boolean;
}

const upperFirst = (w: string): string => {
  const cps = Array.from(w);
  return (cps[0] ?? "").toUpperCase() + cps.slice(1).join("");
};

/** Lắp cụm từ từ các chỉ số đã chọn (tất định, dùng để kiểm thử trùng Python). digit/pos chỉ dùng khi addDigit. */
export function assemblePassphrase(wl: readonly string[], indices: number[], o: PassphraseOptions = {}, digit = 0, pos = 0): string {
  let out = indices.map((i) => wl[i]!);
  if (o.stripDiacritics) out = out.map(stripMarks);
  if (o.capitalize) out = out.map(upperFirst);
  if (o.addDigit) out.splice(pos, 0, String(digit));
  return out.join(o.sep ?? "-");
}

export function generatePassphrase(wl: readonly string[], o: PassphraseOptions = {}, rand: (n: number) => number = secureRandBelow): string {
  const n = o.words ?? 5;
  if (!Number.isInteger(n) || n < 1 || n > 32) throw new RangeError("số từ phải trong 1..32");
  const idx = Array.from({ length: n }, () => rand(wl.length));
  const pos = o.addDigit ? rand(n + 1) : 0;
  const digit = o.addDigit ? rand(10) : 0;
  return assemblePassphrase(wl, idx, o, digit, pos);
}

export function passphraseEntropyBits(wl: readonly string[], o: PassphraseOptions = {}): number {
  const n = o.words ?? 5;
  let per = Math.log2(wl.length);
  if (o.stripDiacritics) {
    const c = new Map<string, number>();
    for (const w of wl) c.set(stripMarks(w), (c.get(stripMarks(w)) ?? 0) + 1);
    per = 0;
    for (const v of c.values()) per -= (v / wl.length) * Math.log2(v / wl.length);
  }
  return n * per + (o.addDigit ? Math.log2(10) + Math.log2(n + 1) : 0);
}

// ---------------------------------------------------------------- mật khẩu ngẫu nhiên đều theo chính sách (lấy mẫu loại bỏ)
export const CLASSES = {
  lower: "abcdefghijklmnopqrstuvwxyz",
  upper: "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
  digit: "0123456789",
  symbol: "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~",
} as const;
export type ClassName = keyof typeof CLASSES;

/**
 * Mật khẩu độ dài `length` phân phối đều trên tập {w ∈ Σ^length : w chứa ≥ 1 ký tự mỗi lớp bắt buộc}:
 * chọn đều từ Σ^length rồi loại bỏ nếu thiếu lớp (lấy mẫu loại bỏ ⇒ đều trên tập chấp nhận).
 * Trả về cả số lần thử để giao diện báo xác suất chấp nhận.
 */
export function generatePassword(length: number, classes: ClassName[], required: ClassName[] = classes, rand: (n: number) => number = secureRandBelow): { password: string; tries: number } {
  const sigma = [...new Set(classes.flatMap((c) => [...CLASSES[c]]))];
  if (!sigma.length || required.length > length) throw new RangeError("tham số không hợp lệ");
  for (let tries = 1; tries <= 100000; tries++) {
    const chars = Array.from({ length }, () => sigma[rand(sigma.length)]!);
    if (required.every((c) => chars.some((ch) => CLASSES[c].includes(ch)))) return { password: chars.join(""), tries };
  }
  throw new Error("không tìm được mẫu thoả chính sách (xác suất chấp nhận quá nhỏ)");
}
