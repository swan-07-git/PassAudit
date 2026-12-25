// Kiểm thử TS trùng khít Python trên các fixture (tests/fixtures/*.json). Chạy: npm test
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import {
  murmur3_32, Bloom, buildAuditData, parseWordList, analyze, MarkovEstimator, assemblePassphrase, passphraseEntropyBits,
  generatePassphrase, generatePassword, patternsByLength, totalPatterns, isValidPattern, CLASSES, secureRandBelow, AhoCorasick, type RankTable,
} from "../src/index.js";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const fx = (n: string): any => JSON.parse(readFileSync(join(root, "tests/fixtures", n), "utf8"));
const data = (n: string): string => readFileSync(join(root, "passaudit/web/data", n), "utf8");
const hex = (h: string): Uint8Array => Uint8Array.from(h.match(/../g) ?? [], (b) => parseInt(b, 16));
const buf = (n: string): ArrayBuffer => { const b = readFileSync(join(root, "passaudit/web/data", n)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer; };

test("murmur3_x86_32 trùng vector Python", () => {
  const v = fx("murmur3_vectors.json");
  assert.ok(v.length >= 20);
  for (const c of v) assert.equal(murmur3_32(hex(c.key_hex), c.seed), c.hash, JSON.stringify(c));
});

test("Bloom nhỏ: không âm tính giả, mọi truy vấn trùng Python", () => {
  const cases = fx("bloom_cases.json");
  const b = readFileSync(join(root, "tests/fixtures/bloom_tiny.bin"));
  const bloom = Bloom.fromBuffer(new Uint8Array(b));
  assert.equal(bloom.m, cases.m); assert.equal(bloom.k, cases.k); assert.equal(bloom.n, cases.n);
  for (const q of cases.queries) assert.equal(bloom.hasBytes(hex(q.key_hex)), q.present);
});

test("Bloom thật (n = 10^7, ≤ 20 MB)", () => {
  const raw = readFileSync(join(root, "passaudit/web/data/bloom.bin"));
  assert.ok(raw.length <= 20_000_000);
  const bloom = Bloom.fromBuffer(new Uint8Array(raw));
  assert.equal(bloom.n, 10_000_000);
  for (const pw of ["123456", "password", "iloveyou", "qwerty", "letmein"]) assert.ok(bloom.has(pw), pw);
  let fp = 0;
  const N = 20000;
  for (let i = 0; i < N; i++) if (bloom.has(`zQ#${i}-xK9!vLm2$${i * 7919}`)) fp++;
  assert.ok(fp / N < 0.002, `FPR đo được ${fp / N}`);
  assert.ok(Math.abs(bloom.fillRatio() - 0.497) < 0.01);
});

test("Aho–Corasick: chồng lấn, lồng nhau, gập hoa/thường", () => {
  const ac = new AhoCorasick(["he", "she", "his", "hers"]);
  const m = ac.findAll([..."ushers"]).map((x) => [x.start, x.endExclusive, x.pattern]).sort();
  assert.deepEqual(m, [[1, 4, "she"], [2, 4, "he"], [2, 6, "hers"]]);
  const ci = new AhoCorasick(["Aba"], true);
  assert.equal(ci.findAll([..."xABAba"]).length, 2);
});

test("audit: 401 ca trùng Python (điểm, log10, đường phủ, cảnh báo)", () => {
  const d = buildAuditData(parseWordList(data("common_passwords.txt")), parseWordList(data("english_words.txt")), parseWordList(data("vi_syllables.txt")));
  const cases = fx("audit_cases.json");
  assert.ok(cases.length >= 300);
  let bad = 0;
  for (const c of cases) {
    const r = analyze(c.password, d);
    const seq = r.sequence.map((p) => [p.type, p.i, p.j]);
    const ok = r.score === c.score && Math.abs(r.guessesLog10 - c.guesses_log10) <= 1.5e-3 && JSON.stringify(seq) === JSON.stringify(c.sequence) && JSON.stringify(r.warnings) === JSON.stringify(c.warnings);
    if (!ok) { bad++; if (bad < 6) console.log("KHÁC", JSON.stringify(c.password), r.score, r.guessesLog10, JSON.stringify(seq), "≠", c.score, c.guesses_log10, JSON.stringify(c.sequence)); }
  }
  assert.equal(bad, 0);
});

test("audit: mật khẩu 200 ký tự chạy < 1 s và không ném lỗi với Unicode lạ", () => {
  const d = buildAuditData(parseWordList(data("common_passwords.txt")), parseWordList(data("english_words.txt")), parseWordList(data("vi_syllables.txt")));
  const t = performance.now();
  const r = analyze("a1B!".repeat(50), d);
  assert.ok(performance.now() - t < 1000 && r.length === 200);
  for (const s of ["", "😀😀😀😀", "e\u0301e\u0301e\u0301", "ǅǅǅ", "\u0130stanbul", "密码123456"]) assert.ok(analyze(s, d).score >= 0);
});

test("Markov: chi phí nguyên và log10 số đoán trùng Python", () => {
  const table = JSON.parse(data("markov_rank_table.json")) as RankTable;
  const est = MarkovEstimator.fromBuffers(buf("markov_model.bin"), table);
  const cases = fx("markov_cases.json");
  assert.ok(cases.length >= 200);
  for (const c of cases) {
    assert.equal(est.cost(c.password), c.cost, JSON.stringify(c.password));
    assert.ok(Math.abs(est.guessesLog10(c.password) - c.guesses_log10) <= 1e-5, JSON.stringify(c.password));
  }
  assert.ok(est.guessesLog10("password") < est.guessesLog10("xK#9vLm2$qZ!"));
});

test("cụm từ: lắp ráp trùng Python, entropy, độ đều", () => {
  const wl = parseWordList(data("vi_wordlist.txt"));
  assert.equal(wl.length, 4096);
  for (const c of fx("passphrase_cases.json").cases) assert.equal(assemblePassphrase(wl, c.indices), c.phrase);
  assert.equal(passphraseEntropyBits(wl, { words: 5 }), 60);
  assert.ok(passphraseEntropyBits(wl, { words: 5, stripDiacritics: true }) < 50);
  assert.ok(Math.abs(passphraseEntropyBits(wl, { words: 4, addDigit: true }) - (48 + Math.log2(10) + Math.log2(5))) < 1e-9);
  const p = generatePassphrase(wl, { words: 6, capitalize: true, addDigit: true });
  assert.equal(p.split("-").length, 7);
  // χ² thô: 4096 ô, 80 000 mẫu — thống kê phải gần 4095 (± 6σ)
  const counts = new Uint32Array(4096);
  const N = 80000;
  for (let i = 0; i < N; i++) counts[secureRandBelow(4096)]!++;
  const e = N / 4096;
  let chi = 0;
  for (const c of counts) chi += (c - e) ** 2 / e;
  assert.ok(Math.abs(chi - 4095) < 6 * Math.sqrt(2 * 4095), `chi2=${chi}`);
});

test("mật khẩu theo chính sách: luôn thoả các lớp bắt buộc", () => {
  for (let i = 0; i < 200; i++) {
    const { password } = generatePassword(10, ["lower", "upper", "digit", "symbol"]);
    assert.equal(password.length, 10);
    for (const c of ["lower", "upper", "digit", "symbol"] as const) assert.ok([...password].some((ch) => CLASSES[c].includes(ch)));
  }
  assert.throws(() => generatePassword(2, ["lower", "upper", "digit"]));
});

test("mẫu mở khóa: 389 112 và bảng theo độ dài trùng Python", () => {
  const f = fx("patterns_cases.json");
  const by = patternsByLength(9);
  for (const [l, n] of Object.entries(f.by_length)) assert.equal(by[Number(l)], n);
  assert.equal(totalPatterns(4, 9), 389112);
  assert.equal(totalPatterns(4, 9), f.total_4_9);
  for (const c of f.cases) assert.equal(isValidPattern(c.points), c.valid, JSON.stringify(c.points));
});
