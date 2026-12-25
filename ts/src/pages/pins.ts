import { mountNav } from "../ui/nav.js";
import { clear, fmtBig, h, svg } from "../ui/dom.js";
import { countJumps, isValidPattern, patternsByLength, startClass, totalPatterns } from "../patterns.js";

mountNav("pins");
const app = document.getElementById("app")!;
const by = patternsByLength(9);
const total = totalPatterns(4, 9);

// ------------------------------------------------------------ lưới 3×3 tương tác
function gridCard(): HTMLElement {
  const pts: number[] = [];
  const S = 240;
  const pos = (p: number): [number, number] => [40 + (p % 3) * 80, 40 + Math.floor(p / 3) * 80];
  const board = svg("svg", { viewBox: `0 0 ${S} ${S}`, class: "lock", role: "img", "aria-label": "Lưới mở khóa 3 nhân 3", "touch-action": "none" }) as SVGSVGElement;
  const lines = svg("polyline", { class: "path", points: "", fill: "none" });
  board.append(lines);
  const dots = Array.from({ length: 9 }, (_, p) => {
    const [x, y] = pos(p);
    const g = svg("g", { class: "dot", "data-p": p });
    g.append(svg("circle", { cx: x, cy: y, r: 16, class: "ring" }), svg("circle", { cx: x, cy: y, r: 6, class: "core" }), svg("text", { x, y: y + 34, class: "num" }, String(p + 1)));
    board.append(g);
    return g;
  });
  const info = h("div", { class: "lock-info", "aria-live": "polite" });
  const typed = h("input", { id: "pat-in", type: "text", inputmode: "numeric", placeholder: "vd. 1 2 3 6 9", autocomplete: "off" }) as HTMLInputElement;

  const render = (): void => {
    lines.setAttribute("points", pts.map((p) => pos(p).join(",")).join(" "));
    dots.forEach((g, p) => g.classList.toggle("on", pts.includes(p)));
    clear(info);
    if (!pts.length) { info.append(h("p", { class: "hint" }, "Vẽ một mẫu: bấm/kéo qua các điểm, hoặc gõ thứ tự điểm (1–9, hàng trên cùng là 1 2 3).")); return; }
    const ok = isValidPattern(pts);
    const L = pts.length;
    const legalLen = L >= 4 && L <= 9;
    info.append(h("dl", { class: "kv" },
      h("dt", null, "Độ dài"), h("dd", null, `${L}${legalLen ? "" : " (Android yêu cầu 4–9)"}`),
      h("dt", null, "Hợp lệ theo quy tắc không nhảy qua điểm chưa dùng"), h("dd", null, ok ? "Có" : "Không"),
      h("dt", null, "Điểm bắt đầu"), h("dd", null, `${pts[0]! + 1} (${startClass(pts[0]!)})`),
      h("dt", null, "Số bước nhảy qua điểm đã dùng"), h("dd", null, String(countJumps(pts))),
      h("dt", null, `Số mẫu cùng độ dài ${L}`), h("dd", { class: "mono" }, fmtBig(BigInt(by[L] ?? 0))),
      h("dt", null, "Nếu chọn đều trong cùng độ dài"), h("dd", null, by[L] ? `xác suất đoán trúng ≈ 1/${fmtBig(BigInt(by[L]!))}` : "—")),
      h("p", { class: "hint" }, "Người dùng thực tế không chọn đều: phần lớn bắt đầu từ góc trên-trái và đi ít bước. Mẫu càng giống thói quen càng dễ đoán."));
  };
  const add = (p: number): void => {
    if (pts.includes(p)) return;
    const next = [...pts, p];
    if (pts.length && !isValidPattern(next)) {
      // nhảy qua điểm chưa dùng: tự thêm điểm giữa như Android
      pts.push(...between(pts[pts.length - 1]!, p));
    }
    pts.push(p);
    render();
  };
  let drawing = false;
  const hit = (e: PointerEvent): number | null => {
    const r = board.getBoundingClientRect();
    const x = ((e.clientX - r.left) / r.width) * S, y = ((e.clientY - r.top) / r.height) * S;
    for (let p = 0; p < 9; p++) { const [px, py] = pos(p); if (Math.hypot(px - x, py - y) < 24) return p; }
    return null;
  };
  board.addEventListener("pointerdown", (e) => { drawing = true; pts.length = 0; board.setPointerCapture(e.pointerId); const p = hit(e); if (p !== null) add(p); else render(); });
  board.addEventListener("pointermove", (e) => { if (!drawing) return; const p = hit(e); if (p !== null) add(p); });
  board.addEventListener("pointerup", () => { drawing = false; });
  typed.addEventListener("input", () => {
    pts.length = 0;
    for (const ch of typed.value.replace(/[^1-9]/g, "")) { const p = Number(ch) - 1; if (!pts.includes(p)) pts.push(p); }
    render();
  });
  render();
  return h("section", { class: "card" },
    h("h2", null, "Thử một mẫu mở khóa ", h("span", { class: "badge" }, "F7")),
    h("div", { class: "lock-wrap" }, board, h("div", null, h("div", { class: "field" }, h("label", { for: "pat-in" }, "Hoặc nhập thứ tự điểm"), typed),
      h("button", { type: "button", class: "ghost", onclick: () => { pts.length = 0; typed.value = ""; render(); } }, "Xoá mẫu"), info)));
}
function between(a: number, b: number): number[] {
  const [ra, ca, rb, cb] = [Math.floor(a / 3), a % 3, Math.floor(b / 3), b % 3];
  const [dr, dc] = [rb - ra, cb - ca];
  return Math.abs(dr) % 2 === 0 && Math.abs(dc) % 2 === 0 && (Math.abs(dr) === 2 || Math.abs(dc) === 2) ? [(ra + dr / 2) * 3 + ca + dc / 2] : [];
}

