// src/murmur3.ts
var SEED1 = 0;
var SEED2 = 2538058380;
function murmur3_32(key, seed) {
  const c1 = 3432918353;
  const c2 = 461845907;
  let h = seed >>> 0;
  const nblocks = key.length >>> 2;
  for (let b = 0; b < nblocks; b++) {
    const o = b << 2;
    let k = (key[o] | key[o + 1] << 8 | key[o + 2] << 16 | key[o + 3] << 24) >>> 0;
    k = Math.imul(k, c1);
    k = (k << 15 | k >>> 17) >>> 0;
    k = Math.imul(k, c2);
    h = (h ^ k) >>> 0;
    h = (h << 13 | h >>> 19) >>> 0;
    h = Math.imul(h, 5) + 3864292196 >>> 0;
  }
  const tail = nblocks << 2;
  const rem = key.length & 3;
  if (rem) {
    let k1 = 0;
    if (rem === 3) k1 ^= key[tail + 2] << 16;
    if (rem >= 2) k1 ^= key[tail + 1] << 8;
    k1 ^= key[tail];
    k1 = Math.imul(k1 >>> 0, c1);
    k1 = (k1 << 15 | k1 >>> 17) >>> 0;
    k1 = Math.imul(k1, c2);
    h = (h ^ k1) >>> 0;
  }
  h = (h ^ key.length) >>> 0;
  h ^= h >>> 16;
  h = Math.imul(h, 2246822507) >>> 0;
  h ^= h >>> 13;
  h = Math.imul(h, 3266489909) >>> 0;
  h ^= h >>> 16;
  return h >>> 0;
}

// src/bloom.ts
var HEADER_SIZE = 32;
var enc = new TextEncoder();
var BloomFormatError = class extends Error {
};
var Bloom = class _Bloom {
  constructor(m, k, n, bits) {
    this.m = m;
    this.k = k;
    this.n = n;
    this.bits = bits;
  }
  static fromBuffer(buf) {
    const u8 = buf instanceof Uint8Array ? buf : new Uint8Array(buf);
    if (u8.length < HEADER_SIZE) throw new BloomFormatError("t\u1EC7p qu\xE1 ng\u1EAFn");
    const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    if (String.fromCharCode(u8[0], u8[1], u8[2], u8[3]) !== "PABF") throw new BloomFormatError("sai magic");
    if (dv.getUint8(4) !== 1) throw new BloomFormatError("phi\xEAn b\u1EA3n kh\xF4ng h\u1ED7 tr\u1EE3");
    const k = dv.getUint8(5);
    const m = Number(dv.getBigUint64(8, true));
    const n = Number(dv.getBigUint64(16, true));
    if (dv.getUint32(24, true) !== 1) throw new BloomFormatError("hash_id kh\xF4ng h\u1ED7 tr\u1EE3");
    if (k < 1 || k > 32 || m < 1 || m >= 2 ** 32) throw new BloomFormatError("tham s\u1ED1 m/k kh\xF4ng h\u1EE3p l\u1EC7");
    const size = Math.ceil(m / 8);
    if (u8.length !== HEADER_SIZE + size) throw new BloomFormatError("\u0111\u1ED9 d\xE0i m\u1EA3ng bit kh\xF4ng kh\u1EDBp");
    return new _Bloom(m, k, n, u8.subarray(HEADER_SIZE));
  }
  /** Vị trí bit thứ i = (h1 + i·h2) mod m; mọi số trung gian < 2^53 nên dùng Number chính xác. */
  positions(key) {
    const h1 = murmur3_32(key, SEED1);
    const h2 = murmur3_32(key, SEED2);
    const out = [];
    for (let i = 0; i < this.k; i++) out.push((h1 + i * h2) % this.m);
    return out;
  }
  hasBytes(key) {
    const h1 = murmur3_32(key, SEED1);
    const h2 = murmur3_32(key, SEED2);
    for (let i = 0; i < this.k; i++) {
      const pos = (h1 + i * h2) % this.m;
      if ((this.bits[Math.floor(pos / 8)] >> (pos & 7) & 1) === 0) return false;
    }
    return true;
  }
  /** Mật khẩu có (có thể) nằm trong danh sách? false là chắc chắn không; true có xác suất dương tính giả ≈ fpr(). */
  has(password) {
    return this.hasBytes(enc.encode(password));
  }
  fillRatio() {
    let ones = 0;
    for (let i = 0; i < this.bits.length; i++) {
      let v = this.bits[i];
      while (v) {
        v &= v - 1;
        ones++;
      }
    }
    return ones / this.m;
  }
  /** Xác suất dương tính giả lý thuyết (1 − e^{−kn/m})^k. */
  theoreticalFpr() {
    return (1 - Math.exp(-this.k * this.n / this.m)) ** this.k;
  }
  /** Xác suất dương tính giả *đo được* từ độ lấp đầy: (số bit 1 / m)^k. */
  fprFromFill() {
    return this.fillRatio() ** this.k;
  }
};

