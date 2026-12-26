/** Service worker: giữ từ điển, mô hình Markov và bộ lọc Bloom; trả kết quả cho popup và content script qua tin nhắn nội bộ. */
import { AnalysisEngine, type Verdict } from "../ui/engine.js";
import { loadAudit, loadBloom, loadMarkov, type Env } from "../ui/data.js";

const env: Env = { url: (p) => chrome.runtime.getURL(`data/${p}`) };
let ready: Promise<AnalysisEngine> | null = null;
let full: Promise<void> | null = null;

// Hai giai đoạn: (1) đủ để chấm ngay lần gõ đầu; (2) nạp bộ lọc Bloom và dựng Aho–Corasick sau đó.
function engine(): Promise<AnalysisEngine> {
  ready ??= (async () => {
    const [data, markov] = await Promise.all([loadAudit(env, true), loadMarkov(env)]);
    return new AnalysisEngine(data, markov);
  })().catch((err) => { ready = null; throw err; });
  return ready;
}

function complete(): Promise<void> {
  full ??= (async () => {
    const e = await engine();
    e.bloom = await loadBloom(env);
    e.data = await loadAudit(env);
  })().catch((err) => { full = null; throw err; });
  return full;
}

export type Msg = { type: "analyze"; password: string; wait?: boolean };
export type Reply = { ok: true; verdict: Verdict; pending: boolean } | { ok: false; error: string };

chrome.runtime.onMessage.addListener((msg: Msg, sender, sendResponse: (r: Reply) => void) => {
  if (sender.id !== chrome.runtime.id || msg?.type !== "analyze" || typeof msg.password !== "string") return false;
  (msg.wait ? complete().then(engine) : engine())
    .then((e) => {
      sendResponse({ ok: true, verdict: e.run(msg.password), pending: e.bloom === null });
      setTimeout(() => void complete(), 0);
    })
    .catch((err) => sendResponse({ ok: false, error: String(err) }));
  return true;
});
setTimeout(() => void complete(), 0);