// ------------------------------------------------------------ bảng và biểu đồ
function chartCard(): HTMLElement {
  const W = 640, H = 240, pad = 36;
  const max = Math.max(...Object.values(by));
  const bw = (W - 2 * pad) / 9;
  const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "bars", role: "img", "aria-label": "Số mẫu mở khóa theo độ dài" });
  for (let l = 1; l <= 9; l++) {
    const v = by[l]!;
    const hh = ((H - 2 * pad) * v) / max;
    const x = pad + (l - 1) * bw + 6;
    chart.append(svg("rect", { x, y: H - pad - hh, width: bw - 12, height: hh, rx: 4, class: l >= 4 ? "bar on" : "bar off" }),
      svg("text", { x: x + (bw - 12) / 2, y: H - pad + 16, class: "ax" }, String(l)),
      svg("text", { x: x + (bw - 12) / 2, y: H - pad - hh - 5, class: "ax v" }, v >= 1000 ? `${(v / 1000).toFixed(v >= 100000 ? 0 : 1).replace(".", ",")}k` : String(v)));
  }
  return h("section", { class: "card" },
    h("h2", null, "Số mẫu theo độ dài"),
    h("p", { class: "hint" }, "Đếm bằng quy hoạch động trên (tập điểm đã dùng, điểm cuối) — 4608 trạng thái — và đối chứng bằng vét cạn DFS ở phía Python. Cột sẫm là các độ dài Android cho phép (4–9)."),
    chart,
    h("table", { class: "tbl" }, h("thead", null, h("tr", null, h("th", null, "Độ dài ℓ"), h("th", null, "Số mẫu"), h("th", null, "Luỹ kế 4..ℓ"))),
      h("tbody", null, ...Array.from({ length: 9 }, (_, i) => i + 1).map((l) => h("tr", { class: l < 4 ? "dim" : "" },
        h("td", null, String(l)), h("td", { class: "mono" }, fmtBig(BigInt(by[l]!))), h("td", { class: "mono" }, l >= 4 ? fmtBig(BigInt(totalPatterns(4, l))) : "—"))),
        h("tr", { class: "total" }, h("td", null, "Tổng 4–9"), h("td", { class: "mono" }, fmtBig(BigInt(total))), h("td", null, `≈ ${Math.log2(total).toFixed(2).replace(".", ",")} bit`)))));
}

