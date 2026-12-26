/** Nạp dữ liệu cục bộ (từ điển, mô hình Markov, Bloom). Chỉ GET các tệp tĩnh — không bao giờ gửi mật khẩu. */
import { Bloom } from "../bloom.js";
import { buildAuditData, parseWordList, type AuditData } from "../audit.js";
import { MarkovEstimator, type RankTable } from "../markov.js";

export interface Env {
  url(path: string): string;
}
export const webEnv: Env = { url: (p) => `/data/${p}` };

async function getText(env: Env, name: string): Promise<string> {
  const r = await fetch(env.url(name));
  if (!r.ok) throw new Error(`${name}: HTTP ${r.status}`);
  return r.text();
}
export async function loadWordlist(env: Env): Promise<string[]> {
  return parseWordList(await getText(env, "vi_wordlist.txt"));
}
export async function loadAudit(env: Env, fast = false): Promise<AuditData> {
  const [a, b, c] = await Promise.all(["common_passwords.txt", "english_words.txt", "vi_syllables.txt"].map((n) => getText(env, n)));
  return buildAuditData(parseWordList(a!), parseWordList(b!), parseWordList(c!), fast);
}
export async function loadMarkov(env: Env): Promise<MarkovEstimator> {
  const [table, bin] = await Promise.all([
    fetch(env.url("markov_rank_table.json")).then((r) => r.json() as Promise<RankTable>),
    fetch(env.url("markov_model.bin")).then((r) => r.arrayBuffer()),
  ]);
  return MarkovEstimator.fromBuffers(bin, table);
}
export async function loadBloom(env: Env, onProgress?: (frac: number) => void): Promise<Bloom> {
  const r = await fetch(env.url("bloom.bin"));
  if (!r.ok || !r.body) throw new Error(`bloom.bin: HTTP ${r.status}`);
  const total = Number(r.headers.get("content-length") ?? 0);
  const reader = r.body.getReader();
  const chunks: Uint8Array[] = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    got += value.length;
    if (total && onProgress) onProgress(got / total);
  }
  const all = new Uint8Array(got);
  let o = 0;
  for (const c of chunks) { all.set(c, o); o += c.length; }
  return Bloom.fromBuffer(all);
}
