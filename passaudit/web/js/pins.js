import {
  clear,
  fmtBig,
  h,
  mountNav,
  svg
} from "./chunk-6IMGONZA.js";

// src/patterns.ts
var gcd = (a, b) => b === 0 ? a : gcd(b, a % b);
var SKIP = Array.from(
  { length: 9 },
  (_, a) => Array.from({ length: 9 }, (_2, b) => {
    if (a === b) return -1;
    const [ra, ca, rb, cb] = [Math.floor(a / 3), a % 3, Math.floor(b / 3), b % 3];
    const [dr, dc] = [rb - ra, cb - ca];
    return gcd(Math.abs(dr), Math.abs(dc)) <= 1 ? -1 : (ra + dr / 2) * 3 + (ca + dc / 2);
  })
);
function validStep(mask, a, b) {
  if (a === b || mask >> b & 1) return false;
  const s = SKIP[a][b];
  return s < 0 || (mask >> s & 1) === 1;
}
function isValidPattern(points) {
  if (!points.length || points.some((p) => !Number.isInteger(p) || p < 0 || p > 8) || new Set(points).size !== points.length) return false;
  let mask = 1 << points[0];
  for (let k = 1; k < points.length; k++) {
    if (!validStep(mask, points[k - 1], points[k])) return false;
    mask |= 1 << points[k];
  }
  return true;
}
function patternsByLength(maxLen = 9, start) {
  let cur = /* @__PURE__ */ new Map();
  for (let p = 0; p < 9; p++) if (start === void 0 || p === start) cur.set((1 << p) * 16 + p, 1);
  const out = {};
  const sum = (m) => [...m.values()].reduce((x, y) => x + y, 0);
  out[1] = sum(cur);
  for (let l = 2; l <= maxLen; l++) {
    const nxt = /* @__PURE__ */ new Map();
    for (const [key, c] of cur) {
      const mask = Math.floor(key / 16);
      const a = key % 16;
      for (let b = 0; b < 9; b++) {
        if (validStep(mask, a, b)) {
          const k2 = (mask | 1 << b) * 16 + b;
          nxt.set(k2, (nxt.get(k2) ?? 0) + c);
        }
      }
    }
    out[l] = sum(nxt);
    cur = nxt;
  }
  return out;
}
function totalPatterns(lo = 4, hi = 9) {
  const by2 = patternsByLength(9);
  let s = 0;
  for (let l = Math.max(lo, 1); l <= Math.min(hi, 9); l++) s += by2[l];
  return s;
}
var startClass = (p) => p === 4 ? "t\xE2m" : [0, 2, 6, 8].includes(p) ? "g\xF3c" : "c\u1EA1nh";
function countJumps(points) {
  let j = 0;
  for (let k = 1; k < points.length; k++) if (SKIP[points[k - 1]][points[k]] >= 0) j++;
  return j;
}

