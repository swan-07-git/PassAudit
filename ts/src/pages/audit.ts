import { mountNav } from "../ui/nav.js";
import { h } from "../ui/dom.js";
import { loadAudit, loadBloom, loadMarkov, loadWordlist, webEnv } from "../ui/data.js";
import { AnalysisEngine, renderVerdict } from "../ui/analysis.js";
import { vnCheck } from "../vn.js";
import { generatePassphrase } from "../passphrase.js";

mountNav("audit");
const app = document.getElementById("app")!;
const input = h("input", { id: "pw", type: "password", autocomplete: "off", autocapitalize: "off", spellcheck: "false", "aria-describedby": "pw-help", placeholder: "Gõ hoặc dán mật khẩu cần kiểm tra" }) as HTMLInputElement;
const show = h("button", { type: "button", class: "ghost", "aria-pressed": "false", onclick: () => {
  const on = input.type === "password";
  input.type = on ? "text" : "password";
  show.textContent = on ? "Ẩn" : "Hiện";
  show.setAttribute("aria-pressed", String(on));
} }, "Hiện");
const result = h("div", { id: "result", "aria-live": "polite" });
const netBadge = h("span", { class: "badge net" }, "Yêu cầu mạng khi gõ: 0");
const bloomBtn = h("button", { type: "button", class: "primary" }, "Bật kiểm tra rò rỉ (tải 20 MB một lần)");
const bloomMsg = h("span", { class: "hint" }, "");
let engine: AnalysisEngine | null = null;
let bloomState: "off" | "loading" | "on" = "off";

app.append(
  h("section", { class: "hero-s" }, h("h1", null, "Kiểm tra mật khẩu ", h("span", null, "hoàn toàn trên máy bạn")),
    h("p", { class: "lede" }, "Phát hiện từ điển, thay ký tự kiểu a→@, dãy phím, ngày tháng, lặp/dãy; ước lượng số lần đoán bằng quy hoạch động (F3) và mô hình Markov + Monte Carlo (F5); tra 10 triệu mật khẩu đã lộ bằng bộ lọc Bloom (F6). Mật khẩu không rời khỏi trình duyệt.")),
  h("section", { class: "card" },
    h("label", { for: "pw", class: "lbl" }, "Mật khẩu"),
    h("div", { class: "pw-row" }, input, show),
    h("p", { id: "pw-help", class: "hint" }, "Không có yêu cầu mạng nào chứa mật khẩu. Bộ đếm bên dưới đo trực tiếp số yêu cầu tài nguyên kể từ lúc bạn bắt đầu gõ.", " ", netBadge),
    h("div", { class: "inline" }, bloomBtn, bloomMsg)),
  h("section", { class: "card", id: "out" }, result),
);

let words: string[] = [];
loadWordlist(webEnv).then((w) => { words = w; }).catch(() => {});
const TIPS: Record<string, string> = {
  dictionary: "Có từ hoặc mật khẩu phổ biến.", leet: "Thay a→@, o→0 hầu như không giúp ích.", keyboard: "Có dãy phím liền nhau.",
  date: "Có ngày tháng hoặc năm.", repeat: "Có đoạn lặp lại.", sequence: "Có dãy liên tiếp như 123, abc.",
};
function advice(score: number, leaked: boolean, vn: string[], types: string[]): HTMLElement {
  const tips = [
    leaked ? "Mật khẩu đã bị lộ, hãy bỏ hẳn." : "",
    vn.length ? `Dựa trên ${vn.join(", ")}: người quen có thể đoán ra.` : "",
    ...[...new Set(types)].map((t) => TIPS[t] ?? ""),
    input.value.length < 15 ? "Nên dài từ 15 ký tự trở lên." : "",
  ].filter(Boolean);
  const out = h("code", null, "");
  const make = h("button", { type: "button", class: "ghost", onclick: () => { if (words.length) out.textContent = generatePassphrase(words, { words: 5 }); } }, "Gợi ý cụm mật khẩu mới");
  if (!tips.length && score >= 4) return h("p", { class: "hint" }, "Chưa phát hiện điểm yếu rõ ràng. Đừng dùng lại mật khẩu này ở nơi khác.");
  return h("div", { class: "alert" }, h("strong", null, "Cách cải thiện"), h("ul", null, ...tips.map((t) => h("li", null, t))), make, " ", out);
}

let baseline = -1;
const reqCount = (): number => performance.getEntriesByType("resource").length;
function refresh(): void {
  if (!engine) return;
  if (baseline < 0 && input.value) baseline = reqCount();
  const v = engine.run(input.value);
  const vn = vnCheck(input.value);
  v.score = Math.min(v.score, vn.cap);
  renderVerdict(result, v, input.value.length > 0, bloomState);
  if (input.value) result.prepend(advice(v.score, v.leaked === true, vn.kinds, v.result.sequence.map((p) => p.type)));
  if (baseline >= 0) netBadge.textContent = `Yêu cầu mạng từ lúc bắt đầu gõ: ${Math.max(0, reqCount() - baseline - (bloomState === "loading" ? 1 : 0))}`;
}
input.addEventListener("input", refresh);

result.append(h("p", { class: "hint empty" }, "Đang nạp từ điển và mô hình (≈ 2 MB)…"));
Promise.all([loadAudit(webEnv), loadMarkov(webEnv)]).then(([data, markov]) => {
  engine = new AnalysisEngine(data, markov);
  refresh();
}).catch((e) => { result.replaceChildren(h("div", { class: "alert" }, `Không nạp được dữ liệu: ${String(e)}`)); });

bloomBtn.addEventListener("click", async () => {
  bloomBtn.disabled = true;
  bloomState = "loading";
  try {
    const b = await loadBloom(webEnv, (f) => { bloomMsg.textContent = `Đang tải… ${(f * 100).toFixed(0)}%`; });
    if (engine) engine.bloom = b;
    bloomState = "on";
    bloomMsg.textContent = `Đã tải: n = ${b.n.toLocaleString("vi-VN")} mật khẩu, k = ${b.k}, xác suất dương tính giả ≈ ${(b.fprFromFill() * 100).toFixed(3)}%.`;
    baseline = input.value ? reqCount() : -1;
  } catch (e) {
    bloomState = "off";
    bloomBtn.disabled = false;
    bloomMsg.textContent = `Lỗi: ${String(e)}`;
  }
  refresh();
});
