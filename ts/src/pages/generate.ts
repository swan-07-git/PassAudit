import { mountNav } from "../ui/nav.js";
import { clear, fmtBig, fmtBits, h } from "../ui/dom.js";
import { loadAudit, loadWordlist, webEnv } from "../ui/data.js";
import { CLASSES, generatePassphrase, generatePassword, passphraseEntropyBits, type ClassName } from "../passphrase.js";
import { crackTimeText, type AuditData } from "../audit.js";
import { countRequired, log2Big } from "../ui/ie.js";

mountNav("generate");
const app = document.getElementById("app")!;
let words: string[] = [];
let auditData: AuditData | null = null;

function copyBtn(get: () => string): HTMLButtonElement {
  const b = h("button", { type: "button", class: "ghost", onclick: async () => {
    try { await navigator.clipboard.writeText(get()); b.textContent = "Đã chép ✓"; setTimeout(() => (b.textContent = "Chép"), 1500); } catch { b.textContent = "Không chép được"; }
  } }, "Chép");
  return b;
}
const field = (label: string, ctl: HTMLElement, id: string): HTMLElement => h("div", { class: "field" }, h("label", { for: id }, label), ctl);

// ------------------------------------------------------------ cụm từ tiếng Việt
function passphraseCard(): HTMLElement {
  const n = h("input", { id: "pp-n", type: "number", min: 3, max: 12, value: 5 }) as HTMLInputElement;
  const sep = h("select", { id: "pp-sep" }, ...[["-", "gạch nối (-)"], [" ", "dấu cách"], [".", "dấu chấm (.)"], ["_", "gạch dưới (_)"]].map(([v, t]) => h("option", { value: v }, t))) as HTMLSelectElement;
  const cap = h("input", { id: "pp-cap", type: "checkbox" }) as HTMLInputElement;
  const dig = h("input", { id: "pp-dig", type: "checkbox" }) as HTMLInputElement;
  const strip = h("input", { id: "pp-strip", type: "checkbox" }) as HTMLInputElement;
  const out = h("output", { class: "gen-out", "aria-live": "polite" }, "…");
  const info = h("div", { class: "kv-wrap" });
  const run = (): void => {
    if (!words.length) return;
    const opts = { words: Math.min(12, Math.max(1, Number(n.value) || 5)), sep: sep.value, capitalize: cap.checked, addDigit: dig.checked, stripDiacritics: strip.checked };
    const p = generatePassphrase(words, opts);
    out.textContent = p;
    const bits = passphraseEntropyBits(words, opts);
    const log10 = (bits * Math.LN2) / Math.LN10;
    clear(info);
    info.append(h("dl", { class: "kv" },
      h("dt", null, "Entropy"), h("dd", null, `${bits.toFixed(1).replace(".", ",")} bit`),
      h("dt", null, "Số khả năng"), h("dd", null, `≈ 10^${log10.toFixed(1).replace(".", ",")}`),
      h("dt", null, "Dò vét cạn ở 10¹⁰ lần/giây (trung bình)"), h("dd", null, crackTimeText(log10 + Math.log10(0.5), 1e10)),
      ));
    if (opts.stripDiacritics) info.append(h("p", { class: "hint" }, "Bỏ dấu làm nhiều âm tiết trùng dạng không dấu nên entropy thực thấp hơn n×12 bit — con số trên đã tính đúng (entropy Shannon của phân phối không dấu)."));
  };
  for (const c of [n, sep, cap, dig, strip]) c.addEventListener("input", run);
  const btn = h("button", { type: "button", class: "primary", onclick: run }, "Sinh cụm mới");
  queueMicrotask(() => { run(); });
  return h("section", { class: "card" },
    h("h2", null, "Cụm mật khẩu tiếng Việt ", h("span", { class: "badge" }, "F4")),
    h("p", { class: "hint" }, "Chọn đều n âm tiết từ danh sách 4096 = 2¹² âm tiết (chọn từ Viet74K/Viet11K), dùng bộ sinh ngẫu nhiên mật mã của trình duyệt (crypto.getRandomValues, loại bỏ phần dư nên không chệch). Mỗi âm tiết đóng góp đúng 12 bit."),
    h("div", { class: "grid3" }, field("Số âm tiết", n, "pp-n"), field("Dấu ngăn", sep, "pp-sep"),
      h("div", { class: "checks" },
        h("label", null, cap, " Viết hoa chữ đầu"), h("label", null, dig, " Thêm một chữ số"), h("label", null, strip, " Bỏ dấu (dễ gõ)"))),
    h("div", { class: "row-gen" }, out, copyBtn(() => out.textContent ?? ""), btn), info);
}

