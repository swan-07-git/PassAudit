import {
  h,
  mountNav
} from "./chunk-6IMGONZA.js";

// src/pages/acceptance.ts
mountNav("acceptance");
var app = document.getElementById("app");
var LABEL = { done: "\u0110\u1EA1t", partial: "\u0110\u1EA1t m\u1ED9t ph\u1EA7n", limit: "Gi\u1EDBi h\u1EA1n" };
var GROUPS = { F: "Ch\u1EE9c n\u0103ng (F1\u2013F7)", T: "Thu\u1EADt to\xE1n & ch\u1EE9ng minh (T1\u2013T6)", N: "Ti\xEAu ch\xED nghi\u1EC7m thu (N1\u2013N3)", R: "S\u1EA3n ph\u1EA9m & quy tr\xECnh (R)" };
app.append(h(
  "section",
  { class: "hero-s" },
  h("h1", null, "Nghi\u1EC7m thu ", h("span", null, "\u0111\u1ED1i chi\u1EBFu t\u1EEBng y\xEAu c\u1EA7u c\u1EE7a \u0111\u1EC1 t\xE0i 15")),
  h("p", { class: "lede" }, "M\u1ED7i d\xF2ng ghi y\xEAu c\u1EA7u, k\u1EBFt qu\u1EA3 \u0111o \u0111\u01B0\u1EE3c v\xE0 t\u1EC7p b\u1EB1ng ch\u1EE9ng. N\u1EBFu m\u1ED9t ng\u01B0\u1EE1ng kh\xF4ng \u0111\u1EA1t, k\u1EBFt qu\u1EA3 th\u1EADt v\xE0 gi\u1EDBi h\u1EA1n \u0111\u01B0\u1EE3c ghi r\xF5 \u2014 kh\xF4ng \u0111i\u1EC1u ch\u1EC9nh s\u1ED1 li\u1EC7u.")
));
fetch("/data/acceptance.json").then((r) => r.json()).then((d) => {
  let active = "all";
  const body = h("div");
  const filters = h("div", { class: "filter", role: "group", "aria-label": "L\u1ECDc theo nh\xF3m" });
  const draw = () => {
    body.replaceChildren();
    for (const g of Object.keys(GROUPS)) {
      if (active !== "all" && active !== g) continue;
      const items = d.items.filter((i) => i.group === g);
      if (!items.length) continue;
      body.append(h(
        "section",
        { class: "card" },
        h("h2", null, GROUPS[g]),
        h("div", { class: "scroll" }, h(
          "table",
          { class: "acc" },
          h("thead", null, h("tr", null, ...["M\xE3", "Y\xEAu c\u1EA7u", "K\u1EBFt qu\u1EA3 \u0111o \u0111\u01B0\u1EE3c", "Tr\u1EA1ng th\xE1i", "B\u1EB1ng ch\u1EE9ng"].map((x) => h("th", null, x)))),
          h("tbody", null, ...items.map((i) => h(
            "tr",
            null,
            h("td", null, h("strong", null, i.id)),
            h("td", null, h("strong", null, i.title), h("div", { class: "hint" }, i.requirement)),
            h("td", { class: "res" }, i.result),
            h("td", null, h("span", { class: `st ${i.status}` }, LABEL[i.status])),
            h("td", { class: "res mono" }, i.evidence.join(" \xB7 "))
          )))
        ))
      ));
    }
  };
  for (const [k, label] of [["all", "T\u1EA5t c\u1EA3"], ...Object.entries(GROUPS).map(([k2, v]) => [k2, v.split(" (")[0]])]) {
    const b = h("button", { type: "button", "aria-pressed": String(k === active), onclick: () => {
      active = k;
      for (const x of filters.children) x.setAttribute("aria-pressed", String(x === b));
      draw();
    } }, label);
    filters.append(b);
  }
  const counts = ["done", "partial", "limit"].map((s) => `${d.items.filter((i) => i.status === s).length} ${LABEL[s].toLowerCase()}`).join(" \xB7 ");
  app.append(
    h("p", { class: "hint" }, `${d.items.length} m\u1EE5c: ${counts}. Sinh l\xFAc ${d.generated}.`),
    filters,
    body,
    h("section", { class: "card" }, h("h2", null, "Ghi ch\xFA trung th\u1EF1c"), h("ul", { class: "tips" }, ...d.notes.map((n) => h("li", null, n))))
  );
  draw();
}).catch((e) => app.append(h("div", { class: "alert" }, `Kh\xF4ng n\u1EA1p \u0111\u01B0\u1EE3c b\u1EA3ng nghi\u1EC7m thu: ${String(e)}`)));