// src/aho.ts
function foldChar(ch) {
  const low = ch.toLowerCase();
  return cpLen(low) === 1 ? low : ch;
}
function foldText(s) {
  let out = "";
  for (const c of s) out += foldChar(c);
  return out;
}
function cpLen(s) {
  let n = 0;
  for (const _ of s) n++;
  return n;
}
var AhoCorasick = class {
  constructor(patterns, casefold = false) {
    this.patterns = patterns;
    this.casefold = casefold;
    patterns.forEach((p, idx) => {
      if (p === "") return;
      let node = 0;
      for (const ch of casefold ? foldText(p) : p) {
        let nxt = this.goto[node].get(ch);
        if (nxt === void 0) {
          nxt = this.goto.length;
          this.goto.push(/* @__PURE__ */ new Map());
          this.fail.push(0);
          this.ending.push([]);
          this.dictLink.push(0);
          this.goto[node].set(ch, nxt);
        }
        node = nxt;
      }
      this.ending[node].push(idx);
    });
    const queue = [];
    for (const child of this.goto[0].values()) queue.push(child);
    for (let qi = 0; qi < queue.length; qi++) {
      const u = queue[qi];
      for (const [ch, v] of this.goto[u]) {
        let f2 = this.fail[u];
        while (f2 !== 0 && !this.goto[f2].has(ch)) f2 = this.fail[f2];
        const t = this.goto[f2].get(ch);
        this.fail[v] = t !== void 0 && t !== v ? t : 0;
        queue.push(v);
      }
      const f = this.fail[u];
      this.dictLink[u] = this.ending[f].length ? f : this.dictLink[f];
    }
  }
  goto = [/* @__PURE__ */ new Map()];
  fail = [0];
  ending = [[]];
  dictLink = [0];
  /** Mọi lần xuất hiện (kể cả chồng lấn/lồng nhau) của mọi mẫu trong dãy code point `text`. */
  findAll(text) {
    const out = [];
    let s = 0;
    for (let pos = 0; pos < text.length; pos++) {
      const ch = this.casefold ? foldChar(text[pos]) : text[pos];
      while (s !== 0 && !this.goto[s].has(ch)) s = this.fail[s];
      s = this.goto[s].get(ch) ?? 0;
      for (let u = this.ending[s].length ? s : this.dictLink[s]; u !== 0; u = this.dictLink[u]) {
        for (const idx of this.ending[u]) {
          const p = this.patterns[idx];
          out.push({ start: pos + 1 - cpLen(p), endExclusive: pos + 1, pattern: p, index: idx });
        }
      }
    }
    return out;
  }
};

