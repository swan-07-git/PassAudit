import { h, safeGet, safeSet } from "./dom.js";

const LINKS: [string, string, string][] = [
  ["home", "/", "Trang chủ"],
  ["policy", "/policy/", "Chính sách"],
  ["audit", "/audit/", "Kiểm tra mật khẩu"],
  ["generate", "/generate/", "Sinh mật khẩu"],
  ["pins", "/pins/", "PIN & mẫu mở khóa"],
  ["acceptance", "/acceptance/", "Nghiệm thu"],
];

export function mountNav(active: string, host: HTMLElement = document.body): void {
  const theme = safeGet("pa-theme");
  if (theme === "light" || theme === "dark") document.documentElement.dataset.theme = theme;
  const toggle = h("button", { class: "icon ghost", type: "button", "aria-label": "Đổi giao diện sáng/tối", title: "Sáng / tối",
    onclick: () => {
      const dark = document.documentElement.dataset.theme === "dark" || (!document.documentElement.dataset.theme && matchMedia("(prefers-color-scheme: dark)").matches);
      const next = dark ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      safeSet("pa-theme", next);
    } }, "🌓");
  const nav = h("nav", { class: "site-nav", "aria-label": "Điều hướng chính" },
    h("div", { class: "wrap nav-in" },
      h("a", { class: "brand", href: "/" }, h("span", { class: "logo", "aria-hidden": "true" }, "🔐"), "PassAudit"),
      h("ul", null, ...LINKS.map(([id, href, label]) => h("li", null, h("a", { href, "aria-current": id === active ? "page" : null }, label)))),
      toggle));
  host.prepend(nav);
  // PWA: cài được lên máy và dùng khi mất mạng
  if ("serviceWorker" in navigator) void navigator.serviceWorker.register("/sw.js").catch(() => {});
  if (!document.querySelector('link[rel="manifest"]')) document.head.append(h("link", { rel: "manifest", href: "/app.webmanifest" }));
}