interface PinStats {
  pins: { length: number; total: string; max_run_2: string; max_run_2_no_common: string; distinct_digits: string; fraction_excluded_by_common_rules: number }[];
  date_pins_4: number;
  common_forbidden: string[];
}
function pinCard(s: PinStats): HTMLElement {
  const pin = h("input", { id: "pin-in", type: "text", inputmode: "numeric", maxlength: 8, autocomplete: "off", placeholder: "Nhập PIN để kiểm tra nhanh" }) as HTMLInputElement;
  const res = h("p", { class: "hint", "aria-live": "polite" }, "");
  pin.addEventListener("input", () => {
    const v = pin.value.replace(/\D/g, "");
    pin.value = v;
    if (!v) { res.textContent = ""; return; }
    const notes: string[] = [];
    if (s.common_forbidden.some((c) => v.includes(c))) notes.push("chứa chuỗi quá phổ biến");
    if (/(\d)\1\1/.test(v)) notes.push("có ≥ 3 chữ số giống nhau liên tiếp");
    if (v.length === 4 && isDatePin(v)) notes.push("trông như ngày/tháng (DDMM hoặc MMDD)");
    if ("0123456789".includes(v) || "9876543210".includes(v)) notes.push("là dãy tăng/giảm đều");
    res.textContent = notes.length ? `Dễ đoán: ${notes.join("; ")}.` : "Không vi phạm các quy tắc phổ biến (không có nghĩa là an toàn nếu bị lộ hay đoán từ thông tin cá nhân).";
  });
  return h("section", { class: "card" },
    h("h2", null, "Mã PIN ", h("span", { class: "badge" }, "F7")),
    h("p", { class: "hint" }, "PIN là chính sách một lớp “chữ số”, đếm bằng chính mô-đun đếm (ô-tô-mát tích) của nhóm. Hai quy tắc: không quá 2 chữ số giống nhau liên tiếp; cấm 16 chuỗi phổ biến (1234, 0000, 2580…)."),
    h("div", { class: "scroll" }, h("table", { class: "tbl" },
      h("thead", null, h("tr", null, ...["ℓ", "Tất cả 10^ℓ", "Chạy ≤ 2", "Chạy ≤ 2 và bỏ chuỗi phổ biến", "Không lặp chữ số", "Loại bởi quy tắc"].map((x) => h("th", null, x)))),
      h("tbody", null, ...s.pins.map((r) => h("tr", null, h("td", null, String(r.length)), h("td", { class: "mono" }, fmtBig(BigInt(r.total))), h("td", { class: "mono" }, fmtBig(BigInt(r.max_run_2))),
        h("td", { class: "mono" }, fmtBig(BigInt(r.max_run_2_no_common))), h("td", { class: "mono" }, fmtBig(BigInt(r.distinct_digits))), h("td", null, `${(r.fraction_excluded_by_common_rules * 100).toFixed(2).replace(".", ",")}%`)))))),
    h("p", { class: "hint" }, `Có ${s.date_pins_4} trong 10 000 PIN 4 chữ số đọc được là ngày DDMM/MMDD hợp lệ (${(s.date_pins_4 / 100).toFixed(2).replace(".", ",")}%) — kẻ tấn công biết ngày sinh sẽ thử chúng trước.`),
    h("div", { class: "field" }, h("label", { for: "pin-in" }, "Kiểm tra nhanh một PIN (xử lý cục bộ)"), pin), res);
}
function isDatePin(v: string): boolean {
  const ok = (d: number, m: number): boolean => m >= 1 && m <= 12 && d >= 1 && d <= [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]!;
  const a = Number(v.slice(0, 2)), b = Number(v.slice(2));
  return ok(a, b) || ok(b, a);
}

app.append(h("section", { class: "hero-s" }, h("h1", null, "PIN & mẫu mở khóa ", h("span", null, "đếm chính xác")),
  h("p", { class: "lede" }, "Lưới 3×3 của điện thoại với quy tắc không nhảy qua điểm chưa dùng: tổng số mẫu dài 4–9 là 389 112 (≈ 18,6 bit), so với 985 824 dãy điểm phân biệt nếu không có quy tắc này (tức chỉ còn khoảng 39,5%).")), gridCard(), chartCard());
fetch("/data/pins_stats.json").then((r) => r.json() as Promise<PinStats>).then((s) => app.append(pinCard(s))).catch(() => app.append(h("div", { class: "alert" }, "Không nạp được thống kê PIN.")));
