import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { analyze, buildAuditData, parseWordList } from "../src/audit.js";

test("lần chấm nhanh cho đúng kết quả như Aho–Corasick", () => {
  const load = (n: string) => parseWordList(readFileSync(`../passaudit/web/data/${n}`, "utf8"));
  const [a, b, c] = [load("common_passwords.txt"), load("english_words.txt"), load("vi_syllables.txt")];
  const full = buildAuditData(a, b, c), fast = buildAuditData(a, b, c, true);
  const samples = ["P@ssw0rd2026", "Nguyen@1995", "matkhau123456789", "correct horse battery", "x".repeat(64), "Phượng!yêu99"];
  for (let i = 0; i < 300; i++) samples.push(a[i * 7]! + b[i * 11]!);
  for (const s of samples) assert.deepEqual(analyze(s, fast), analyze(s, full), s);
});
