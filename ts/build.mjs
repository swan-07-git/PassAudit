// Biên dịch TypeScript → JavaScript bằng esbuild (kiểu: `npm run typecheck`). Không cần mạng khi chạy.
import { build } from "esbuild";
import { readdirSync, mkdirSync, copyFileSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");
const tests = process.argv.includes("--tests");

if (tests) {
  const files = readdirSync(join(here, "test")).filter((f) => f.endsWith(".test.ts")).map((f) => join(here, "test", f));
  await build({ entryPoints: files, outdir: join(here, "build-test"), bundle: true, platform: "node", format: "esm", target: "node22", outExtension: { ".js": ".mjs" }, logLevel: "warning" });
  process.exit(0);
}

const web = join(root, "passaudit", "web");
// thư viện dùng chung cho trang web (ES module)
await build({ entryPoints: { passaudit: join(here, "src/index.ts") }, outdir: join(web, "js"), bundle: true, format: "esm", target: "es2022", minify: false, sourcemap: false, logLevel: "info" });
// các trang
const pages = ["audit", "generate", "pins", "nav", "acceptance"].filter((p) => existsSync(join(here, "src/pages", p + ".ts")));
if (pages.length) {
  await build({ entryPoints: Object.fromEntries(pages.map((p) => [p, join(here, "src/pages", p + ".ts")])), outdir: join(web, "js"), bundle: true, format: "esm", target: "es2022", splitting: true, chunkNames: "chunk-[hash]", logLevel: "info" });
}
// tiện ích mở rộng (không dùng ES module trong content script ⇒ đóng gói IIFE)
const ext = join(root, "extension");
if (existsSync(join(here, "src/extension"))) {
  mkdirSync(join(ext, "js"), { recursive: true });
  await build({ entryPoints: { popup: join(here, "src/extension/popup.ts"), content: join(here, "src/extension/content.ts"), background: join(here, "src/extension/background.ts") }, outdir: join(ext, "js"), bundle: true, format: "iife", target: "es2022", logLevel: "info" });
}
