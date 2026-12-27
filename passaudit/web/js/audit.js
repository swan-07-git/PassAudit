import {
  analyze,
  crackTimeText,
  generatePassphrase,
  loadAudit,
  loadBloom,
  loadMarkov,
  loadWordlist,
  passphraseEntropyBits,
  scoreOf,
  webEnv
} from "./chunk-WRRKBU3B.js";
import {
  append,
  clear,
  fmtBits,
  fmtGuesses,
  h,
  mountNav
} from "./chunk-6IMGONZA.js";

// src/vn.ts
var NAMES = "nguyen tran pham hoang huynh phan dang bui ngo duong dinh trinh truong thien anh linh trang huong thao phuong ngoc hang thuy hanh yen nhung quynh huyen dung tuan minh duc hung thanh trung quang long nam khanh hieu dat son tung khoa phong quan hai nga mai lan hoa".split(" ");
var fold = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase().replace(/@/g, "a").replace(/\$/g, "s");
function vnCheck(password) {
  const s = fold(password);
  if (/^(\+?84|0)[35789]\d{8}$/.test(s.replace(/[\s.-]/g, ""))) return { kinds: ["s\u1ED1 \u0111i\u1EC7n tho\u1EA1i Vi\u1EC7t Nam"], cap: 1 };
  const kinds = [];
  let rest = s;
  for (const n of [...NAMES].sort((a, b) => b.length - a.length)) if (rest.includes(n)) rest = rest.split(n).join(" ");
  const hasName = rest !== s;
  const date = /(19[5-9]\d|20[0-2]\d)|(0[1-9]|[12]\d|3[01])(0[1-9]|1[0-2])(\d\d)?/.test(s);
  if (/(\+?84|0)[35789]\d{8}/.test(s)) kinds.push("s\u1ED1 \u0111i\u1EC7n tho\u1EA1i");
  const nameBased = hasName && rest.replace(/[^a-z]/g, "").length <= 2;
  if (nameBased) kinds.push("h\u1ECD t\xEAn ng\u01B0\u1EDDi Vi\u1EC7t");
  if (nameBased && date) kinds.push("n\u0103m ho\u1EB7c ng\xE0y sinh");
  return { kinds, cap: kinds.length ? 1 : 4 };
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

// src/ui/engine.ts
var MAX_LEN = 256;
var AnalysisEngine = class _AnalysisEngine {
  constructor(data, markov) {
    this.data = data;
    this.markov = markov;
  }
  /** Bộ lọc mật khẩu đã lộ: Bloom đầy đủ (trang web) hoặc RangeBloom (tiện ích). */
  bloom = null;
  /** Phần mật khẩu thực sự được chấm (cắt ở MAX_LEN ký tự). */
  static clip(password) {
    const chars = Array.from(password);
    return chars.length > MAX_LEN ? chars.slice(0, MAX_LEN).join("") : password;
  }
  run(password) {
    const pw = _AnalysisEngine.clip(password);
    const truncated = pw !== password;
    const result2 = analyze(pw, this.data);
    const markovLog10 = this.markov && pw ? this.markov.guessesLog10(pw) : null;
    const theoryLog10 = pw ? result2.length * Math.log10(result2.cardinality) : 0;
    const finalLog10 = pw ? Math.min(result2.guessesLog10, markovLog10 ?? Infinity) : 0;
    const leaked = this.bloom && pw ? this.bloom.has(pw) : null;
    const score = !pw || leaked ? 0 : scoreOf(finalLog10);
    return { result: result2, markovLog10, theoryLog10, finalLog10, score, leaked, truncated };
  }
};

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
function renderVerdict(root, v, hasPassword, bloomState2) {
  clear(root);
  if (!hasPassword) {
    root.append(h("p", { class: "hint empty" }, "Nh\u1EADp m\u1EADt kh\u1EA9u \u0111\u1EC3 xem \u0111\xE1nh gi\xE1. M\u1ECDi ph\xE9p t\xEDnh ch\u1EA1y ngay trong tr\xECnh duy\u1EC7t n\xE0y."));
    return;
  }
  const r = v.result;
  const meter = h(
    "div",
    { class: `meter s${v.score}`, role: "meter", "aria-valuemin": 0, "aria-valuemax": 4, "aria-valuenow": v.score, "aria-label": "\u0110i\u1EC3m \u0111\u1ED9 m\u1EA1nh" },
    ...[0, 1, 2, 3, 4].map((i) => h("i", { class: i <= v.score ? "on" : "" }))
  );
  append(root, [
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
      h("dd", null, bloomState2 === "on" ? v.leaked ? "C\xF3 trong danh s\xE1ch" : "Kh\xF4ng th\u1EA5y trong 10 tri\u1EC7u m\u1EADt kh\u1EA9u" : bloomState2 === "loading" ? "\u0110ang t\u1EA3i\u2026" : "Ch\u01B0a b\u1EADt")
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
  const out = [];
  for (const p of v.result.sequence) {
    const toks = p.type === "bruteforce" ? Array.from({ length: p.j - p.i + 1 }, () => "\u2022") : Array.from(p.token);
    for (const c of toks) out.push(h("span", { class: `ch t-${p.type}`, title: PATTERN_LABEL[p.type] }, c));
  }
  return out;
}

// src/pages/audit.ts
mountNav("audit");
var app = document.getElementById("app");
var input = h("input", { id: "pw", type: "password", autocomplete: "off", autocapitalize: "off", spellcheck: "false", "aria-describedby": "pw-help", placeholder: "G\xF5 ho\u1EB7c d\xE1n m\u1EADt kh\u1EA9u c\u1EA7n ki\u1EC3m tra" });
var show = h("button", { type: "button", class: "ghost", "aria-pressed": "false", onclick: () => {
  const on = input.type === "password";
  input.type = on ? "text" : "password";
  show.textContent = on ? "\u1EA8n" : "Hi\u1EC7n";
  show.setAttribute("aria-pressed", String(on));
} }, "Hi\u1EC7n");
var result = h("div", { id: "result", "aria-live": "polite" });
var netBadge = h("span", { class: "badge net" }, "Y\xEAu c\u1EA7u m\u1EA1ng khi g\xF5: 0");
var bloomBtn = h("button", { type: "button", class: "primary" }, "B\u1EADt ki\u1EC3m tra r\xF2 r\u1EC9 (t\u1EA3i 20 MB m\u1ED9t l\u1EA7n)");
var bloomMsg = h("span", { class: "hint" }, "");
var suggestion = h("div", { "aria-live": "polite" });
var words = [];
function use(x) {
  input.value = x;
  refresh();
  input.focus();
}
var suggestBtn = h("button", { type: "button", class: "ghost", onclick: async () => {
  try {
    if (!words.length) words = await loadWordlist(webEnv);
    const p = generatePassphrase(words, { words: 5, capitalize: true, addDigit: true });
    const bits = passphraseEntropyBits(words, { words: 5, addDigit: true });
    suggestion.replaceChildren(
      h("output", { class: "gen-out" }, p),
      h("p", { class: "hint" }, `C\u1EE5m 5 \xE2m ti\u1EBFt ng\u1EABu nhi\xEAn, kho\u1EA3ng ${Math.round(bits)} bit. H\xE3y t\u1EA1o c\u1EE5m c\u1EE7a ri\xEAng b\u1EA1n, \u0111\u1EEBng chia s\u1EBB.`),
      h("button", { type: "button", class: "ghost", onclick: () => use(p) }, "Ch\u1EA5m th\u1EED c\u1EE5m n\xE0y")
    );
  } catch (e) {
    suggestion.replaceChildren(h("div", { class: "alert" }, String(e)));
  }
} }, "\u2728 G\u1EE3i \xFD m\u1EADt kh\u1EA9u m\u1EA1nh, d\u1EC5 nh\u1EDB");
var printBtn = h("button", { type: "button", class: "ghost", onclick: () => window.print() }, "\u{1F5A8} In / l\u01B0u PDF k\u1EBFt qu\u1EA3 (kh\xF4ng k\xE8m m\u1EADt kh\u1EA9u)");
var engine = null;
var bloomState = "off";
app.append(
  h(
    "section",
    { class: "hero-s" },
    h("h1", null, "Ki\u1EC3m tra m\u1EADt kh\u1EA9u ", h("span", null, "ho\xE0n to\xE0n tr\xEAn m\xE1y b\u1EA1n")),
    h("p", { class: "lede" }, "Ph\xE1t hi\u1EC7n t\u1EEB \u0111i\u1EC3n, thay k\xFD t\u1EF1 ki\u1EC3u a\u2192@, d\xE3y ph\xEDm, ng\xE0y th\xE1ng, l\u1EB7p/d\xE3y; \u01B0\u1EDBc l\u01B0\u1EE3ng s\u1ED1 l\u1EA7n \u0111o\xE1n b\u1EB1ng quy ho\u1EA1ch \u0111\u1ED9ng (F3) v\xE0 m\xF4 h\xECnh Markov + Monte Carlo (F5); tra 10 tri\u1EC7u m\u1EADt kh\u1EA9u \u0111\xE3 l\u1ED9 b\u1EB1ng b\u1ED9 l\u1ECDc Bloom (F6). M\u1EADt kh\u1EA9u kh\xF4ng r\u1EDDi kh\u1ECFi tr\xECnh duy\u1EC7t.")
  ),
  h(
    "section",
    { class: "card" },
    h("label", { for: "pw", class: "lbl" }, "M\u1EADt kh\u1EA9u"),
    h("div", { class: "pw-row" }, input, show),
    h("p", { id: "pw-help", class: "hint" }, "Kh\xF4ng c\xF3 y\xEAu c\u1EA7u m\u1EA1ng n\xE0o ch\u1EE9a m\u1EADt kh\u1EA9u. B\u1ED9 \u0111\u1EBFm b\xEAn d\u01B0\u1EDBi \u0111o tr\u1EF1c ti\u1EBFp s\u1ED1 y\xEAu c\u1EA7u t\xE0i nguy\xEAn k\u1EC3 t\u1EEB l\xFAc b\u1EA1n b\u1EAFt \u0111\u1EA7u g\xF5.", " ", netBadge),
    h(
      "div",
      { class: "inline ex" },
      h("span", { class: "hint" }, "Th\u1EED v\xED d\u1EE5:"),
      ...["123456", "P@ssw0rd", "matkhau2026", "qwerty!@#"].map((x) => h("button", { type: "button", class: "ghost chip", onclick: () => use(x) }, x))
    ),
    h("div", { class: "inline" }, bloomBtn, bloomMsg),
    h("div", { class: "inline" }, suggestBtn, printBtn),
    suggestion
  ),
  h("section", { class: "card", id: "out" }, result)
);
var TIPS = {
  dictionary: "C\xF3 t\u1EEB ho\u1EB7c m\u1EADt kh\u1EA9u ph\u1ED5 bi\u1EBFn.",
  leet: "Thay a\u2192@, o\u21920 h\u1EA7u nh\u01B0 kh\xF4ng gi\xFAp \xEDch.",
  keyboard: "C\xF3 d\xE3y ph\xEDm li\u1EC1n nhau.",
  date: "C\xF3 ng\xE0y th\xE1ng ho\u1EB7c n\u0103m.",
  repeat: "C\xF3 \u0111o\u1EA1n l\u1EB7p l\u1EA1i.",
  sequence: "C\xF3 d\xE3y li\xEAn ti\u1EBFp nh\u01B0 123, abc."
};
function advice(score, leaked, vn, types) {
  const tips = [
    leaked ? "M\u1EADt kh\u1EA9u \u0111\xE3 b\u1ECB l\u1ED9, h\xE3y b\u1ECF h\u1EB3n." : "",
    vn.length ? `D\u1EF1a tr\xEAn ${vn.join(", ")}: ng\u01B0\u1EDDi quen c\xF3 th\u1EC3 \u0111o\xE1n ra.` : "",
    ...[...new Set(types)].map((t) => TIPS[t] ?? ""),
    input.value.length < 15 ? "N\xEAn d\xE0i t\u1EEB 15 k\xFD t\u1EF1 tr\u1EDF l\xEAn." : ""
  ].filter(Boolean);
  if (!tips.length && score >= 4) return h("p", { class: "hint" }, "Ch\u01B0a ph\xE1t hi\u1EC7n \u0111i\u1EC3m y\u1EBFu r\xF5 r\xE0ng. \u0110\u1EEBng d\xF9ng l\u1EA1i m\u1EADt kh\u1EA9u n\xE0y \u1EDF n\u01A1i kh\xE1c.");
  return h("div", { class: "alert" }, h("strong", null, "C\xE1ch c\u1EA3i thi\u1EC7n"), h("ul", null, ...tips.map((t) => h("li", null, t))));
}
var baseline = -1;
var reqCount = () => performance.getEntriesByType("resource").length;
function refresh() {
  if (!engine) return;
  if (baseline < 0 && input.value) baseline = reqCount();
  const v = engine.run(input.value);
  const vn = vnCheck(input.value);
  v.score = Math.min(v.score, vn.cap);
  renderVerdict(result, v, input.value.length > 0, bloomState);
  if (input.value) result.prepend(advice(v.score, v.leaked === true, vn.kinds, v.result.sequence.map((p) => p.type)));
  if (baseline >= 0) netBadge.textContent = `Y\xEAu c\u1EA7u m\u1EA1ng t\u1EEB l\xFAc b\u1EAFt \u0111\u1EA7u g\xF5: ${Math.max(0, reqCount() - baseline - (bloomState === "loading" ? 1 : 0))}`;
}
input.addEventListener("input", refresh);
result.append(h("p", { class: "hint empty" }, "\u0110ang n\u1EA1p t\u1EEB \u0111i\u1EC3n v\xE0 m\xF4 h\xECnh (\u2248 2 MB)\u2026"));
Promise.all([loadAudit(webEnv), loadMarkov(webEnv)]).then(([data, markov]) => {
  engine = new AnalysisEngine(data, markov);
  refresh();
}).catch((e) => {
  result.replaceChildren(h("div", { class: "alert" }, `Kh\xF4ng n\u1EA1p \u0111\u01B0\u1EE3c d\u1EEF li\u1EC7u: ${String(e)}`));
});
bloomBtn.addEventListener("click", async () => {
  bloomBtn.disabled = true;
  bloomState = "loading";
  try {
    const b = await loadBloom(webEnv, (f) => {
      bloomMsg.textContent = `\u0110ang t\u1EA3i\u2026 ${(f * 100).toFixed(0)}%`;
    });
    if (engine) engine.bloom = b;
    bloomState = "on";
    bloomMsg.textContent = `\u0110\xE3 t\u1EA3i: n = ${b.n.toLocaleString("vi-VN")} m\u1EADt kh\u1EA9u, k = ${b.k}, x\xE1c su\u1EA5t d\u01B0\u01A1ng t\xEDnh gi\u1EA3 \u2248 ${(b.fprFromFill() * 100).toFixed(3)}%.`;
    baseline = input.value ? reqCount() : -1;
  } catch (e) {
    bloomState = "off";
    bloomBtn.disabled = false;
    bloomMsg.textContent = `L\u1ED7i: ${String(e)}`;
  }
  refresh();
});
