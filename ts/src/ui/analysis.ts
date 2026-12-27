/** Khung hiển thị kết quả chấm mật khẩu, dùng chung cho trang web và popup tiện ích. */
import { PATTERN_LABEL, SCORE_LABEL, WARNING_TEXT } from "../feedback.js";
import { MAX_LEN, type Verdict } from "./engine.js";
export { AnalysisEngine, MAX_LEN, type Verdict } from "./engine.js";
import { crackTimeText } from "../audit.js";
import { append, clear, fmtBits, fmtGuesses, h } from "./dom.js";

// tốc độ đoán giả định (lần/giây) cho từng kịch bản
const SCENARIOS: [string, number][] = [
  ["Đăng nhập web có giới hạn (10 lần/giây)", 10],
  ["Đăng nhập web không giới hạn (10⁴/giây)", 1e4],
  ["Lộ cơ sở dữ liệu, băm chậm bcrypt/Argon2 (10⁵/giây)", 1e5],
  ["Lộ cơ sở dữ liệu, băm nhanh MD5/SHA (10¹⁰/giây)", 1e10],
];

const TYPES = ["dictionary", "leet", "keyboard", "date", "repeat", "sequence", "bruteforce"] as const;

function bar(label: string, log10: number | null, max: number, note: string): HTMLElement {
  const pct = log10 === null ? 0 : Math.max(1, Math.min(100, (log10 / max) * 100));
  return h("div", { class: "cmp" },
    h("div", { class: "cmp-l" }, h("span", null, label), h("strong", null, log10 === null ? "—" : `${fmtGuesses(log10)} (${fmtBits(log10)})`)),
    h("div", { class: "track", role: "img", "aria-label": `${label}: ${log10 === null ? "chưa có" : fmtBits(log10)}` }, h("i", { style: `width:${pct}%` })),
    h("small", { class: "hint" }, note));
}

