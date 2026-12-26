import { h } from "../ui/dom.js";
import { renderVerdict, type Verdict } from "../ui/analysis.js";
import type { Reply } from "./background.js";

const root = document.getElementById("app")!;
const input = h("input", { id: "pw", type: "password", autocomplete: "off", spellcheck: "false", placeholder: "Gõ hoặc dán mật khẩu" }) as HTMLInputElement;
const show = h("button", { type: "button", class: "ghost", onclick: () => { const on = input.type === "password"; input.type = on ? "text" : "password"; show.textContent = on ? "Ẩn" : "Hiện"; } }, "Hiện");
const out = h("div", { "aria-live": "polite" });
root.append(h("h1", null, "PassAudit"), h("p", { class: "hint" }, "Kiểm tra cục bộ — mật khẩu không rời khỏi trình duyệt."), h("div", { class: "pw-row" }, input, show), out);
let seq = 0;
async function run(): Promise<void> {
  const my = ++seq;
  const pw = input.value;
  const reply = (await chrome.runtime.sendMessage({ type: "analyze", password: pw })) as Reply | undefined;
  if (my !== seq) return;
  if (!reply || !reply.ok) { out.replaceChildren(h("div", { class: "alert" }, reply && !reply.ok ? reply.error : "Đang nạp dữ liệu… thử lại sau giây lát.")); return; }
  renderVerdict(out, reply.verdict as Verdict, pw.length > 0, reply.pending ? "loading" : "on");
  if (reply.pending && pw) {
    const next = (await chrome.runtime.sendMessage({ type: "analyze", password: pw, wait: true })) as Reply | undefined;
    if (my === seq && next?.ok) renderVerdict(out, next.verdict as Verdict, true, "on");
  }
}
input.addEventListener("input", () => { void run(); });
void run();
input.focus();