// src/pages/pins.ts
mountNav("pins");
var app = document.getElementById("app");
var by = patternsByLength(9);
var total = totalPatterns(4, 9);
function gridCard() {
  const pts = [];
  const S = 240;
  const pos = (p) => [40 + p % 3 * 80, 40 + Math.floor(p / 3) * 80];
  const board = svg("svg", { viewBox: `0 0 ${S} ${S}`, class: "lock", role: "img", "aria-label": "L\u01B0\u1EDBi m\u1EDF kh\xF3a 3 nh\xE2n 3", "touch-action": "none" });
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
  const typed = h("input", { id: "pat-in", type: "text", inputmode: "numeric", placeholder: "vd. 1 2 3 6 9", autocomplete: "off" });
  const render = () => {
    lines.setAttribute("points", pts.map((p) => pos(p).join(",")).join(" "));
    dots.forEach((g, p) => g.classList.toggle("on", pts.includes(p)));
    clear(info);
    if (!pts.length) {
      info.append(h("p", { class: "hint" }, "V\u1EBD m\u1ED9t m\u1EABu: b\u1EA5m/k\xE9o qua c\xE1c \u0111i\u1EC3m, ho\u1EB7c g\xF5 th\u1EE9 t\u1EF1 \u0111i\u1EC3m (1\u20139, h\xE0ng tr\xEAn c\xF9ng l\xE0 1 2 3)."));
      return;
    }
    const ok = isValidPattern(pts);
    const L = pts.length;
    const legalLen = L >= 4 && L <= 9;
    info.append(
      h(
        "dl",
        { class: "kv" },
        h("dt", null, "\u0110\u1ED9 d\xE0i"),
        h("dd", null, `${L}${legalLen ? "" : " (Android y\xEAu c\u1EA7u 4\u20139)"}`),
        h("dt", null, "H\u1EE3p l\u1EC7 theo quy t\u1EAFc kh\xF4ng nh\u1EA3y qua \u0111i\u1EC3m ch\u01B0a d\xF9ng"),
        h("dd", null, ok ? "C\xF3" : "Kh\xF4ng"),
        h("dt", null, "\u0110i\u1EC3m b\u1EAFt \u0111\u1EA7u"),
        h("dd", null, `${pts[0] + 1} (${startClass(pts[0])})`),
        h("dt", null, "S\u1ED1 b\u01B0\u1EDBc nh\u1EA3y qua \u0111i\u1EC3m \u0111\xE3 d\xF9ng"),
        h("dd", null, String(countJumps(pts))),
        h("dt", null, `S\u1ED1 m\u1EABu c\xF9ng \u0111\u1ED9 d\xE0i ${L}`),
        h("dd", { class: "mono" }, fmtBig(BigInt(by[L] ?? 0))),
        h("dt", null, "N\u1EBFu ch\u1ECDn \u0111\u1EC1u trong c\xF9ng \u0111\u1ED9 d\xE0i"),
        h("dd", null, by[L] ? `x\xE1c su\u1EA5t \u0111o\xE1n tr\xFAng \u2248 1/${fmtBig(BigInt(by[L]))}` : "\u2014")
      ),
      h("p", { class: "hint" }, "Ng\u01B0\u1EDDi d\xF9ng th\u1EF1c t\u1EBF kh\xF4ng ch\u1ECDn \u0111\u1EC1u: ph\u1EA7n l\u1EDBn b\u1EAFt \u0111\u1EA7u t\u1EEB g\xF3c tr\xEAn-tr\xE1i v\xE0 \u0111i \xEDt b\u01B0\u1EDBc. M\u1EABu c\xE0ng gi\u1ED1ng th\xF3i quen c\xE0ng d\u1EC5 \u0111o\xE1n.")
    );
  };
  const add = (p) => {
    if (pts.includes(p)) return;
    const next = [...pts, p];
    if (pts.length && !isValidPattern(next)) {
      pts.push(...between(pts[pts.length - 1], p));
    }
    pts.push(p);
    render();
  };
  let drawing = false;
  const hit = (e) => {
    const r = board.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width * S, y = (e.clientY - r.top) / r.height * S;
    for (let p = 0; p < 9; p++) {
      const [px, py] = pos(p);
      if (Math.hypot(px - x, py - y) < 24) return p;
    }
    return null;
  };
  board.addEventListener("pointerdown", (e) => {
    drawing = true;
    pts.length = 0;
    board.setPointerCapture(e.pointerId);
    const p = hit(e);
    if (p !== null) add(p);
    else render();
  });
  board.addEventListener("pointermove", (e) => {
    if (!drawing) return;
    const p = hit(e);
    if (p !== null) add(p);
  });
  board.addEventListener("pointerup", () => {
    drawing = false;
  });
  typed.addEventListener("input", () => {
    pts.length = 0;
    for (const ch of typed.value.replace(/[^1-9]/g, "")) {
      const p = Number(ch) - 1;
      if (!pts.includes(p)) pts.push(p);
    }
    render();
  });
  render();
  return h(
    "section",
    { class: "card" },
    h("h2", null, "Th\u1EED m\u1ED9t m\u1EABu m\u1EDF kh\xF3a ", h("span", { class: "badge" }, "F7")),
    h("div", { class: "lock-wrap" }, board, h(
      "div",
      null,
      h("div", { class: "field" }, h("label", { for: "pat-in" }, "Ho\u1EB7c nh\u1EADp th\u1EE9 t\u1EF1 \u0111i\u1EC3m"), typed),
      h("button", { type: "button", class: "ghost", onclick: () => {
        pts.length = 0;
        typed.value = "";
        render();
      } }, "Xo\xE1 m\u1EABu"),
      info
    ))
  );
}
function between(a, b) {
  const [ra, ca, rb, cb] = [Math.floor(a / 3), a % 3, Math.floor(b / 3), b % 3];
  const [dr, dc] = [rb - ra, cb - ca];
  return Math.abs(dr) % 2 === 0 && Math.abs(dc) % 2 === 0 && (Math.abs(dr) === 2 || Math.abs(dc) === 2) ? [(ra + dr / 2) * 3 + ca + dc / 2] : [];
}
function chartCard() {
  const W = 640, H = 240, pad = 36;
  const max = Math.max(...Object.values(by));
  const bw = (W - 2 * pad) / 9;
  const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "bars", role: "img", "aria-label": "S\u1ED1 m\u1EABu m\u1EDF kh\xF3a theo \u0111\u1ED9 d\xE0i" });
  for (let l = 1; l <= 9; l++) {
    const v = by[l];
    const hh = (H - 2 * pad) * v / max;
    const x = pad + (l - 1) * bw + 6;
    chart.append(
      svg("rect", { x, y: H - pad - hh, width: bw - 12, height: hh, rx: 4, class: l >= 4 ? "bar on" : "bar off" }),
      svg("text", { x: x + (bw - 12) / 2, y: H - pad + 16, class: "ax" }, String(l)),
      svg("text", { x: x + (bw - 12) / 2, y: H - pad - hh - 5, class: "ax v" }, v >= 1e3 ? `${(v / 1e3).toFixed(v >= 1e5 ? 0 : 1).replace(".", ",")}k` : String(v))
    );
  }
  return h(
    "section",
    { class: "card" },
    h("h2", null, "S\u1ED1 m\u1EABu theo \u0111\u1ED9 d\xE0i"),
    h("p", { class: "hint" }, "\u0110\u1EBFm b\u1EB1ng quy ho\u1EA1ch \u0111\u1ED9ng tr\xEAn (t\u1EADp \u0111i\u1EC3m \u0111\xE3 d\xF9ng, \u0111i\u1EC3m cu\u1ED1i) \u2014 4608 tr\u1EA1ng th\xE1i \u2014 v\xE0 \u0111\u1ED1i ch\u1EE9ng b\u1EB1ng v\xE9t c\u1EA1n DFS \u1EDF ph\xEDa Python. C\u1ED9t s\u1EABm l\xE0 c\xE1c \u0111\u1ED9 d\xE0i Android cho ph\xE9p (4\u20139)."),
    chart,
    h(
      "table",
      { class: "tbl" },
      h("thead", null, h("tr", null, h("th", null, "\u0110\u1ED9 d\xE0i \u2113"), h("th", null, "S\u1ED1 m\u1EABu"), h("th", null, "Lu\u1EF9 k\u1EBF 4..\u2113"))),
      h(
        "tbody",
        null,
        ...Array.from({ length: 9 }, (_, i) => i + 1).map((l) => h(
          "tr",
          { class: l < 4 ? "dim" : "" },
          h("td", null, String(l)),
          h("td", { class: "mono" }, fmtBig(BigInt(by[l]))),
          h("td", { class: "mono" }, l >= 4 ? fmtBig(BigInt(totalPatterns(4, l))) : "\u2014")
        )),
        h("tr", { class: "total" }, h("td", null, "T\u1ED5ng 4\u20139"), h("td", { class: "mono" }, fmtBig(BigInt(total))), h("td", null, `\u2248 ${Math.log2(total).toFixed(2).replace(".", ",")} bit`))
      )
    )
  );
}
function pinCard(s) {
  const pin = h("input", { id: "pin-in", type: "text", inputmode: "numeric", maxlength: 8, autocomplete: "off", placeholder: "Nh\u1EADp PIN \u0111\u1EC3 ki\u1EC3m tra nhanh" });
  const res = h("p", { class: "hint", "aria-live": "polite" }, "");
  pin.addEventListener("input", () => {
    const v = pin.value.replace(/\D/g, "");
    pin.value = v;
    if (!v) {
      res.textContent = "";
      return;
    }
    const notes = [];
    if (s.common_forbidden.some((c) => v.includes(c))) notes.push("ch\u1EE9a chu\u1ED7i qu\xE1 ph\u1ED5 bi\u1EBFn");
    if (/(\d)\1\1/.test(v)) notes.push("c\xF3 \u2265 3 ch\u1EEF s\u1ED1 gi\u1ED1ng nhau li\xEAn ti\u1EBFp");
    if (v.length === 4 && isDatePin(v)) notes.push("tr\xF4ng nh\u01B0 ng\xE0y/th\xE1ng (DDMM ho\u1EB7c MMDD)");
    if ("0123456789".includes(v) || "9876543210".includes(v)) notes.push("l\xE0 d\xE3y t\u0103ng/gi\u1EA3m \u0111\u1EC1u");
    res.textContent = notes.length ? `D\u1EC5 \u0111o\xE1n: ${notes.join("; ")}.` : "Kh\xF4ng vi ph\u1EA1m c\xE1c quy t\u1EAFc ph\u1ED5 bi\u1EBFn (kh\xF4ng c\xF3 ngh\u0129a l\xE0 an to\xE0n n\u1EBFu b\u1ECB l\u1ED9 hay \u0111o\xE1n t\u1EEB th\xF4ng tin c\xE1 nh\xE2n).";
  });
  return h(
    "section",
    { class: "card" },
    h("h2", null, "M\xE3 PIN ", h("span", { class: "badge" }, "F7")),
    h("p", { class: "hint" }, "PIN l\xE0 ch\xEDnh s\xE1ch m\u1ED9t l\u1EDBp \u201Cch\u1EEF s\u1ED1\u201D, \u0111\u1EBFm b\u1EB1ng ch\xEDnh m\xF4-\u0111un \u0111\u1EBFm (\xF4-t\xF4-m\xE1t t\xEDch) c\u1EE7a nh\xF3m. Hai quy t\u1EAFc: kh\xF4ng qu\xE1 2 ch\u1EEF s\u1ED1 gi\u1ED1ng nhau li\xEAn ti\u1EBFp; c\u1EA5m 16 chu\u1ED7i ph\u1ED5 bi\u1EBFn (1234, 0000, 2580\u2026)."),
    h("div", { class: "scroll" }, h(
      "table",
      { class: "tbl" },
      h("thead", null, h("tr", null, ...["\u2113", "T\u1EA5t c\u1EA3 10^\u2113", "Ch\u1EA1y \u2264 2", "Ch\u1EA1y \u2264 2 v\xE0 b\u1ECF chu\u1ED7i ph\u1ED5 bi\u1EBFn", "Kh\xF4ng l\u1EB7p ch\u1EEF s\u1ED1", "Lo\u1EA1i b\u1EDFi quy t\u1EAFc"].map((x) => h("th", null, x)))),
      h("tbody", null, ...s.pins.map((r) => h(
        "tr",
        null,
        h("td", null, String(r.length)),
        h("td", { class: "mono" }, fmtBig(BigInt(r.total))),
        h("td", { class: "mono" }, fmtBig(BigInt(r.max_run_2))),
        h("td", { class: "mono" }, fmtBig(BigInt(r.max_run_2_no_common))),
        h("td", { class: "mono" }, fmtBig(BigInt(r.distinct_digits))),
        h("td", null, `${(r.fraction_excluded_by_common_rules * 100).toFixed(2).replace(".", ",")}%`)
      )))
    )),
    h("p", { class: "hint" }, `C\xF3 ${s.date_pins_4} trong 10 000 PIN 4 ch\u1EEF s\u1ED1 \u0111\u1ECDc \u0111\u01B0\u1EE3c l\xE0 ng\xE0y DDMM/MMDD h\u1EE3p l\u1EC7 (${(s.date_pins_4 / 100).toFixed(2).replace(".", ",")}%) \u2014 k\u1EBB t\u1EA5n c\xF4ng bi\u1EBFt ng\xE0y sinh s\u1EBD th\u1EED ch\xFAng tr\u01B0\u1EDBc.`),
    h("div", { class: "field" }, h("label", { for: "pin-in" }, "Ki\u1EC3m tra nhanh m\u1ED9t PIN (x\u1EED l\xFD c\u1EE5c b\u1ED9)"), pin),
    res
  );
}
function isDatePin(v) {
  const ok = (d, m) => m >= 1 && m <= 12 && d >= 1 && d <= [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1];
  const a = Number(v.slice(0, 2)), b = Number(v.slice(2));
  return ok(a, b) || ok(b, a);
}
app.append(h(
  "section",
  { class: "hero-s" },
  h("h1", null, "PIN & m\u1EABu m\u1EDF kh\xF3a ", h("span", null, "\u0111\u1EBFm ch\xEDnh x\xE1c")),
  h("p", { class: "lede" }, "L\u01B0\u1EDBi 3\xD73 c\u1EE7a \u0111i\u1EC7n tho\u1EA1i v\u1EDBi quy t\u1EAFc kh\xF4ng nh\u1EA3y qua \u0111i\u1EC3m ch\u01B0a d\xF9ng: t\u1ED5ng s\u1ED1 m\u1EABu d\xE0i 4\u20139 l\xE0 389 112 (\u2248 18,6 bit), so v\u1EDBi 985 824 d\xE3y \u0111i\u1EC3m ph\xE2n bi\u1EC7t n\u1EBFu kh\xF4ng c\xF3 quy t\u1EAFc n\xE0y (t\u1EE9c ch\u1EC9 c\xF2n kho\u1EA3ng 39,5%).")
), gridCard(), chartCard());
fetch("/data/pins_stats.json").then((r) => r.json()).then((s) => app.append(pinCard(s))).catch(() => app.append(h("div", { class: "alert" }, "Kh\xF4ng n\u1EA1p \u0111\u01B0\u1EE3c th\u1ED1ng k\xEA PIN.")));
