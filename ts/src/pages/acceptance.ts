import { mountNav } from "../ui/nav.js";
import { h } from "../ui/dom.js";

mountNav("acceptance");
interface Item { id: string; group: string; title: string; requirement: string; status: "done" | "partial" | "limit"; result: string; evidence: string[]; owner?: string }
interface Doc { generated: string; items: Item[]; notes: string[] }
const app = document.getElementById("app")!;
const LABEL = { done: "Đạt", partial: "Đạt một phần", limit: "Giới hạn" } as const;
const GROUPS: Record<string, string> = { F: "Chức năng (F1–F7)", T: "Thuật toán & chứng minh (T1–T6)", N: "Tiêu chí nghiệm thu (N1–N3)", R: "Sản phẩm & quy trình (R)" };

app.append(h("section", { class: "hero-s" }, h("h1", null, "Nghiệm thu ", h("span", null, "đối chiếu từng yêu cầu của đề tài 15")),
  h("p", { class: "lede" }, "Mỗi dòng ghi yêu cầu, kết quả đo được và tệp bằng chứng. Nếu một ngưỡng không đạt, kết quả thật và giới hạn được ghi rõ — không điều chỉnh số liệu.")));
fetch("/data/acceptance.json").then((r) => r.json() as Promise<Doc>).then((d) => {
  let active = "all";
  const body = h("div");
  const filters = h("div", { class: "filter", role: "group", "aria-label": "Lọc theo nhóm" });
  const draw = (): void => {
    body.replaceChildren();
    for (const g of Object.keys(GROUPS)) {
      if (active !== "all" && active !== g) continue;
      const items = d.items.filter((i) => i.group === g);
      if (!items.length) continue;
      body.append(h("section", { class: "card" }, h("h2", null, GROUPS[g]),
        h("div", { class: "scroll" }, h("table", { class: "acc" },
          h("thead", null, h("tr", null, ...["Mã", "Yêu cầu", "Kết quả đo được", "Trạng thái", "Bằng chứng"].map((x) => h("th", null, x)))),
          h("tbody", null, ...items.map((i) => h("tr", null,
            h("td", null, h("strong", null, i.id)),
            h("td", null, h("strong", null, i.title), h("div", { class: "hint" }, i.requirement)),
            h("td", { class: "res" }, i.result),
            h("td", null, h("span", { class: `st ${i.status}` }, LABEL[i.status])),
            h("td", { class: "res mono" }, i.evidence.join(" · "))))))))); 
    }
  };
  for (const [k, label] of [["all", "Tất cả"], ...Object.entries(GROUPS).map(([k, v]) => [k, v.split(" (")[0]!] as [string, string])] as [string, string][]) {
    const b = h("button", { type: "button", "aria-pressed": String(k === active), onclick: () => { active = k; for (const x of filters.children) x.setAttribute("aria-pressed", String(x === b)); draw(); } }, label);
    filters.append(b);
  }
  const counts = (["done", "partial", "limit"] as const).map((s) => `${d.items.filter((i) => i.status === s).length} ${LABEL[s].toLowerCase()}`).join(" · ");
  app.append(h("p", { class: "hint" }, `${d.items.length} mục: ${counts}. Sinh lúc ${d.generated}.`), filters, body,
    h("section", { class: "card" }, h("h2", null, "Ghi chú trung thực"), h("ul", { class: "tips" }, ...d.notes.map((n) => h("li", null, n)))));
  draw();
}).catch((e) => app.append(h("div", { class: "alert" }, `Không nạp được bảng nghiệm thu: ${String(e)}`)));
