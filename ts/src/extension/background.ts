/** Service worker: giữ từ điển, mô hình Markov và bộ lọc Bloom; trả kết quả cho popup và content script qua tin nhắn nội bộ. */
import { AnalysisEngine, type Verdict } from "../ui/engine.js";
import { loadAudit, loadBloom, loadMarkov, type Env } from "../ui/data.js";

const env: Env = { url: (p) => chrome.runtime.getURL(`data/${p}`) };
let ready: Promise<AnalysisEngine> | null = null;

function engine(): Promise<AnalysisEngine> {
  ready ??= (async () => {
    const [data, markov] = await Promise.all([loadAudit(env), loadMarkov(env)]);
    const e = new AnalysisEngine(data, markov);
    e.bloom = await loadBloom(env);
    return e;
  })().catch((err) => { ready = null; throw err; });
  return ready;
}

export type Msg = { type: "analyze"; password: string };
export type Reply = { ok: true; verdict: Verdict } | { ok: false; error: string };

chrome.runtime.onMessage.addListener((msg: Msg, sender, sendResponse: (r: Reply) => void) => {
  if (sender.id !== chrome.runtime.id || msg?.type !== "analyze" || typeof msg.password !== "string") return false;
  engine().then((e) => sendResponse({ ok: true, verdict: e.run(msg.password) })).catch((err) => sendResponse({ ok: false, error: String(err) }));
  return true;
});
void engine();
