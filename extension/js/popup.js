"use strict";
(() => {
  // src/ui/dom.ts
  function h(tag, props, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(props ?? {})) {
      if (v === void 0 || v === null || v === false) continue;
      if (k === "class") el.className = String(v);
      else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2).toLowerCase(), v);
      else if (k === "value" || k === "checked" || k === "disabled" || k === "indeterminate") el[k] = v;
      else el.setAttribute(k, v === true ? "" : String(v));
    }
    append(el, kids);
    return el;
  }
  function append(el, kids) {
    for (const k of kids) {
      if (k === null || k === void 0 || k === false) continue;
      el.append(typeof k === "string" || typeof k === "number" ? document.createTextNode(String(k)) : k);
    }
  }
  function clear(el) {
    while (el.firstChild) el.removeChild(el.firstChild);
  }
  function fmtGuesses(log10) {
    if (log10 < 6) return Math.round(10 ** log10).toLocaleString("vi-VN");
    return `10^${log10.toFixed(1).replace(".", ",")}`;
  }
  function fmtBits(log10) {
    return `${(log10 / Math.log10(2)).toFixed(1).replace(".", ",")} bit`;
  }

  // src/feedback.ts
  var WARNING_TEXT = {
    top100_password: { title: "N\u1EB1m trong 100 m\u1EADt kh\u1EA9u ph\u1ED5 bi\u1EBFn nh\u1EA5t", tip: "\u0110\u1ED5i ngay: k\u1EBB t\u1EA5n c\xF4ng th\u1EED nh\u1EEFng m\u1EADt kh\u1EA9u n\xE0y \u0111\u1EA7u ti\xEAn." },
    common_password: { title: "L\xE0 m\u1ED9t m\u1EADt kh\u1EA9u ph\u1ED5 bi\u1EBFn", tip: "\u0110\u1EEBng d\xF9ng nguy\xEAn m\u1ED9t m\u1EADt kh\u1EA9u t\u1EEBng b\u1ECB l\u1ED9; h\xE3y d\xF9ng c\u1EE5m t\u1EEB ng\u1EABu nhi\xEAn d\xE0i." },
    dictionary: { title: "Ch\u1EE9a t\u1EEB trong t\u1EEB \u0111i\u1EC3n", tip: "Gh\xE9p nhi\u1EC1u t\u1EEB ng\u1EABu nhi\xEAn kh\xF4ng li\xEAn quan (c\u1EE5m m\u1EADt kh\u1EA9u) thay v\xEC m\u1ED9t t\u1EEB quen thu\u1ED9c." },
    leet: { title: "Thay k\xFD t\u1EF1 ki\u1EC3u a\u2192@, o\u21920 r\u1EA5t d\u1EC5 \u0111o\xE1n", tip: "K\u1EBB t\u1EA5n c\xF4ng \u0111\xE3 bi\u1EBFt c\xE1c ph\xE9p thay n\xE0y; ch\xFAng ch\u1EC9 t\u0103ng \u0111\u1ED9 kh\xF3 r\u1EA5t \xEDt." },
    keyboard: { title: "C\xF3 d\xE3y ph\xEDm li\u1EC1n k\u1EC1 tr\xEAn b\xE0n ph\xEDm", tip: "C\xE1c \u0111\u01B0\u1EDDng \u0111i nh\u01B0 qwerty, 1qaz2wsx n\u1EB1m trong t\u1EEB \u0111i\u1EC3n t\u1EA5n c\xF4ng." },
    date: { title: "Ch\u1EE9a ng\xE0y th\xE1ng/n\u0103m", tip: "Ng\xE0y sinh v\xE0 n\u0103m hi\u1EC7n t\u1EA1i ch\u1EC9 c\xF3 v\xE0i ngh\xECn kh\u1EA3 n\u0103ng; tr\xE1nh d\xF9ng." },
    repeat: { title: "C\xF3 \u0111o\u1EA1n l\u1EB7p l\u1EA1i", tip: "L\u1EB7p m\u1ED9t \u0111o\u1EA1n kh\xF4ng l\xE0m t\u0103ng \u0111\xE1ng k\u1EC3 s\u1ED1 l\u1EA7n ph\u1EA3i \u0111o\xE1n." },
    sequence: { title: "C\xF3 d\xE3y t\u0103ng/gi\u1EA3m \u0111\u1EC1u (abc, 123, 987)", tip: "D\xE3y li\xEAn ti\u1EBFp \u0111\u01B0\u1EE3c th\u1EED r\u1EA5t s\u1EDBm." },
    short: { title: "Qu\xE1 ng\u1EAFn (d\u01B0\u1EDBi 8 k\xFD t\u1EF1)", tip: "M\u1ED7i k\xFD t\u1EF1 th\xEAm v\xE0o nh\xE2n s\u1ED1 kh\u1EA3 n\u0103ng l\xEAn h\xE0ng ch\u1EE5c l\u1EA7n; h\xE3y d\xE0i t\u1EEB 12\u201316 k\xFD t\u1EF1." },
    digits_only: { title: "Ch\u1EC9 g\u1ED3m ch\u1EEF s\u1ED1", tip: "Ch\u1EC9 10 k\xFD t\u1EF1 kh\u1EA3 d\u0129 m\u1ED7i v\u1ECB tr\xED; th\xEAm ch\u1EEF c\xE1i v\xE0 \u0111\u1ED9 d\xE0i." }
  };
  var SCORE_LABEL = ["R\u1EA5t y\u1EBFu", "Y\u1EBFu", "Trung b\xECnh", "Kh\xE1", "M\u1EA1nh"];
  var PATTERN_LABEL = {
    dictionary: "t\u1EEB \u0111i\u1EC3n",
    leet: "leet",
    keyboard: "b\xE0n ph\xEDm",
    date: "ng\xE0y th\xE1ng",
    repeat: "l\u1EB7p",
    sequence: "d\xE3y",
    bruteforce: "ng\u1EABu nhi\xEAn"
  };

  // src/audit.ts
  var LEET_A = {
    "@": "a",
    "4": "a",
    "8": "b",
    "(": "c",
    "3": "e",
    "6": "g",
    "0": "o",
    $: "s",
    "5": "s",
    "7": "t",
    "+": "t",
    "2": "z",
    "1": "i",
    "!": "i",
    "|": "i"
  };
  var LEET_B = { ...LEET_A, "1": "l", "!": "l", "|": "l" };
  var ROWS = ["`1234567890-=", "qwertyuiop[]\\", "asdfghjkl;'", "zxcvbnm,./"];
  var SHIFT = ["~!@#$%^&*()_+", "QWERTYUIOP{}|", 'ASDFGHJKL:"', "ZXCVBNM<>?"];
  var OFFSET4 = [0, 6, 7, 9];
  var kbKey = (y, x) => y * 1e3 + x;
  function buildKeyboard() {
    const pos = /* @__PURE__ */ new Map();
    for (let y = 0; y < 4; y++) {
      const row = [...ROWS[y]];
      const sh = [...SHIFT[y]];
      row.forEach((a, i) => {
        pos.set(a, [y, OFFSET4[y] + 4 * i, false]);
        pos.set(sh[i], [y, OFFSET4[y] + 4 * i, true]);
      });
    }
    const keys = [...new Set([...pos.values()].map(([y, x]) => kbKey(y, x)))].sort((a, b) => a - b);
    const adj = /* @__PURE__ */ new Map();
    for (const k of keys) adj.set(k, /* @__PURE__ */ new Set());
    for (const a of keys) {
      for (const b of keys) {
        if (a === b) continue;
        const [y1, x1] = [Math.floor(a / 1e3), a % 1e3];
        const [y2, x2] = [Math.floor(b / 1e3), b % 1e3];
        const dx = Math.abs(x1 - x2);
        if (y1 === y2 && dx === 4 || Math.abs(y1 - y2) === 1 && dx < 4) adj.get(a).add(b);
      }
    }
    let sum = 0;
    for (const s of adj.values()) sum += s.size;
    return { pos, adj, avgDeg: sum / adj.size, keys: adj.size };
  }
  var KB = buildKeyboard();
  function crackTimeText(log10Guesses, rate) {
    const logSec = log10Guesses - Math.log10(rate);
    if (logSec < 0) return "d\u01B0\u1EDBi 1 gi\xE2y";
    const units = [[60, "gi\xE2y"], [3600, "ph\xFAt"], [86400, "gi\u1EDD"], [31 * 86400, "ng\xE0y"], [365 * 86400, "th\xE1ng"]];
    let prev = 1;
    for (const [limit, name] of units) {
      if (logSec < Math.log10(limit)) return `${Math.trunc(10 ** logSec / prev)} ${name}`;
      prev = limit;
    }
    const logYears = logSec - Math.log10(365 * 86400);
    if (logYears < 2) return `${Math.trunc(10 ** logYears)} n\u0103m`;
    if (logYears < 6) return "h\u01A1n 100 n\u0103m";
    return "h\xE0ng tri\u1EC7u n\u0103m tr\u1EDF l\xEAn";
  }

  // src/ui/engine.ts
  var MAX_LEN = 256;

  // src/ui/analysis.ts
  var SCENARIOS = [
    ["\u0110\u0103ng nh\u1EADp web c\xF3 gi\u1EDBi h\u1EA1n (10 l\u1EA7n/gi\xE2y)", 10],
    ["\u0110\u0103ng nh\u1EADp web kh\xF4ng gi\u1EDBi h\u1EA1n (10\u2074/gi\xE2y)", 1e4],
    ["L\u1ED9 c\u01A1 s\u1EDF d\u1EEF li\u1EC7u, b\u0103m ch\u1EADm bcrypt/Argon2 (10\u2075/gi\xE2y)", 1e5],
    ["L\u1ED9 c\u01A1 s\u1EDF d\u1EEF li\u1EC7u, b\u0103m nhanh MD5/SHA (10\xB9\u2070/gi\xE2y)", 1e10]
  ];
  var TYPES = ["dictionary", "leet", "keyboard", "date", "repeat", "sequence", "bruteforce"];
  function bar(label, log10, max, note) {
    const pct = log10 === null ? 0 : Math.max(1, Math.min(100, log10 / max * 100));
    return h(
      "div",
      { class: "cmp" },
      h("div", { class: "cmp-l" }, h("span", null, label), h("strong", null, log10 === null ? "\u2014" : `${fmtGuesses(log10)} (${fmtBits(log10)})`)),
      h("div", { class: "track", role: "img", "aria-label": `${label}: ${log10 === null ? "ch\u01B0a c\xF3" : fmtBits(log10)}` }, h("i", { style: `width:${pct}%` })),
      h("small", { class: "hint" }, note)
    );
  }
  function renderVerdict(root2, v, hasPassword, bloomState) {
    clear(root2);
    if (!hasPassword) {
      root2.append(h("p", { class: "hint empty" }, "Nh\u1EADp m\u1EADt kh\u1EA9u \u0111\u1EC3 xem \u0111\xE1nh gi\xE1. M\u1ECDi ph\xE9p t\xEDnh ch\u1EA1y ngay trong tr\xECnh duy\u1EC7t n\xE0y."));
      return;
    }
    const r = v.result;
    const meter = h(
      "div",
      { class: `meter s${v.score}`, role: "meter", "aria-valuemin": 0, "aria-valuemax": 4, "aria-valuenow": v.score, "aria-label": "\u0110i\u1EC3m \u0111\u1ED9 m\u1EA1nh" },
      ...[0, 1, 2, 3, 4].map((i) => h("i", { class: i <= v.score ? "on" : "" }))
    );
    append(root2, [
      h(
        "div",
        { class: "verdict-head" },
        meter,
        h(
          "div",
          null,
          h("div", { class: "score-label" }, SCORE_LABEL[v.score]),
          h("div", { class: "hint" }, `${r.length} k\xFD t\u1EF1 \xB7 b\u1EA3ng k\xFD t\u1EF1 ~${r.cardinality}`),
          h("div", { class: "hint" }, "Thang \u0111i\u1EC3m theo s\u1ED1 l\u1EA7n \u0111o\xE1n: < 10\xB3, < 10\u2076, < 10\u2078, < 10\xB9\u2070, c\xF2n l\u1EA1i (c\xF9ng thang v\u1EDBi zxcvbn).")
        )
      ),
      v.finalLog10 < 10 && !v.leaked ? h("p", { class: "hint warnline" }, "N\u1EBFu k\u1EBB t\u1EA5n c\xF4ng c\xF3 b\u1EA3n b\u0103m nhanh b\u1ECB l\u1ED9 (10\xB9\u2070 l\u1EA7n/gi\xE2y), m\u1EADt kh\u1EA9u n\xE0y b\u1ECB d\xF2 trong d\u01B0\u1EDBi 1 gi\xE2y; \u0111i\u1EC3m cao ch\u1EC9 c\xF3 ngh\u0129a khi m\xE1y ch\u1EE7 b\u0103m ch\u1EADm (bcrypt/Argon2) v\xE0 gi\u1EDBi h\u1EA1n s\u1ED1 l\u1EA7n th\u1EED.") : null,
      v.leaked ? h("div", { class: "alert", role: "alert" }, "\u26A0 M\u1EADt kh\u1EA9u n\xE0y c\xF3 (r\u1EA5t c\xF3 th\u1EC3) trong danh s\xE1ch 10 tri\u1EC7u m\u1EADt kh\u1EA9u \u0111\xE3 b\u1ECB l\u1ED9. \u0110\u1EEBng d\xF9ng.") : null,
      v.truncated ? h("p", { class: "hint" }, `Ch\u1EC9 ph\xE2n t\xEDch ${MAX_LEN} k\xFD t\u1EF1 \u0111\u1EA7u.`) : null,
      h(
        "dl",
        { class: "kv" },
        h("dt", null, "S\u1ED1 l\u1EA7n \u0111o\xE1n \u01B0\u1EDBc l\u01B0\u1EE3ng"),
        h("dd", null, `${fmtGuesses(v.finalLog10)} (${fmtBits(v.finalLog10)})`),
        h("dt", null, "Ki\u1EC3m tra r\xF2 r\u1EC9 (Bloom)"),
        h("dd", null, bloomState === "on" ? v.leaked ? "C\xF3 trong danh s\xE1ch" : "Kh\xF4ng th\u1EA5y trong 10 tri\u1EC7u m\u1EADt kh\u1EA9u" : bloomState === "loading" ? "\u0110ang t\u1EA3i\u2026" : "Ch\u01B0a b\u1EADt")
      ),
      h("h3", null, "B\u1ECB d\xF2 trong bao l\xE2u?"),
      h("table", { class: "tbl" }, h("tbody", null, ...SCENARIOS.map(([name, rate]) => h("tr", null, h("td", null, name), h("td", null, v.leaked ? "g\u1EA7n nh\u01B0 ngay l\u1EADp t\u1EE9c (\u0111\xE3 l\u1ED9)" : crackTimeText(v.finalLog10, rate)))))),
      // dải mẫu
      h("h3", null, "C\u1EA5u tr\xFAc ph\xE1t hi\u1EC7n \u0111\u01B0\u1EE3c"),
      h("div", { class: "strip", "aria-label": "C\xE1c m\u1EABu ph\xE1t hi\u1EC7n tr\xEAn t\u1EEBng k\xFD t\u1EF1" }, ...chipCells(v)),
      h("div", { class: "legend" }, ...TYPES.filter((t) => r.sequence.some((p) => p.type === t)).map((t) => h("span", { class: `lg t-${t}` }, PATTERN_LABEL[t]))),
      r.sequence.length ? h(
        "table",
        { class: "tbl seg" },
        h("thead", null, h("tr", null, ...["\u0110o\u1EA1n", "Lo\u1EA1i", "log\u2081\u2080 s\u1ED1 \u0111o\xE1n"].map((x) => h("th", null, x)))),
        h("tbody", null, ...r.sequence.map((p) => h(
          "tr",
          null,
          h("td", { class: "mono" }, p.type === "bruteforce" ? `[${p.i + 1}\u2013${p.j + 1}] ng\u1EABu nhi\xEAn` : p.token),
          h("td", null, PATTERN_LABEL[p.type] + (p.type === "leet" ? ` (${p.extra.subs} thay th\u1EBF)` : p.type === "dictionary" ? ` #${p.extra.rank}` : "")),
          h("td", { class: "mono" }, p.guessesLog10.toFixed(2))
        )))
      ) : null,
      // so sánh F5
      h("h3", null, "So s\xE1nh c\xE1c \u01B0\u1EDBc l\u01B0\u1EE3ng"),
      bar("Theo m\u1EABu (F3)", r.guessesLog10, Math.max(v.theoryLog10, r.guessesLog10, 12), "Quy ho\u1EA1ch \u0111\u1ED9ng ch\u1ECDn c\xE1ch ph\u1EE7 r\u1EBB nh\u1EA5t cho k\u1EBB t\u1EA5n c\xF4ng."),
      bar("M\xF4 h\xECnh Markov b\u1EADc 2 (F5)", v.markovLog10, Math.max(v.theoryLog10, v.markovLog10 ?? 0, 12), "Hu\u1EA5n luy\u1EC7n tr\xEAn 14,3 tri\u1EC7u m\u1EADt kh\u1EA9u rockyou; \u01B0\u1EDBc l\u01B0\u1EE3ng Monte Carlo."),
      bar("Entropy l\xFD thuy\u1EBFt (ng\u1EABu nhi\xEAn \u0111\u1EC1u)", v.theoryLog10, Math.max(v.theoryLog10, 12), "\u2113\xB7log\u2082|\u03A3|: ch\u1EC9 \u0111\xFAng n\u1EBFu m\u1EADt kh\u1EA9u th\u1EF1c s\u1EF1 \u0111\u01B0\u1EE3c ch\u1ECDn ng\u1EABu nhi\xEAn \u0111\u1EC1u."),
      h("p", { class: "hint" }, "\u0110i\u1EC3m cu\u1ED1i d\xF9ng \u01B0\u1EDBc l\u01B0\u1EE3ng th\u1EA5p h\u01A1n gi\u1EEFa F3 v\xE0 F5 (th\u1EADn tr\u1ECDng). Entropy l\xFD thuy\u1EBFt th\u01B0\u1EDDng l\u1EA1c quan h\u01A1n nhi\u1EC1u v\u1EDBi m\u1EADt kh\u1EA9u do ng\u01B0\u1EDDi \u0111\u1EB7t."),
      // lời khuyên
      r.warnings.length ? h("h3", null, "G\u1EE3i \xFD c\u1EA3i thi\u1EC7n") : null,
      r.warnings.length ? h("ul", { class: "tips" }, ...r.warnings.filter((w) => WARNING_TEXT[w]).map((w) => h("li", null, h("strong", null, WARNING_TEXT[w].title), " \u2014 ", WARNING_TEXT[w].tip))) : null
    ]);
  }
  function chipCells(v) {
    const out2 = [];
    for (const p of v.result.sequence) {
      const toks = p.type === "bruteforce" ? Array.from({ length: p.j - p.i + 1 }, () => "\u2022") : Array.from(p.token);
      for (const c of toks) out2.push(h("span", { class: `ch t-${p.type}`, title: PATTERN_LABEL[p.type] }, c));
    }
    return out2;
  }

  // src/extension/popup.ts
  var root = document.getElementById("app");
  var input = h("input", { id: "pw", type: "password", autocomplete: "off", spellcheck: "false", placeholder: "G\xF5 ho\u1EB7c d\xE1n m\u1EADt kh\u1EA9u" });
  var show = h("button", { type: "button", class: "ghost", onclick: () => {
    const on = input.type === "password";
    input.type = on ? "text" : "password";
    show.textContent = on ? "\u1EA8n" : "Hi\u1EC7n";
  } }, "Hi\u1EC7n");
  var out = h("div", { "aria-live": "polite" });
  root.append(h("h1", null, "PassAudit"), h("p", { class: "hint" }, "Ki\u1EC3m tra c\u1EE5c b\u1ED9 \u2014 m\u1EADt kh\u1EA9u kh\xF4ng r\u1EDDi kh\u1ECFi tr\xECnh duy\u1EC7t."), h("div", { class: "pw-row" }, input, show), out);
  var seq = 0;
  async function run() {
    const my = ++seq;
    const pw = input.value;
    const reply = await chrome.runtime.sendMessage({ type: "analyze", password: pw });
    if (my !== seq) return;
    if (!reply || !reply.ok) {
      out.replaceChildren(h("div", { class: "alert" }, reply && !reply.ok ? reply.error : "\u0110ang n\u1EA1p d\u1EEF li\u1EC7u\u2026 th\u1EED l\u1EA1i sau gi\xE2y l\xE1t."));
      return;
    }
    renderVerdict(out, reply.verdict, pw.length > 0, "on");
  }
  input.addEventListener("input", () => {
    void run();
  });
  void run();
  input.focus();
})();
