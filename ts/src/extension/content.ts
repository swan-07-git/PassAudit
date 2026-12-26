/**
 * Content script: khi người dùng gõ vào ô mật khẩu, gửi giá trị cho service worker CỦA CHÍNH TIỆN ÍCH (tin nhắn nội bộ trình duyệt,
 * không qua mạng) và hiện một huy hiệu nhỏ. Không đọc ô khác, không lưu, không gọi fetch/XHR/WebSocket.
 */
import type { Reply } from "./background.js";

const LABEL = ["Rất yếu", "Yếu", "Trung bình", "Khá", "Mạnh"];
const COLOR = ["#dc2626", "#ea580c", "#ca8a04", "#65a30d", "#15803d"];
let host: HTMLElement | null = null;
let shadow: ShadowRoot | null = null;
let hideTimer = 0;
let seq = 0;

function ensureBadge(): ShadowRoot {
  if (host && shadow) return shadow;
  host = document.createElement("div");
  host.style.cssText = "all:initial;position:fixed;z-index:2147483647;pointer-events:none;";
  shadow = host.attachShadow({ mode: "closed" });
  const st = document.createElement("style");
  st.textContent = ".b{font:12px/1.35 system-ui,sans-serif;background:#111827;color:#f9fafb;border-radius:8px;padding:6px 9px;box-shadow:0 4px 14px #0006;max-width:260px}.m{display:flex;gap:3px;margin-bottom:4px}.m i{width:22px;height:5px;border-radius:3px;background:#4b5563}.s{font-weight:700}.w{opacity:.85;margin-top:2px}";
  shadow.append(st);
  document.documentElement.append(host);
  return shadow;
}

function place(input: HTMLElement): void {
  if (!host) return;
  const r = input.getBoundingClientRect();
  host.style.left = `${Math.max(4, Math.min(r.left, innerWidth - 270))}px`;
  host.style.top = `${r.bottom + 4 > innerHeight - 70 ? Math.max(4, r.top - 70) : r.bottom + 4}px`;
}

function render(input: HTMLElement, v: { score: number; leaked: boolean | null; finalLog10: number; warn?: string }): void {
  const sh = ensureBadge();
  sh.querySelector(".b")?.remove();
  const box = document.createElement("div");
  box.className = "b";
  const m = document.createElement("div");
  m.className = "m";
  for (let i = 0; i < 5; i++) { const x = document.createElement("i"); if (i <= v.score) x.style.background = COLOR[v.score]!; m.append(x); }
  const s = document.createElement("div");
  s.className = "s";
  s.textContent = `PassAudit: ${LABEL[v.score]} (~10^${v.finalLog10.toFixed(1)} lần đoán)`;
  box.append(m, s);
  if (v.leaked) { const w = document.createElement("div"); w.className = "w"; w.textContent = "⚠ Có trong danh sách mật khẩu đã lộ."; box.append(w); }
  else if (v.warn) { const w = document.createElement("div"); w.className = "w"; w.textContent = v.warn; box.append(w); }
  sh.append(box);
  place(input);
}

async function onInput(e: Event, wait = false): Promise<void> {
  const t = e.target;
  if (!(t instanceof HTMLInputElement) || t.type !== "password") return;
  const my = ++seq;
  clearTimeout(hideTimer);
  if (!t.value) { host?.remove(); host = shadow = null; return; }
  try {
    const reply = (await chrome.runtime.sendMessage({ type: "analyze", password: t.value, wait })) as Reply | undefined;
    if (my !== seq || !reply || !reply.ok) return;
    const v = reply.verdict;
    const first = v.result.warnings.find((w) => ["top100_password", "common_password", "dictionary", "leet", "keyboard", "date", "short"].includes(w));
    const WARN: Record<string, string> = { top100_password: "Nằm trong 100 mật khẩu phổ biến nhất.", common_password: "Là mật khẩu phổ biến.", dictionary: "Chứa từ trong từ điển.", leet: "Thay ký tự kiểu a→@ rất dễ đoán.", keyboard: "Có dãy phím liền kề.", date: "Chứa ngày tháng.", short: "Quá ngắn." };
    render(t, { score: v.score, leaked: v.leaked, finalLog10: v.finalLog10, ...(first ? { warn: WARN[first]! } : {}) });
    hideTimer = window.setTimeout(() => { host?.remove(); host = shadow = null; }, 6000);
    if (reply.pending && !wait) void onInput(e, true);
  } catch { /* tiện ích bị tải lại: bỏ qua */ }
}
// Người dùng vừa chọn ô mật khẩu: đánh thức service worker (mật khẩu rỗng) để dữ liệu nạp xong trước lần gõ đầu.
document.addEventListener("focusin", (e) => {
  const t = e.target;
  if (t instanceof HTMLInputElement && t.type === "password") void chrome.runtime.sendMessage({ type: "analyze", password: "" }).catch(() => {});
}, true);
document.addEventListener("input", (e) => { void onInput(e); }, true);
document.addEventListener("blur", () => { hideTimer = window.setTimeout(() => { host?.remove(); host = shadow = null; }, 800); }, true);
