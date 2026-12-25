import { mountNav } from "../ui/nav.js";
import { h } from "../ui/dom.js";
import { loadAudit, loadBloom, loadMarkov, webEnv } from "../ui/data.js";
import { AnalysisEngine, renderVerdict } from "../ui/analysis.js";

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

let baseline = -1;
const reqCount = (): number => performance.getEntriesByType("resource").length;
function refresh(): void {
  if (!engine) return;
  if (baseline < 0 && input.value) baseline = reqCount();
  renderVerdict(result, engine.run(input.value), input.value.length > 0, bloomState);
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
