/** Tiện ích dựng DOM không dùng innerHTML (tránh XSS: mật khẩu người dùng không bao giờ được chèn dạng HTML). */
type Child = Node | string | number | null | undefined | false;
type Props = Record<string, unknown> | null;

export function h<K extends keyof HTMLElementTagNameMap>(tag: K, props?: Props, ...kids: Child[]): HTMLElementTagNameMap[K] {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props ?? {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") el.className = String(v);
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2).toLowerCase(), v as EventListener);
    else if (k === "value" || k === "checked" || k === "disabled" || k === "indeterminate") (el as unknown as Record<string, unknown>)[k] = v;
    else el.setAttribute(k, v === true ? "" : String(v));
  }
  append(el, kids);
  return el;
}
export function append(el: Element, kids: Child[]): void {
  for (const k of kids) {
    if (k === null || k === undefined || k === false) continue;
    el.append(typeof k === "string" || typeof k === "number" ? document.createTextNode(String(k)) : k);
  }
}
export function clear(el: Element): void {
  while (el.firstChild) el.removeChild(el.firstChild);
}
export function svg(tag: string, attrs: Record<string, string | number> = {}, ...kids: (Node | string)[]): SVGElement {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  for (const k of kids) el.append(typeof k === "string" ? document.createTextNode(k) : k);
  return el;
}

export function fmtBig(x: bigint): string {
  return x.toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ");
}
/** log10 → chuỗi dạng "10^7,3" hoặc số thường khi nhỏ. */
export function fmtGuesses(log10: number): string {
  if (log10 < 6) return Math.round(10 ** log10).toLocaleString("vi-VN");
  return `10^${log10.toFixed(1).replace(".", ",")}`;
}
export function fmtBits(log10: number): string {
  return `${(log10 / Math.log10(2)).toFixed(1).replace(".", ",")} bit`;
}
export function safeGet(key: string): string | null {
  try { return localStorage.getItem(key); } catch { return null; }
}
export function safeSet(key: string, v: string): void {
  try { localStorage.setItem(key, v); } catch { /* chế độ riêng tư: bỏ qua */ }
}