// ------------------------------------------------------------ mật khẩu theo chính sách
function passwordCard(): HTMLElement {
  const len = h("input", { id: "pw-len", type: "range", min: 8, max: 64, value: 16 }) as HTMLInputElement;
  const lenv = h("output", { for: "pw-len" }, "16");
  const checks = (Object.keys(CLASSES) as ClassName[]).map((k) => ({ k, el: h("input", { type: "checkbox", checked: true, id: `cls-${k}` }) as HTMLInputElement }));
  const names: Record<ClassName, string> = { lower: "chữ thường (26)", upper: "chữ hoa (26)", digit: "chữ số (10)", symbol: "ký hiệu (32)" };
  const out = h("output", { class: "gen-out", "aria-live": "polite" }, "…");
  const info = h("div");
  const run = (): void => {
    const on = checks.filter((c) => c.el.checked).map((c) => c.k);
    clear(info);
    if (!on.length) { out.textContent = "Hãy chọn ít nhất một lớp ký tự."; return; }
    const length = Number(len.value);
    lenv.textContent = String(length);
    try {
      const { password, tries } = generatePassword(length, on);
      out.textContent = password;
      const sizes = on.map((k) => CLASSES[k].length);
      const sigma = sizes.reduce((a, b) => a + b, 0);
      const N = countRequired(sigma, sizes, length);
      const bits = log2Big(N);
      const lg = (bits * Math.LN2) / Math.LN10;
      info.append(h("dl", { class: "kv" },
        h("dt", null, "|Σ| (số ký tự khả dĩ)"), h("dd", null, String(sigma)),
        h("dt", null, "Số mật khẩu thoả chính sách N(ℓ) (bù trừ, chính xác)"), h("dd", { class: "mono wrap" }, fmtBig(N)),
        h("dt", null, "Entropy log₂ N(ℓ)"), h("dd", null, fmtBits(lg)),
        h("dt", null, "Số lần thử của lấy mẫu loại bỏ"), h("dd", null, String(tries))),
        h("p", { class: "hint" }, "Phân phối đều trên tập N(ℓ): chọn đều từ Σ^ℓ rồi loại nếu thiếu lớp bắt buộc — mọi mật khẩu thoả chính sách có xác suất như nhau (chứng minh ở docs/proofs_passphrase.md)."));
    } catch (e) { out.textContent = String(e); }
  };
  len.addEventListener("input", run);
  for (const c of checks) c.el.addEventListener("input", run);
  queueMicrotask(run);
  return h("section", { class: "card" },
    h("h2", null, "Mật khẩu ngẫu nhiên đều theo chính sách ", h("span", { class: "badge" }, "F4")),
    h("p", { class: "hint" }, "Mỗi lớp được chọn là lớp bắt buộc (mật khẩu chứa ít nhất một ký tự mỗi lớp). Số mật khẩu hợp lệ tính bằng nguyên lý bù trừ ngay trong trình duyệt."),
    h("div", { class: "field" }, h("label", { for: "pw-len" }, "Độ dài ", lenv), len),
    h("div", { class: "checks inline" }, ...checks.map((c) => h("label", null, c.el, ` ${names[c.k]}`))),
    h("div", { class: "row-gen" }, out, copyBtn(() => out.textContent ?? ""), h("button", { type: "button", class: "primary", onclick: run }, "Sinh mật khẩu mới")), info);
}

app.append(
  h("section", { class: "hero-s" }, h("h1", null, "Sinh mật khẩu ", h("span", null, "ngẫu nhiên và không chệch")),
    h("p", { class: "lede" }, "Mọi giá trị được sinh trong trình duyệt của bạn, không gửi đi đâu và không lưu lại.")));
Promise.all([loadWordlist(webEnv), loadAudit(webEnv)]).then(([w, a]) => { words = w; auditData = a; app.append(passphraseCard(), passwordCard()); }).catch((e) => app.append(h("div", { class: "alert" }, `Không nạp được dữ liệu: ${String(e)}`)));
