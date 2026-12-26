"use strict";
(() => {
  // src/extension/content.ts
  var LABEL = ["R\u1EA5t y\u1EBFu", "Y\u1EBFu", "Trung b\xECnh", "Kh\xE1", "M\u1EA1nh"];
  var COLOR = ["#dc2626", "#ea580c", "#ca8a04", "#65a30d", "#15803d"];
  var host = null;
  var shadow = null;
  var hideTimer = 0;
  var seq = 0;
  function ensureBadge() {
    if (host && shadow) return shadow;
    host = document.createElement("div");
    host.style.cssText = "all:initial;position:fixed;z-index:2147483647;pointer-events:none;";
    shadow = host.attachShadow({ mode: "closed" });
    const st = document.createElement("style");
    st.textContent = ".b{font:12px/1.35 system-ui,sans-serif;background:#111827;color:#f9fafb;border-radius:8px;padding:6px 9px;box-shadow:0 4px 14px #0006;max-width:260px}.m{display:flex;gap:3px;margin-bottom:4px}.m i{width:22px;height:5px;border-radius:3px;background:#4b5563}.s{font-weight:700}.w{opacity:.85;margin-top:2px}";
    shadow.append(st);
    document.documentElement.append(host);
    return shadow;
  }
  function place(input) {
    if (!host) return;
    const r = input.getBoundingClientRect();
    host.style.left = `${Math.max(4, Math.min(r.left, innerWidth - 270))}px`;
    host.style.top = `${r.bottom + 4 > innerHeight - 70 ? Math.max(4, r.top - 70) : r.bottom + 4}px`;
  }
  function render(input, v) {
    const sh = ensureBadge();
    sh.querySelector(".b")?.remove();
    const box = document.createElement("div");
    box.className = "b";
    const m = document.createElement("div");
    m.className = "m";
    for (let i = 0; i < 5; i++) {
      const x = document.createElement("i");
      if (i <= v.score) x.style.background = COLOR[v.score];
      m.append(x);
    }
    const s = document.createElement("div");
    s.className = "s";
    s.textContent = `PassAudit: ${LABEL[v.score]} (~10^${v.finalLog10.toFixed(1)} l\u1EA7n \u0111o\xE1n)`;
    box.append(m, s);
    if (v.leaked) {
      const w = document.createElement("div");
      w.className = "w";
      w.textContent = "\u26A0 C\xF3 trong danh s\xE1ch m\u1EADt kh\u1EA9u \u0111\xE3 l\u1ED9.";
      box.append(w);
    } else if (v.warn) {
      const w = document.createElement("div");
      w.className = "w";
      w.textContent = v.warn;
      box.append(w);
    }
    sh.append(box);
    place(input);
  }
  async function onInput(e, wait = false) {
    const t = e.target;
    if (!(t instanceof HTMLInputElement) || t.type !== "password") return;
    const my = ++seq;
    clearTimeout(hideTimer);
    if (!t.value) {
      host?.remove();
      host = shadow = null;
      return;
    }
    try {
      const reply = await chrome.runtime.sendMessage({ type: "analyze", password: t.value, wait });
      if (my !== seq || !reply || !reply.ok) return;
      const v = reply.verdict;
      const first = v.result.warnings.find((w) => ["top100_password", "common_password", "dictionary", "leet", "keyboard", "date", "short"].includes(w));
      const WARN = { top100_password: "N\u1EB1m trong 100 m\u1EADt kh\u1EA9u ph\u1ED5 bi\u1EBFn nh\u1EA5t.", common_password: "L\xE0 m\u1EADt kh\u1EA9u ph\u1ED5 bi\u1EBFn.", dictionary: "Ch\u1EE9a t\u1EEB trong t\u1EEB \u0111i\u1EC3n.", leet: "Thay k\xFD t\u1EF1 ki\u1EC3u a\u2192@ r\u1EA5t d\u1EC5 \u0111o\xE1n.", keyboard: "C\xF3 d\xE3y ph\xEDm li\u1EC1n k\u1EC1.", date: "Ch\u1EE9a ng\xE0y th\xE1ng.", short: "Qu\xE1 ng\u1EAFn." };
      render(t, { score: v.score, leaked: v.leaked, finalLog10: v.finalLog10, ...first ? { warn: WARN[first] } : {} });
      hideTimer = window.setTimeout(() => {
        host?.remove();
        host = shadow = null;
      }, 6e3);
      if (reply.pending && !wait) void onInput(e, true);
    } catch {
    }
  }
  document.addEventListener("focusin", (e) => {
    const t = e.target;
    if (t instanceof HTMLInputElement && t.type === "password") void chrome.runtime.sendMessage({ type: "analyze", password: "" }).catch(() => {
    });
  }, true);
  document.addEventListener("input", (e) => {
    void onInput(e);
  }, true);
  document.addEventListener("blur", () => {
    hideTimer = window.setTimeout(() => {
      host?.remove();
      host = shadow = null;
    }, 800);
  }, true);
})();
