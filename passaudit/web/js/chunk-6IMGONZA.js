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
function svg(tag, attrs = {}, ...kids) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  for (const k of kids) el.append(typeof k === "string" ? document.createTextNode(k) : k);
  return el;
}
function fmtBig(x) {
  return x.toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ");
}
function fmtGuesses(log10) {
  if (log10 < 6) return Math.round(10 ** log10).toLocaleString("vi-VN");
  return `10^${log10.toFixed(1).replace(".", ",")}`;
}
function fmtBits(log10) {
  return `${(log10 / Math.log10(2)).toFixed(1).replace(".", ",")} bit`;
}
function safeGet(key) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
function safeSet(key, v) {
  try {
    localStorage.setItem(key, v);
  } catch {
  }
}

// src/ui/nav.ts
var LINKS = [
  ["home", "/", "Trang ch\u1EE7"],
  ["policy", "/policy/", "Ch\xEDnh s\xE1ch"],
  ["audit", "/audit/", "Ki\u1EC3m tra m\u1EADt kh\u1EA9u"],
  ["generate", "/generate/", "Sinh m\u1EADt kh\u1EA9u"],
  ["pins", "/pins/", "PIN & m\u1EABu m\u1EDF kh\xF3a"],
  ["acceptance", "/acceptance/", "Nghi\u1EC7m thu"]
];
function mountNav(active, host = document.body) {
  const theme = safeGet("pa-theme");
  if (theme === "light" || theme === "dark") document.documentElement.dataset.theme = theme;
  const toggle = h("button", {
    class: "icon ghost",
    type: "button",
    "aria-label": "\u0110\u1ED5i giao di\u1EC7n s\xE1ng/t\u1ED1i",
    title: "S\xE1ng / t\u1ED1i",
    onclick: () => {
      const dark = document.documentElement.dataset.theme === "dark" || !document.documentElement.dataset.theme && matchMedia("(prefers-color-scheme: dark)").matches;
      const next = dark ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      safeSet("pa-theme", next);
    }
  }, "\u{1F313}");
  const nav = h(
    "nav",
    { class: "site-nav", "aria-label": "\u0110i\u1EC1u h\u01B0\u1EDBng ch\xEDnh" },
    h(
      "div",
      { class: "wrap nav-in" },
      h("a", { class: "brand", href: "/" }, h("span", { class: "logo", "aria-hidden": "true" }, "\u{1F510}"), "PassAudit"),
      h("ul", null, ...LINKS.map(([id, href, label]) => h("li", null, h("a", { href, "aria-current": id === active ? "page" : null }, label)))),
      toggle
    )
  );
  host.prepend(nav);
  if ("serviceWorker" in navigator) void navigator.serviceWorker.register("/sw.js").catch(() => {
  });
  if (!document.querySelector('link[rel="manifest"]')) document.head.append(h("link", { rel: "manifest", href: "/app.webmanifest" }));
}

export {
  h,
  append,
  clear,
  svg,
  fmtBig,
  fmtGuesses,
  fmtBits,
  mountNav
};