// src/audit.ts
var REF_YEAR = 2026;
var LMAX = 16;
var PENALTY_LOG10 = 4;
var MIN_TOKEN = 3;
var SCORE_BOUNDS = [3, 6, 8, 10];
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
function combF(n, k) {
  if (k < 0 || k > n) return 0;
  k = Math.min(k, n - k);
  let r = 1;
  for (let i = 1; i <= k; i++) r = r * (n - k + i) / i;
  return r;
}
function log10Add(a, b) {
  const [hi, lo] = a >= b ? [a, b] : [b, a];
  return hi + Math.log10(1 + 10 ** (lo - hi));
}
var LOGFACT = [0, 0];
function log10Factorial(n) {
  while (LOGFACT.length <= n) LOGFACT.push(LOGFACT[LOGFACT.length - 1] + Math.log10(LOGFACT.length));
  return LOGFACT[n];
}
function stripMarks(s) {
  const d = s.normalize("NFD").replace(/đ/g, "d").replace(/Đ/g, "D");
  return d.replace(/\p{Mn}/gu, "").normalize("NFC");
}
var isDigit = (c) => c >= "0" && c <= "9" && c.length === 1;
var isAsciiAlnum = (c) => c.length === 1 && (c >= "0" && c <= "9" || c >= "a" && c <= "z" || c >= "A" && c <= "Z");
var isLetter = (c) => /^\p{L}$/u.test(c);
function caseMult(token) {
  const letters = token.filter(isLetter);
  const up = letters.filter((c) => c !== foldChar(c)).length;
  const lo = letters.length - up;
  if (up === 0) return 1;
  const t0 = token[0];
  if (up === 1 && t0 !== foldChar(t0) || lo === 0) return 2;
  let s = 0;
  for (let i = 1; i <= Math.min(up, lo); i++) s += combF(up + lo, i);
  return Math.max(2, s);
}
function cardinality(chars) {
  let c = 0;
  if (chars.some((ch) => ch >= "a" && ch <= "z")) c += 26;
  if (chars.some((ch) => ch >= "A" && ch <= "Z")) c += 26;
  if (chars.some(isDigit)) c += 10;
  if (chars.some((ch) => ch.charCodeAt(0) < 128 && !isAsciiAlnum(ch))) c += 33;
  if (chars.some((ch) => ch.codePointAt(0) >= 128)) c += 100;
  return Math.max(c, 1);
}
var SubstringScan = class {
  words = /* @__PURE__ */ new Set();
  longest = 0;
  constructor(patterns) {
    for (const p of patterns) {
      const n = cpLen(p);
      if (n < MIN_TOKEN) continue;
      this.words.add(p);
      if (n > this.longest) this.longest = n;
    }
  }
  findAll(text) {
    const out = [];
    const low = text.map((c) => foldText(c));
    for (let end = 1; end <= text.length; end++) {
      for (let start = Math.max(0, end - this.longest); start <= end - MIN_TOKEN; start++) {
        const w = low.slice(start, end).join("");
        if (this.words.has(w)) out.push({ start, endExclusive: end, pattern: w, index: 0 });
      }
    }
    return out;
  }
};
function buildAuditData(passwords, english, vietnamese, fast = false) {
  const matcher = (keys) => fast ? new SubstringScan(keys) : new AhoCorasick(keys.filter((w) => cpLen(w) >= MIN_TOKEN), true);
  const dicts = [];
  for (const [name, words] of [["passwords", passwords], ["english", english]]) {
    const rank = /* @__PURE__ */ new Map();
    words.forEach((w, i) => {
      if (!rank.has(w)) rank.set(w, i + 1);
    });
    dicts.push({ name, ac: matcher([...rank.keys()]), rank });
  }
  const vr = /* @__PURE__ */ new Map();
  vietnamese.forEach((w, i) => {
    if (!vr.has(w)) vr.set(w, i + 1);
  });
  vietnamese.forEach((w, i) => {
    const s = stripMarks(w);
    if (s !== w && (!vr.has(s) || vr.get(s) > i + 1)) vr.set(s, i + 1);
  });
  dicts.push({ name: "vietnamese", ac: matcher([...vr.keys()]), rank: vr });
  return { dictionaries: dicts };
}
function parseWordList(text) {
  return text.split("\n").filter((w) => w !== "");
}
function dictionaryMatches(chars, data) {
  const out = [];
  const rankOf = (d, pat) => d.rank.get(foldText(pat)) ?? d.rank.get(pat);
  for (const d of data.dictionaries) {
    for (const m of d.ac.findAll(chars)) {
      const tok = chars.slice(m.start, m.endExclusive);
      const r = rankOf(d, m.pattern);
      out.push({
        type: "dictionary",
        i: m.start,
        j: m.endExclusive - 1,
        token: tok.join(""),
        guessesLog10: Math.log10(r) + Math.log10(caseMult(tok)),
        extra: { dictionary: d.name, rank: r }
      });
    }
  }
  const folded = chars.map(foldChar);
  for (const [tag, table] of [["a", LEET_A], ["b", LEET_B]]) {
    const un = chars.map((c) => table[foldChar(c)] ?? c);
    if (un.every((c, k) => c === folded[k])) continue;
    for (const d of data.dictionaries) {
      for (const m of d.ac.findAll(un)) {
        const tok = chars.slice(m.start, m.endExclusive);
        let subs = 0;
        for (let k = m.start; k < m.endExclusive; k++) {
          const f = folded[k];
          if (f in table && table[f] !== f) subs++;
        }
        if (subs === 0) continue;
        const r = rankOf(d, m.pattern);
        out.push({
          type: "leet",
          i: m.start,
          j: m.endExclusive - 1,
          token: tok.join(""),
          guessesLog10: Math.log10(r) + Math.log10(caseMult(tok)) + subs * Math.log10(2),
          extra: { dictionary: d.name, rank: r, subs, map: tag }
        });
      }
    }
  }
  return out;
}
function keyboardMatches(chars) {
  const out = [];
  const n = chars.length;
  let i = 0;
  while (i < n - 1) {
    let j = i;
    let turns = 1;
    let lastDir = null;
    while (j + 1 < n && KB.pos.has(chars[j]) && KB.pos.has(chars[j + 1])) {
      const a = KB.pos.get(chars[j]);
      const b = KB.pos.get(chars[j + 1]);
      if (!KB.adj.get(kbKey(a[0], a[1])).has(kbKey(b[0], b[1]))) break;
      const d = [b[0] - a[0], b[1] - a[1]];
      if (lastDir !== null && (d[0] !== lastDir[0] || d[1] !== lastDir[1])) turns++;
      lastDir = d;
      j++;
    }
    if (j - i + 1 >= MIN_TOKEN) {
      const tok = chars.slice(i, j + 1);
      const length = tok.length;
      let total = 0;
      for (let L = 2; L <= length; L++) {
        for (let t = 1; t <= Math.min(turns, L - 1); t++) total += combF(L - 1, t - 1) * KB.keys * KB.avgDeg ** t;
      }
      const shifted = tok.filter((c) => KB.pos.get(c)[2]).length;
      const unshifted = length - shifted;
      if (shifted) {
        if (unshifted === 0) total *= 2;
        else {
          let s = 0;
          for (let k = 1; k <= Math.min(shifted, unshifted); k++) s += combF(length, k);
          total *= Math.max(2, s);
        }
      }
      out.push({ type: "keyboard", i, j, token: tok.join(""), guessesLog10: Math.log10(total), extra: { turns, shifted } });
      i = j;
    } else {
      i = Math.max(j, i + 1);
    }
  }
  return out;
}
var validDate = (day, month) => month >= 1 && month <= 12 && day >= 1 && day <= (month === 2 ? 29 : [4, 6, 9, 11].includes(month) ? 30 : 31);
var yearOf = (s) => {
  const v = parseInt(s, 10);
  return s.length === 4 ? v : v >= 50 ? 1900 + v : 2e3 + v;
};
function dateMatches(chars) {
  const n = chars.length;
  const best = /* @__PURE__ */ new Map();
  const key = (i, j) => i * 1e5 + j;
  const slice = (a, b) => chars.slice(a, b).join("");
  const digits = (a, b) => {
    for (let k = a; k < b; k++) if (!isDigit(chars[k])) return false;
    return true;
  };
  const offer = (i, j, fmt, year, sep) => {
    const g = Math.log10(365 * Math.max(Math.abs(year - REF_YEAR), 20)) + (sep ? Math.log10(4) : 0);
    const cur = best.get(key(i, j));
    if (cur === void 0 || g < cur.g - 1e-12) best.set(key(i, j), { i, j, g, fmt, year, sep });
  };
  for (let i = 0; i < n; i++) {
    if (!isDigit(chars[i])) continue;
    if (i + 4 <= n && digits(i, i + 4)) {
      const y4 = parseInt(slice(i, i + 4), 10);
      if (y4 >= 1900 && y4 <= 2099) {
        const g = Math.log10(Math.max(Math.abs(y4 - REF_YEAR), 20));
        const cur = best.get(key(i, i + 3));
        if (cur === void 0 || g < cur.g) best.set(key(i, i + 3), { i, j: i + 3, g, fmt: "year", year: y4, sep: false });
      }
    }
    for (const ln of [6, 8]) {
      if (i + ln <= n && digits(i, i + ln)) {
        const s = slice(i, i + ln);
        const yl = ln === 6 ? 2 : 4;
        for (const fmt of ["dmy", "mdy", "ymd"]) {
          let dS, mS, yS;
          if (fmt === "ymd") {
            yS = s.slice(0, yl);
            mS = s.slice(yl, yl + 2);
            dS = s.slice(yl + 2, yl + 4);
          } else if (fmt === "dmy") {
            dS = s.slice(0, 2);
            mS = s.slice(2, 4);
            yS = s.slice(4);
          } else {
            dS = s.slice(2, 4);
            mS = s.slice(0, 2);
            yS = s.slice(4);
          }
          if (validDate(parseInt(dS, 10), parseInt(mS, 10))) {
            const y = yearOf(yS);
            if (yS.length === 4 && !(y >= 1900 && y <= 2099)) continue;
            offer(i, i + ln - 1, fmt, y, false);
          }
        }
      }
    }
    for (const l1 of [1, 2, 4]) {
      const p = i + l1;
      if (p >= n || !digits(i, p) || !"-/._ ".includes(chars[p])) continue;
      const sep = chars[p];
      for (const l2 of [1, 2]) {
        const q = p + 1 + l2;
        if (q >= n || !digits(p + 1, q) || chars[q] !== sep) continue;
        for (const l3 of [2, 4]) {
          const e = q + 1 + l3;
          if (e > n || !digits(q + 1, e)) continue;
          const a = slice(i, p), b = slice(p + 1, q), c = slice(q + 1, e);
          if (l1 === 4) {
            if (l3 === 4) continue;
            if (validDate(parseInt(c, 10), parseInt(b, 10)) && parseInt(a, 10) >= 1900 && parseInt(a, 10) <= 2099) {
              offer(i, e - 1, "ymd", parseInt(a, 10), true);
            }
          } else {
            const y = yearOf(c);
            if (l3 === 4 && !(y >= 1900 && y <= 2099)) continue;
            if (validDate(parseInt(a, 10), parseInt(b, 10))) offer(i, e - 1, "dmy", y, true);
            if (validDate(parseInt(b, 10), parseInt(a, 10))) offer(i, e - 1, "mdy", y, true);
          }
        }
      }
    }
  }
  return [...best.values()].sort((x, y) => x.i - y.i || x.j - y.j).map((v) => ({
    type: "date",
    i: v.i,
    j: v.j,
    token: slice(v.i, v.j + 1),
    guessesLog10: v.g,
    extra: { format: v.fmt, year: v.year, separator: v.sep }
  }));
}
function repeatMatches(chars) {
  const out = [];
  const n = chars.length;
  const eq = (a, b, len) => {
    for (let t = 0; t < len; t++) if (chars[a + t] !== chars[b + t]) return false;
    return true;
  };
  for (let i = 0; i < n; i++) {
    for (let u = 1; u <= Math.floor((n - i) / 2); u++) {
      if (!eq(i, i + u, u)) continue;
      let k = 2;
      while (i + (k + 1) * u <= n && eq(i + (k - 1) * u, i + k * u, u)) k++;
      const unit = chars.slice(i, i + u);
      const g = u * Math.log10(cardinality(unit)) + Math.log10(k);
      out.push({ type: "repeat", i, j: i + u * k - 1, token: chars.slice(i, i + u * k).join(""), guessesLog10: g, extra: { unit: unit.join(""), times: k } });
      break;
    }
  }
  return out.filter((p) => p.j - p.i + 1 >= MIN_TOKEN);
}
function sequenceMatches(chars) {
  const out = [];
  const n = chars.length;
  let i = 0;
  const ord = (c) => c.codePointAt(0);
  while (i < n - 1) {
    if (!isAsciiAlnum(chars[i])) {
      i++;
      continue;
    }
    const delta = isAsciiAlnum(chars[i + 1]) ? ord(chars[i + 1]) - ord(chars[i]) : 0;
    if (!(Math.abs(delta) >= 1 && Math.abs(delta) <= 5)) {
      i++;
      continue;
    }
    let j = i + 1;
    while (j + 1 < n && isAsciiAlnum(chars[j + 1]) && ord(chars[j + 1]) - ord(chars[j]) === delta) j++;
    if (j - i + 1 >= MIN_TOKEN) {
      const first = chars[i];
      let base = "azAZ019".includes(first) ? 4 : isDigit(first) ? 10 : 26;
      if (delta < 0) base *= 2;
      out.push({ type: "sequence", i, j, token: chars.slice(i, j + 1).join(""), guessesLog10: Math.log10(base * (j - i + 1)), extra: { step: delta } });
    }
    i = j;
  }
  return out;
}
function bestCover(n, cands, card) {
  if (n === 0) return { total: 0, seq: [] };
  const INF = Infinity;
  const bf = Math.log10(card);
  const ends = Array.from({ length: n }, () => []);
  for (const p of cands) ends[p.j].push(p);
  const W = LMAX + 1;
  const opt = new Float64Array((n + 1) * W).fill(INF);
  const bfv = new Float64Array((n + 1) * W).fill(INF);
  const backPat = new Array((n + 1) * W).fill(null);
  const bfNew = new Uint8Array((n + 1) * W);
  opt[0] = 0;
  for (let k2 = 1; k2 <= n; k2++) {
    for (let l2 = 1; l2 <= LMAX; l2++) {
      const a = opt[(k2 - 1) * W + l2 - 1] + bf;
      const b = bfv[(k2 - 1) * W + l2] + bf;
      const id = k2 * W + l2;
      if (a <= b) {
        bfv[id] = a;
        bfNew[id] = 1;
      } else {
        bfv[id] = b;
        bfNew[id] = 0;
      }
      let best = bfv[id];
      let pat = null;
      for (const p of ends[k2 - 1]) {
        const v = opt[p.i * W + l2 - 1] + p.guessesLog10;
        if (v < best - 1e-12) {
          best = v;
          pat = p;
        }
      }
      opt[id] = best;
      backPat[id] = pat;
    }
  }
  let bestTotal = INF;
  let bestL = 0;
  for (let l2 = 1; l2 <= LMAX; l2++) {
    const o = opt[n * W + l2];
    if (o === INF) continue;
    const total = log10Add(log10Factorial(l2) + o, PENALTY_LOG10 * (l2 - 1));
    if (total < bestTotal - 1e-12) {
      bestTotal = total;
      bestL = l2;
    }
  }
  const seq = [];
  let k = n;
  let l = bestL;
  while (k > 0) {
    const pat = backPat[k * W + l];
    if (pat) {
      seq.push(pat);
      k = pat.i;
      l -= 1;
    } else {
      const end = k;
      for (; ; ) {
        const isNew = bfNew[k * W + l] === 1;
        k -= 1;
        if (isNew) {
          l -= 1;
          break;
        }
      }
      seq.push({ type: "bruteforce", i: k, j: end - 1, token: "", guessesLog10: (end - k) * bf, extra: {} });
    }
  }
  seq.reverse();
  return { total: bestTotal, seq };
}
function scoreOf(g) {
  for (let s = 0; s < SCORE_BOUNDS.length; s++) if (g < SCORE_BOUNDS[s]) return s;
  return 4;
}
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
function analyze(password, data) {
  const chars = Array.from(password.normalize("NFC"));
  const n = chars.length;
  const card = cardinality(chars);
  let cands = [];
  if (n) cands = [...dictionaryMatches(chars, data), ...keyboardMatches(chars), ...dateMatches(chars), ...repeatMatches(chars), ...sequenceMatches(chars)];
  cands = cands.filter((p) => p.j - p.i + 1 >= 3 || p.type === "date");
  cands.sort((a, b) => a.i - b.i || a.j - b.j || (a.type < b.type ? -1 : a.type > b.type ? 1 : 0) || a.guessesLog10 - b.guessesLog10);
  const { total, seq } = bestCover(n, cands, card);
  const types = new Set(seq.map((p) => p.type));
  const warns = /* @__PURE__ */ new Set();
  for (const p of seq) {
    if (p.type === "dictionary" && p.extra.dictionary === "passwords" && p.j - p.i + 1 === n) {
      warns.add(p.extra.rank <= 100 ? "top100_password" : "common_password");
    }
  }
  for (const t of ["dictionary", "leet", "keyboard", "date", "repeat", "sequence"]) if (types.has(t)) warns.add(t);
  if (n < 8) warns.add("short");
  if (n && chars.every(isDigit)) warns.add("digits_only");
  return {
    length: n,
    cardinality: card,
    guessesLog10: total,
    score: n ? scoreOf(total) : 0,
    patterns: cands,
    sequence: seq,
    warnings: [...warns].sort(),
    crackTime: { online_1e4: crackTimeText(total, 1e4), offline_1e10: crackTimeText(total, 1e10) }
  };
}

