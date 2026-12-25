import {
  crackTimeText,
  loadAudit,
  loadWordlist,
  stripMarks,
  webEnv
} from "./chunk-EC5GZ4AC.js";
import {
  clear,
  fmtBig,
  fmtBits,
  h,
  mountNav
} from "./chunk-RPQBG3XR.js";

// src/passphrase.ts
function secureRandBelow(n) {
  if (!Number.isInteger(n) || n < 1 || n > 2 ** 32) throw new RangeError("n ph\u1EA3i trong 1..2^32");
  const limit = Math.floor(2 ** 32 / n) * n;
  const buf = new Uint32Array(1);
  for (; ; ) {
    crypto.getRandomValues(buf);
    if (buf[0] < limit) return buf[0] % n;
  }
}
var upperFirst = (w) => {
  const cps = Array.from(w);
  return (cps[0] ?? "").toUpperCase() + cps.slice(1).join("");
};
function assemblePassphrase(wl, indices, o = {}, digit = 0, pos = 0) {
  let out = indices.map((i) => wl[i]);
  if (o.stripDiacritics) out = out.map(stripMarks);
  if (o.capitalize) out = out.map(upperFirst);
  if (o.addDigit) out.splice(pos, 0, String(digit));
  return out.join(o.sep ?? "-");
}
function generatePassphrase(wl, o = {}, rand = secureRandBelow) {
  const n = o.words ?? 5;
  if (!Number.isInteger(n) || n < 1 || n > 32) throw new RangeError("s\u1ED1 t\u1EEB ph\u1EA3i trong 1..32");
  const idx = Array.from({ length: n }, () => rand(wl.length));
  const pos = o.addDigit ? rand(n + 1) : 0;
  const digit = o.addDigit ? rand(10) : 0;
  return assemblePassphrase(wl, idx, o, digit, pos);
}
function passphraseEntropyBits(wl, o = {}) {
  const n = o.words ?? 5;
  let per = Math.log2(wl.length);
  if (o.stripDiacritics) {
    const c = /* @__PURE__ */ new Map();
    for (const w of wl) c.set(stripMarks(w), (c.get(stripMarks(w)) ?? 0) + 1);
    per = 0;
    for (const v of c.values()) per -= v / wl.length * Math.log2(v / wl.length);
  }
  return n * per + (o.addDigit ? Math.log2(10) + Math.log2(n + 1) : 0);
}
var CLASSES = {
  lower: "abcdefghijklmnopqrstuvwxyz",
  upper: "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
  digit: "0123456789",
  symbol: "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"
};
function generatePassword(length, classes, required = classes, rand = secureRandBelow) {
  const sigma = [...new Set(classes.flatMap((c) => [...CLASSES[c]]))];
  if (!sigma.length || required.length > length) throw new RangeError("tham s\u1ED1 kh\xF4ng h\u1EE3p l\u1EC7");
  for (let tries = 1; tries <= 1e5; tries++) {
    const chars = Array.from({ length }, () => sigma[rand(sigma.length)]);
    if (required.every((c) => chars.some((ch) => CLASSES[c].includes(ch)))) return { password: chars.join(""), tries };
  }
  throw new Error("kh\xF4ng t\xECm \u0111\u01B0\u1EE3c m\u1EABu tho\u1EA3 ch\xEDnh s\xE1ch (x\xE1c su\u1EA5t ch\u1EA5p nh\u1EADn qu\xE1 nh\u1ECF)");
}

// src/ui/ie.ts
function countRequired(sigma, requiredSizes, length) {
  const m = requiredSizes.length;
  let total = 0n;
  for (let mask = 0; mask < 1 << m; mask++) {
    let removed = 0;
    let bits = 0;
    for (let j = 0; j < m; j++) if (mask >> j & 1) {
      removed += requiredSizes[j];
      bits++;
    }
    const term = BigInt(sigma - removed) ** BigInt(length);
    total += bits % 2 === 0 ? term : -term;
  }
  return total;
}
function log2Big(x) {
  if (x <= 0n) return -Infinity;
  const s = x.toString(2);
  const top = s.length > 52 ? s.slice(0, 52) : s;
  return Math.log2(parseInt(top, 2)) + (s.length - top.length);
}

