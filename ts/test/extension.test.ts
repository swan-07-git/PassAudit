// Đường tải nhanh của tiện ích phải cho đúng kết quả như đường tải đầy đủ. Chạy: npm test
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { Bloom, buildAuditData, parseWordList, analyze } from "../src/index.js";
import { decodeAuditData } from "../src/compiled.js";
import { RangeBloom } from "../src/range_bloom.js";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const path = (n: string): string => join(root, "passaudit/web/data", n);
const words = (n: string): string[] => parseWordList(readFileSync(path(n), "utf8"));
const buf = (n: string): ArrayBuffer => { const b = readFileSync(path(n)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer; };

test("ô-tô-mát dựng sẵn khớp và chấm y hệt ô-tô-mát dựng tại chỗ", () => {
  const lists = ["common_passwords.txt", "english_words.txt", "vi_syllables.txt"].map(words);
  const built = buildAuditData(lists[0]!, lists[1]!, lists[2]!);
  const loaded = decodeAuditData(buf("audit_dict.bin"));
  assert.deepEqual(loaded.dictionaries.map((d) => d.name), built.dictionaries.map((d) => d.name));
  const cases = (JSON.parse(readFileSync(join(root, "tests/fixtures/audit_cases.json"), "utf8")) as { password: string }[]).map((c) => c.password);
  // thêm mọi từ thứ 7 của cả ba danh sách, ghép đôi và viết hoa / thay ký tự
  const all = lists.flat().filter((_, i) => i % 7 === 0);
  all.forEach((w, i) => cases.push(w, w.toUpperCase(), `${w}${all[(i * 31) % all.length]}1!`, w.replace(/a/g, "@").replace(/o/g, "0")));
  assert.ok(cases.length > 10000, String(cases.length));
  for (const pw of cases) {
    const chars = Array.from(pw.normalize("NFC"));
    for (let d = 0; d < built.dictionaries.length; d++) assert.deepEqual(loaded.dictionaries[d]!.ac.findAll(chars), built.dictionaries[d]!.ac.findAll(chars), pw);
    assert.deepEqual(analyze(pw, loaded), analyze(pw, built), pw);
  }
});

const raw = new Uint8Array(buf("bloom.bin"));
/** fetch giả: honor = false mô phỏng trình duyệt bỏ qua tiêu đề Range và trả cả tệp. */
const fakeFetch = (honor: boolean, log: number[]) => async (_url: string, init?: RequestInit): Promise<Response> => {
  const m = /bytes=(\d+)-(\d+)/.exec((init?.headers as Record<string, string>)["Range"]!)!;
  const part = honor ? raw.slice(Number(m[1]), Number(m[2]) + 1) : raw.slice();
  log.push(part.length);
  return new Response(part);
};

for (const honor of [true, false]) {
  test(`RangeBloom trả lời như Bloom đầy đủ (${honor ? "đọc theo đoạn" : "Range bị bỏ qua"})`, async () => {
    const full = Bloom.fromBuffer(raw);
    const log: number[] = [];
    const lazy = await RangeBloom.open("chrome-extension://x/data/bloom.bin", fakeFetch(honor, log));
    const keys = [...words("common_passwords.txt").slice(0, 500), "mật khẩu", "😀😀", ""];
    for (let i = 0; i < 1500; i++) keys.push(`zQ#${i}-xK9!vLm2$${i * 7919}`);
    for (const k of keys) {
      await lazy.prepare(k);
      assert.equal(lazy.has(k), full.has(k), k);
    }
    if (honor) assert.ok(Math.max(...log) === 32, "không lần nào đọc quá 32 byte");
    else assert.equal(log.length, 1);
  });
}

test("RangeBloom từ chối tệp trên máy chủ web (vị trí đọc làm lộ thông tin mật khẩu)", async () => {
  for (const url of ["http://localhost/data/bloom.bin", "https://example.com/bloom.bin", "/data/bloom.bin"]) {
    await assert.rejects(RangeBloom.open(url, fakeFetch(true, [])), /chỉ dùng cho tệp trong gói/);
  }
});