export function renderVerdict(root: HTMLElement, v: Verdict, hasPassword: boolean, bloomState: "off" | "loading" | "on"): void {
  clear(root);
  if (!hasPassword) {
    root.append(h("p", { class: "hint empty" }, "Nhập mật khẩu để xem đánh giá. Mọi phép tính chạy ngay trong trình duyệt này."));
    return;
  }
  const r = v.result;
  const meter = h("div", { class: `meter s${v.score}`, role: "meter", "aria-valuemin": 0, "aria-valuemax": 4, "aria-valuenow": v.score, "aria-label": "Điểm độ mạnh" },
    ...[0, 1, 2, 3, 4].map((i) => h("i", { class: i <= v.score ? "on" : "" })));
  append(root, [
    h("div", { class: "verdict-head" }, meter,
      h("div", null, h("div", { class: "score-label" }, SCORE_LABEL[v.score]), h("div", { class: "hint" }, `${r.length} ký tự · bảng ký tự ~${r.cardinality}`),
        h("div", { class: "hint" }, "Thang điểm theo số lần đoán: < 10³, < 10⁶, < 10⁸, < 10¹⁰, còn lại (cùng thang với zxcvbn)."))),
    v.finalLog10 < 10 && !v.leaked ? h("p", { class: "hint warnline" }, "Nếu kẻ tấn công có bản băm nhanh bị lộ (10¹⁰ lần/giây), mật khẩu này bị dò trong dưới 1 giây; điểm cao chỉ có nghĩa khi máy chủ băm chậm (bcrypt/Argon2) và giới hạn số lần thử.") : null,
    v.leaked ? h("div", { class: "alert", role: "alert" }, "⚠ Mật khẩu này có (rất có thể) trong danh sách 10 triệu mật khẩu đã bị lộ. Đừng dùng.") : null,
    v.truncated ? h("p", { class: "hint" }, `Chỉ phân tích ${MAX_LEN} ký tự đầu.`) : null,
    h("dl", { class: "kv" },
      h("dt", null, "Số lần đoán ước lượng"), h("dd", null, `${fmtGuesses(v.finalLog10)} (${fmtBits(v.finalLog10)})`),
      h("dt", null, "Kiểm tra rò rỉ (Bloom)"),
      h("dd", null, bloomState === "on" ? (v.leaked ? "Có trong danh sách" : "Không thấy trong 10 triệu mật khẩu") : bloomState === "loading" ? "Đang tải…" : "Chưa bật")),
    h("h3", null, "Bị dò trong bao lâu?"),
    h("table", { class: "tbl" }, h("tbody", null, ...SCENARIOS.map(([name, rate]) =>
      h("tr", null, h("td", null, name), h("td", null, v.leaked ? "gần như ngay lập tức (đã lộ)" : crackTimeText(v.finalLog10, rate)))))),
    // dải mẫu
    h("h3", null, "Cấu trúc phát hiện được"),
    h("div", { class: "strip", "aria-label": "Các mẫu phát hiện trên từng ký tự" }, ...chipCells(v)),
    h("div", { class: "legend" }, ...TYPES.filter((t) => r.sequence.some((p) => p.type === t)).map((t) => h("span", { class: `lg t-${t}` }, PATTERN_LABEL[t]))),
    r.sequence.length ? h("table", { class: "tbl seg" },
      h("thead", null, h("tr", null, ...["Đoạn", "Loại", "log₁₀ số đoán"].map((x) => h("th", null, x)))),
      h("tbody", null, ...r.sequence.map((p) => h("tr", null,
        h("td", { class: "mono" }, p.type === "bruteforce" ? `[${p.i + 1}–${p.j + 1}] ngẫu nhiên` : p.token),
        h("td", null, PATTERN_LABEL[p.type] + (p.type === "leet" ? ` (${p.extra.subs} thay thế)` : p.type === "dictionary" ? ` #${p.extra.rank}` : "")),
        h("td", { class: "mono" }, p.guessesLog10.toFixed(2)))))) : null,
    // so sánh F5
    h("h3", null, "So sánh các ước lượng"),
    bar("Theo mẫu (F3)", r.guessesLog10, Math.max(v.theoryLog10, r.guessesLog10, 12), "Quy hoạch động chọn cách phủ rẻ nhất cho kẻ tấn công."),
    bar("Mô hình Markov bậc 2 (F5)", v.markovLog10, Math.max(v.theoryLog10, v.markovLog10 ?? 0, 12), "Huấn luyện trên 14,3 triệu mật khẩu rockyou; ước lượng Monte Carlo."),
    bar("Entropy lý thuyết (ngẫu nhiên đều)", v.theoryLog10, Math.max(v.theoryLog10, 12), "ℓ·log₂|Σ|: chỉ đúng nếu mật khẩu thực sự được chọn ngẫu nhiên đều."),
    h("p", { class: "hint" }, "Điểm cuối dùng ước lượng thấp hơn giữa F3 và F5 (thận trọng). Entropy lý thuyết thường lạc quan hơn nhiều với mật khẩu do người đặt."),
    // lời khuyên
    r.warnings.length ? h("h3", null, "Gợi ý cải thiện") : null,
    r.warnings.length ? h("ul", { class: "tips" }, ...r.warnings.filter((w) => WARNING_TEXT[w]).map((w) => h("li", null, h("strong", null, WARNING_TEXT[w]!.title), " — ", WARNING_TEXT[w]!.tip))) : null,
  ]);
}

function chipCells(v: Verdict): HTMLElement[] {
  const out: HTMLElement[] = [];
  for (const p of v.result.sequence) {
    const toks = p.type === "bruteforce" ? Array.from({ length: p.j - p.i + 1 }, () => "•") : Array.from(p.token);
    for (const c of toks) out.push(h("span", { class: `ch t-${p.type}`, title: PATTERN_LABEL[p.type] }, c));
  }
  return out;
}