// src/pages/generate.ts
mountNav("generate");
var app = document.getElementById("app");
var words = [];
var auditData = null;
function copyBtn(get) {
  const b = h("button", { type: "button", class: "ghost", onclick: async () => {
    try {
      await navigator.clipboard.writeText(get());
      b.textContent = "\u0110\xE3 ch\xE9p \u2713";
      setTimeout(() => b.textContent = "Ch\xE9p", 1500);
    } catch {
      b.textContent = "Kh\xF4ng ch\xE9p \u0111\u01B0\u1EE3c";
    }
  } }, "Ch\xE9p");
  return b;
}
var field = (label, ctl, id) => h("div", { class: "field" }, h("label", { for: id }, label), ctl);
function passphraseCard() {
  const n = h("input", { id: "pp-n", type: "number", min: 3, max: 12, value: 5 });
  const sep = h("select", { id: "pp-sep" }, ...[["-", "g\u1EA1ch n\u1ED1i (-)"], [" ", "d\u1EA5u c\xE1ch"], [".", "d\u1EA5u ch\u1EA5m (.)"], ["_", "g\u1EA1ch d\u01B0\u1EDBi (_)"]].map(([v, t]) => h("option", { value: v }, t)));
  const cap = h("input", { id: "pp-cap", type: "checkbox" });
  const dig = h("input", { id: "pp-dig", type: "checkbox" });
  const strip = h("input", { id: "pp-strip", type: "checkbox" });
  const out = h("output", { class: "gen-out", "aria-live": "polite" }, "\u2026");
  const info = h("div", { class: "kv-wrap" });
  const run = () => {
    if (!words.length) return;
    const opts = { words: Math.min(12, Math.max(1, Number(n.value) || 5)), sep: sep.value, capitalize: cap.checked, addDigit: dig.checked, stripDiacritics: strip.checked };
    const p = generatePassphrase(words, opts);
    out.textContent = p;
    const bits = passphraseEntropyBits(words, opts);
    const log10 = bits * Math.LN2 / Math.LN10;
    clear(info);
    info.append(h(
      "dl",
      { class: "kv" },
      h("dt", null, "Entropy"),
      h("dd", null, `${bits.toFixed(1).replace(".", ",")} bit`),
      h("dt", null, "S\u1ED1 kh\u1EA3 n\u0103ng"),
      h("dd", null, `\u2248 10^${log10.toFixed(1).replace(".", ",")}`),
      h("dt", null, "D\xF2 v\xE9t c\u1EA1n \u1EDF 10\xB9\u2070 l\u1EA7n/gi\xE2y (trung b\xECnh)"),
      h("dd", null, crackTimeText(log10 + Math.log10(0.5), 1e10))
    ));
    if (opts.stripDiacritics) info.append(h("p", { class: "hint" }, "B\u1ECF d\u1EA5u l\xE0m nhi\u1EC1u \xE2m ti\u1EBFt tr\xF9ng d\u1EA1ng kh\xF4ng d\u1EA5u n\xEAn entropy th\u1EF1c th\u1EA5p h\u01A1n n\xD712 bit \u2014 con s\u1ED1 tr\xEAn \u0111\xE3 t\xEDnh \u0111\xFAng (entropy Shannon c\u1EE7a ph\xE2n ph\u1ED1i kh\xF4ng d\u1EA5u)."));
  };
  for (const c of [n, sep, cap, dig, strip]) c.addEventListener("input", run);
  const btn = h("button", { type: "button", class: "primary", onclick: run }, "Sinh c\u1EE5m m\u1EDBi");
  queueMicrotask(() => {
    run();
  });
  return h(
    "section",
    { class: "card" },
    h("h2", null, "C\u1EE5m m\u1EADt kh\u1EA9u ti\u1EBFng Vi\u1EC7t ", h("span", { class: "badge" }, "F4")),
    h("p", { class: "hint" }, "Ch\u1ECDn \u0111\u1EC1u n \xE2m ti\u1EBFt t\u1EEB danh s\xE1ch 4096 = 2\xB9\xB2 \xE2m ti\u1EBFt (ch\u1ECDn t\u1EEB Viet74K/Viet11K), d\xF9ng b\u1ED9 sinh ng\u1EABu nhi\xEAn m\u1EADt m\xE3 c\u1EE7a tr\xECnh duy\u1EC7t (crypto.getRandomValues, lo\u1EA1i b\u1ECF ph\u1EA7n d\u01B0 n\xEAn kh\xF4ng ch\u1EC7ch). M\u1ED7i \xE2m ti\u1EBFt \u0111\xF3ng g\xF3p \u0111\xFAng 12 bit."),
    h(
      "div",
      { class: "grid3" },
      field("S\u1ED1 \xE2m ti\u1EBFt", n, "pp-n"),
      field("D\u1EA5u ng\u0103n", sep, "pp-sep"),
      h(
        "div",
        { class: "checks" },
        h("label", null, cap, " Vi\u1EBFt hoa ch\u1EEF \u0111\u1EA7u"),
        h("label", null, dig, " Th\xEAm m\u1ED9t ch\u1EEF s\u1ED1"),
        h("label", null, strip, " B\u1ECF d\u1EA5u (d\u1EC5 g\xF5)")
      )
    ),
    h("div", { class: "row-gen" }, out, copyBtn(() => out.textContent ?? ""), btn),
    info
  );
}
function passwordCard() {
  const len = h("input", { id: "pw-len", type: "range", min: 8, max: 64, value: 16 });
  const lenv = h("output", { for: "pw-len" }, "16");
  const checks = Object.keys(CLASSES).map((k) => ({ k, el: h("input", { type: "checkbox", checked: true, id: `cls-${k}` }) }));
  const names = { lower: "ch\u1EEF th\u01B0\u1EDDng (26)", upper: "ch\u1EEF hoa (26)", digit: "ch\u1EEF s\u1ED1 (10)", symbol: "k\xFD hi\u1EC7u (32)" };
  const out = h("output", { class: "gen-out", "aria-live": "polite" }, "\u2026");
  const info = h("div");
  const run = () => {
    const on = checks.filter((c) => c.el.checked).map((c) => c.k);
    clear(info);
    if (!on.length) {
      out.textContent = "H\xE3y ch\u1ECDn \xEDt nh\u1EA5t m\u1ED9t l\u1EDBp k\xFD t\u1EF1.";
      return;
    }
    const length = Number(len.value);
    lenv.textContent = String(length);
    try {
      const { password, tries } = generatePassword(length, on);
      out.textContent = password;
      const sizes = on.map((k) => CLASSES[k].length);
      const sigma = sizes.reduce((a, b) => a + b, 0);
      const N = countRequired(sigma, sizes, length);
      const bits = log2Big(N);
      const lg = bits * Math.LN2 / Math.LN10;
      info.append(
        h(
          "dl",
          { class: "kv" },
          h("dt", null, "|\u03A3| (s\u1ED1 k\xFD t\u1EF1 kh\u1EA3 d\u0129)"),
          h("dd", null, String(sigma)),
          h("dt", null, "S\u1ED1 m\u1EADt kh\u1EA9u tho\u1EA3 ch\xEDnh s\xE1ch N(\u2113) (b\xF9 tr\u1EEB, ch\xEDnh x\xE1c)"),
          h("dd", { class: "mono wrap" }, fmtBig(N)),
          h("dt", null, "Entropy log\u2082 N(\u2113)"),
          h("dd", null, fmtBits(lg)),
          h("dt", null, "S\u1ED1 l\u1EA7n th\u1EED c\u1EE7a l\u1EA5y m\u1EABu lo\u1EA1i b\u1ECF"),
          h("dd", null, String(tries))
        ),
        h("p", { class: "hint" }, "Ph\xE2n ph\u1ED1i \u0111\u1EC1u tr\xEAn t\u1EADp N(\u2113): ch\u1ECDn \u0111\u1EC1u t\u1EEB \u03A3^\u2113 r\u1ED3i lo\u1EA1i n\u1EBFu thi\u1EBFu l\u1EDBp b\u1EAFt bu\u1ED9c \u2014 m\u1ECDi m\u1EADt kh\u1EA9u tho\u1EA3 ch\xEDnh s\xE1ch c\xF3 x\xE1c su\u1EA5t nh\u01B0 nhau (ch\u1EE9ng minh \u1EDF docs/proofs_passphrase.md).")
      );
    } catch (e) {
      out.textContent = String(e);
    }
  };
  len.addEventListener("input", run);
  for (const c of checks) c.el.addEventListener("input", run);
  queueMicrotask(run);
  return h(
    "section",
    { class: "card" },
    h("h2", null, "M\u1EADt kh\u1EA9u ng\u1EABu nhi\xEAn \u0111\u1EC1u theo ch\xEDnh s\xE1ch ", h("span", { class: "badge" }, "F4")),
    h("p", { class: "hint" }, "M\u1ED7i l\u1EDBp \u0111\u01B0\u1EE3c ch\u1ECDn l\xE0 l\u1EDBp b\u1EAFt bu\u1ED9c (m\u1EADt kh\u1EA9u ch\u1EE9a \xEDt nh\u1EA5t m\u1ED9t k\xFD t\u1EF1 m\u1ED7i l\u1EDBp). S\u1ED1 m\u1EADt kh\u1EA9u h\u1EE3p l\u1EC7 t\xEDnh b\u1EB1ng nguy\xEAn l\xFD b\xF9 tr\u1EEB ngay trong tr\xECnh duy\u1EC7t."),
    h("div", { class: "field" }, h("label", { for: "pw-len" }, "\u0110\u1ED9 d\xE0i ", lenv), len),
    h("div", { class: "checks inline" }, ...checks.map((c) => h("label", null, c.el, ` ${names[c.k]}`))),
    h("div", { class: "row-gen" }, out, copyBtn(() => out.textContent ?? ""), h("button", { type: "button", class: "primary", onclick: run }, "Sinh m\u1EADt kh\u1EA9u m\u1EDBi")),
    info
  );
}
app.append(
  h(
    "section",
    { class: "hero-s" },
    h("h1", null, "Sinh m\u1EADt kh\u1EA9u ", h("span", null, "ng\u1EABu nhi\xEAn v\xE0 kh\xF4ng ch\u1EC7ch")),
    h("p", { class: "lede" }, "M\u1ECDi gi\xE1 tr\u1ECB \u0111\u01B0\u1EE3c sinh trong tr\xECnh duy\u1EC7t c\u1EE7a b\u1EA1n, kh\xF4ng g\u1EEDi \u0111i \u0111\xE2u v\xE0 kh\xF4ng l\u01B0u l\u1EA1i.")
  )
);
Promise.all([loadWordlist(webEnv), loadAudit(webEnv)]).then(([w, a]) => {
  words = w;
  auditData = a;
  app.append(passphraseCard(), passwordCard());
}).catch((e) => app.append(h("div", { class: "alert" }, `Kh\xF4ng n\u1EA1p \u0111\u01B0\u1EE3c d\u1EEF li\u1EC7u: ${String(e)}`)));
