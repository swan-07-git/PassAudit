/**
 * Service worker: chấm mật khẩu cho popup và content script qua tin nhắn nội bộ.
 * Chrome tắt service worker khi nhàn rỗi, nên khởi động phải nhẹ: ô-tô-mát dựng sẵn, Bloom đọc theo đoạn.
 */
import { AnalysisEngine, type Verdict } from "../ui/engine.js";
import { loadMarkov, type Env } from "../ui/data.js";
import { decodeAuditData } from "../compiled.js";
import { RangeBloom } from "../range_bloom.js";

const env: Env = { url: (p) => chrome.runtime.getURL(`data/${p}`) };
let ready: Promise<{ engine: AnalysisEngine; bloom: RangeBloom }> | null = null;

function load(): Promise<{ engine: AnalysisEngine; bloom: RangeBloom }> {
  ready ??= (async () => {
    const [dict, markov, bloom] = await Promise.all([
      fetch(env.url("audit_dict.bin")).then((r) => r.arrayBuffer()),
      loadMarkov(env),
      RangeBloom.open(env.url("bloom.bin")),
    ]);
    const engine = new AnalysisEngine(decodeAuditData(dict), markov);
    engine.bloom = bloom;
    return { engine, bloom };
  })().catch((err) => { ready = null; throw err; });
  return ready;
}

async function analyzeMessage(password: string): Promise<Verdict> {
  const { engine, bloom } = await load();
  await bloom.prepare(AnalysisEngine.clip(password));
  return engine.run(password);
}

export type Msg = { type: "analyze"; password: string };
export type Reply = { ok: true; verdict: Verdict } | { ok: false; error: string };

chrome.runtime.onMessage.addListener((msg: Msg, sender, sendResponse: (r: Reply) => void) => {
  if (sender.id !== chrome.runtime.id || msg?.type !== "analyze" || typeof msg.password !== "string") return false;
  analyzeMessage(msg.password).then((verdict) => sendResponse({ ok: true, verdict })).catch((err) => sendResponse({ ok: false, error: String(err) }));
  return true;
});
void load();