// src/markov.ts
var LOG10_2 = Math.log10(2);
function guessesLog10FromTable(table, cost) {
  const { costs, log10_guesses: vals } = table;
  const cap = cost * LOG10_2 / 256;
  let v;
  const last = costs.length - 1;
  if (cost <= costs[0]) v = vals[0];
  else if (cost >= costs[last]) v = vals[last] + (cost - costs[last]) * LOG10_2 / 256;
  else {
    let lo = 0;
    let hi = last;
    while (hi - lo > 1) {
      const mid = lo + hi >> 1;
      if (costs[mid] <= cost) lo = mid;
      else hi = mid;
    }
    const t = (cost - costs[lo]) / (costs[hi] - costs[lo]);
    v = vals[lo] + t * (vals[hi] - vals[lo]);
  }
  return Math.max(0, Math.min(v, cap));
}
var MarkovEstimator = class _MarkovEstimator {
  constructor(matrix, table) {
    this.matrix = matrix;
    this.table = table;
    if (table.model.order !== 2) throw new Error("ch\u1EC9 h\u1ED7 tr\u1EE3 m\xF4 h\xECnh b\u1EADc 2");
    this.A = table.model.A;
    this.end = table.model.end_index;
    this.unknown = table.model.unknown_cost;
    [...table.model.alphabet].forEach((c, i) => this.index.set(c, i));
    if (matrix.length !== this.A * this.A * this.A) throw new Error("k\xEDch th\u01B0\u1EDBc ma tr\u1EADn kh\xF4ng kh\u1EDBp");
  }
  index = /* @__PURE__ */ new Map();
  A;
  end;
  unknown;
  static fromBuffers(modelBin, table) {
    const dv = new DataView(modelBin);
    const m = new Uint16Array(modelBin.byteLength >> 1);
    for (let i = 0; i < m.length; i++) m[i] = dv.getUint16(i * 2, true);
    return new _MarkovEstimator(m, table);
  }
  /** Tổng chi phí nguyên (đơn vị 1/256 bit) của mật khẩu; ký tự ngoài bảng chữ cái: chi phí cố định và đặt lại ngữ cảnh. */
  cost(password) {
    const A = this.A;
    let c1 = this.end;
    let c2 = this.end;
    let total = 0;
    for (const ch of password) {
      const c = this.index.get(ch);
      if (c === void 0) {
        total += this.unknown;
        c1 = c2 = this.end;
        continue;
      }
      total += this.matrix[(c1 + A * c2) * A + c];
      c2 = c1;
      c1 = c;
    }
    return total + this.matrix[(c1 + A * c2) * A + this.end];
  }
  guessesLog10(password) {
    return guessesLog10FromTable(this.table, this.cost(password));
  }
};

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
  const by = patternsByLength(9);
  let s = 0;
  for (let l = Math.max(lo, 1); l <= Math.min(hi, 9); l++) s += by[l];
  return s;
}
var startClass = (p) => p === 4 ? "t\xE2m" : [0, 2, 6, 8].includes(p) ? "g\xF3c" : "c\u1EA1nh";
function countJumps(points) {
  let j = 0;
  for (let k = 1; k < points.length; k++) if (SKIP[points[k - 1]][points[k]] >= 0) j++;
  return j;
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
export {
  AhoCorasick,
  Bloom,
  BloomFormatError,
  CLASSES,
  HEADER_SIZE,
  LMAX,
  MIN_TOKEN,
  MarkovEstimator,
  PATTERN_LABEL,
  PENALTY_LOG10,
  REF_YEAR,
  SCORE_BOUNDS,
  SCORE_LABEL,
  SEED1,
  SEED2,
  SKIP,
  WARNING_TEXT,
  analyze,
  assemblePassphrase,
  bestCover,
  buildAuditData,
  cardinality,
  caseMult,
  combF,
  countJumps,
  cpLen,
  crackTimeText,
  foldChar,
  foldText,
  generatePassphrase,
  generatePassword,
  guessesLog10FromTable,
  isValidPattern,
  log10Add,
  log10Factorial,
  murmur3_32,
  parseWordList,
  passphraseEntropyBits,
  patternsByLength,
  scoreOf,
  secureRandBelow,
  startClass,
  stripMarks,
  totalPatterns,
  validStep
};
