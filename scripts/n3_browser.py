#!/usr/bin/env python
"""N3 (phần trình duyệt): độ trễ mỗi lần gõ < 50 ms và KHÔNG gửi mật khẩu ra ngoài, kiểm chứng bằng theo dõi mạng của Chromium.

Cần: `pip install playwright==<phiên bản trong requirements-dev.txt>` và `playwright install chromium`; máy chủ đang chạy:
    python -m uvicorn passaudit.api.app:app --port 8765 &
    python scripts/n3_browser.py --base http://127.0.0.1:8765
Ghi: reports/n3_browser.json và reports/n3_browser.md. Con số là đo thật trên máy chạy script (ghi cấu hình trong báo cáo).
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import platform
import statistics
import sys
import urllib.parse
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "extension"
PASSWORDS = ["P@ssw0rd2026qwerty", "correct horse battery staple Viet", "Tr0ub4dor&3-xK#9vLm2$qZ!", "matkhau123456789", "x" * 64, "aB3$" * 32]
PROBE = """
window.__lat = []; window.__sync = [];
document.addEventListener('input', () => { const t0 = performance.now(); window.__t0 = t0;
  requestAnimationFrame(() => requestAnimationFrame(() => window.__lat.push(performance.now() - t0))); }, true);
window.addEventListener('input', () => { window.__sync.push(performance.now() - window.__t0); });
"""


COLD_PASSWORDS = [
    "123456", "P@ssw0rd", "iloveyou", "qwerty123", "matkhau123", "abc123456", "Summer2024!", "football1", "nguyenvanan", "sunshine",
    "P@ssw0rd2026", "Mậtkhẩu@2026", "Zq8!vR2#nL5@xT9w", "correct-horse-battery-staple", "aB3$aB3$aB3$", "kT7&pW2^mX9*qL4", "hunter2zebra1990",
    "1qaz2wsx3edc", "x" * 64, "Tr0ub4dor&3",
]


def reference_verdicts(passwords: list[str]) -> dict[str, tuple[bool, float]]:
    """(đã lộ?, log10 số đoán cuối) tính độc lập bằng bản Python, để kiểm kết quả của tiện ích."""
    sys.path.insert(0, str(ROOT))
    import numpy as np

    from passaudit.audit.engine import AuditData, analyze
    from passaudit.bloom.filter import BloomFilter
    from passaudit.markov.export import guesses_log10_from_table
    from passaudit.markov.model import MarkovModel

    data_dir = ROOT / "passaudit" / "web" / "data"
    table = json.loads((data_dir / "markov_rank_table.json").read_text(encoding="utf-8"))
    model = MarkovModel(table["model"]["order"], table["model"]["alphabet"])
    mat = np.fromfile(data_dir / "markov_model.bin", dtype="<u2").reshape(model.A**2, model.A)
    bloom = BloomFilter.load(data_dir / "bloom.bin")
    data = AuditData.load()
    return {
        pw: (pw in bloom, min(analyze(pw, data).guesses_log10, guesses_log10_from_table(table, model.cost_int(pw, mat))))
        for pw in passwords
    }


def leak_forms(pw: str) -> set[str]:
    b = pw.encode("utf-8")
    return {pw, urllib.parse.quote(pw), urllib.parse.quote_plus(pw), base64.b64encode(b).decode(), base64.urlsafe_b64encode(b).decode().rstrip("="), b.hex()}


def contains_secret(text: str, forms: set[str]) -> bool:
    return any(f and len(f) >= 8 and f in text for f in forms)


def stats(xs: list[float]) -> dict[str, float]:
    xs = sorted(xs)
    q = statistics.quantiles(xs, n=100) if len(xs) >= 2 else [xs[0]] * 99
    return {"n": len(xs), "median_ms": round(statistics.median(xs), 2), "p95_ms": round(q[94], 2), "p99_ms": round(q[98], 2), "max_ms": round(max(xs), 2)}


async def web_part(p, base: str) -> dict:
    browser = await p.chromium.launch()
    ctx = await browser.new_context(viewport={"width": 1100, "height": 900})
    reqs: list[dict] = []
    ctx.on("request", lambda r: reqs.append({"url": r.url, "method": r.method, "post": r.post_data or "", "headers": json.dumps(r.headers)}))
    page = await ctx.new_page()
    sockets: list[str] = []
    page.on("websocket", lambda w: sockets.append(w.url))
    await page.goto(f"{base}/audit/")
    await page.wait_for_selector("#pw")
    await page.wait_for_function("!document.body.innerText.includes('Đang nạp từ điển')", timeout=60000)
    await page.click("button.primary")
    await page.wait_for_function("document.body.innerText.includes('Đã tải')", timeout=120000)
    await page.evaluate(PROBE)
    mark = len(reqs)
    for pw in PASSWORDS:
        await page.fill("#pw", "")
        await page.type("#pw", pw, delay=15)
    await page.wait_for_timeout(300)
    during = reqs[mark:]
    lat = await page.evaluate("window.__lat")
    sync = await page.evaluate("window.__sync")
    all_forms = set().union(*(leak_forms(pw) for pw in PASSWORDS))
    leaked = [r["url"] for r in reqs if contains_secret(r["url"] + r["post"] + r["headers"], all_forms)]
    origins = sorted({urllib.parse.urlparse(r["url"]).netloc for r in reqs})
    # dịch vụ không nhận mật khẩu: không có POST/PUT nào trong cả phiên
    writes = [r["url"] for r in reqs if r["method"] not in ("GET", "HEAD")]
    await browser.close()
    return {
        "keystrokes": len(sync), "handler_ms": stats(sync), "frame_ms": stats(lat), "requests_total": len(reqs),
        "requests_while_typing": len(during), "websockets": sockets, "origins": origins, "non_get_requests": writes,
        "requests_containing_password": leaked, "resources": sorted({urllib.parse.urlparse(r["url"]).path for r in reqs}),
    }


async def extension_part(p, tmp: Path) -> dict:
    if not (EXT / "js" / "background.js").exists():
        return {"skipped": "chưa build extension"}
    ctx = await p.chromium.launch_persistent_context(
        str(tmp), channel="chromium", headless=True,
        args=[f"--disable-extensions-except={EXT}", f"--load-extension={EXT}"])
    try:
        reqs: list[dict] = []
        ctx.on("request", lambda r: reqs.append({"url": r.url, "method": r.method, "post": r.post_data or "", "headers": json.dumps(r.headers)}))
        sw = ctx.service_workers[0] if ctx.service_workers else await ctx.wait_for_event("serviceworker", timeout=30000)
        ext_id = sw.url.split("/")[2]
        html = "<!doctype html><title>t</title><form><input id=u type=text><input id=p type=password></form>"
        await ctx.route("https://example.test/**", lambda route: route.fulfill(status=200, content_type="text/html", body=html))
        page = await ctx.new_page()
        await page.goto("https://example.test/login")
        # popup mở như một trang thường để đo vòng tin nhắn tới service worker
        pop = await ctx.new_page()
        await pop.goto(f"chrome-extension://{ext_id}/popup.html")
        await pop.wait_for_selector("#pw")
        await pop.type("#pw", "warm", delay=5)
        await pop.wait_for_selector(".score-label", timeout=90000)  # chờ nạp dữ liệu 20 MB (không dùng wait_for_function: CSP của tiện ích cấm eval)
        mark = len(reqs)
        lat: list[float] = []
        for pw in PASSWORDS[:4]:
            await pop.fill("#pw", "")
            for ch in pw:
                t = await pop.evaluate("""async (c) => { const el = document.getElementById('pw'); const t0 = performance.now();
                    el.value += c; el.dispatchEvent(new Event('input', {bubbles: true}));
                    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                    return performance.now() - t0; }""", ch)
                lat.append(t)
        pop_text = await pop.inner_text("#app")
        # khởi động nguội: tắt service worker (như khi Chrome tắt vì nhàn rỗi) rồi đo lần chấm đầu tiên
        cold: list[float] = []
        cdp = await ctx.new_cdp_session(pop)
        await cdp.send("ServiceWorker.enable")
        expected = reference_verdicts(COLD_PASSWORDS)
        mismatches: list[str] = []
        for i in range(60):
            pw = COLD_PASSWORDS[i % len(COLD_PASSWORDS)]
            await cdp.send("ServiceWorker.stopAllWorkers")
            await pop.wait_for_timeout(500)
            ms, verdict = await pop.evaluate("""async (pw) => { const t0 = performance.now();
                const r = await chrome.runtime.sendMessage({type: 'analyze', password: pw});
                if (!r || !r.ok) throw new Error(r ? r.error : 'không trả lời'); return [performance.now() - t0, r.verdict]; }""", pw)
            cold.append(ms)
            leaked, log10 = expected[pw]
            if verdict["leaked"] != leaked or abs(verdict["finalLog10"] - log10) > 1.5e-3:
                mismatches.append(f"mẫu #{i % len(COLD_PASSWORDS)}: tiện ích {verdict['leaked']}/{verdict['finalLog10']:.4f}, Python {leaked}/{log10:.4f}")
        # content script: gõ vào ô mật khẩu của trang giả và so ảnh vùng bên dưới ô
        box = await page.locator("#p").bounding_box()
        clip = {"x": 0, "y": box["y"] + box["height"], "width": 400, "height": 90}
        before = await page.screenshot(clip=clip)
        await page.click("#p")
        await page.type("#p", "Password123", delay=20)
        await page.wait_for_timeout(1200)
        after = await page.screenshot(clip=clip)
        badge_shown = before != after
        during = reqs[mark:]
        non_ext = [r for r in during if not r["url"].startswith("chrome-extension://") and not r["url"].startswith("data:")]
        forms = set().union(*(leak_forms(pw) for pw in PASSWORDS[:4])) | leak_forms("Password123")
        leaked = [r["url"] for r in reqs if contains_secret(r["url"] + r["post"] + r["headers"], forms)]
        manifest = json.loads((EXT / "manifest.json").read_text(encoding="utf-8"))
        return {
            "extension_id": ext_id, "popup_keystrokes": len(lat), "popup_roundtrip_ms": stats(lat), "cold_start_ms": [round(c, 1) for c in cold], "cold_stats": {**stats(cold), "iqr_ms": round(statistics.quantiles(cold, n=4)[2] - statistics.quantiles(cold, n=4)[0], 2)},
            "cold_mismatches": mismatches, "cold_leaked_cases": sum(expected[p][0] for p in COLD_PASSWORDS), "cold_passwords": len(COLD_PASSWORDS), "popup_shows_verdict": "lần đoán" in pop_text,
            "content_script_badge_shown": badge_shown, "requests_while_typing_non_extension": [r["url"] for r in non_ext],
            "requests_containing_password": leaked, "manifest_permissions": manifest.get("permissions"), "manifest_host_permissions": manifest.get("host_permissions"),
            "csp": manifest["content_security_policy"]["extension_pages"],
        }
    finally:
        await ctx.close()


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--tmp", default="/tmp/pa_ext_profile")
    args = ap.parse_args()
    async with async_playwright() as p:
        web = await web_part(p, args.base)
        try:
            ext = await extension_part(p, Path(args.tmp))
        except Exception as e:  # noqa: BLE001
            ext = {"error": f"{type(e).__name__}: {e}"}
        env = {"platform": platform.platform(), "python": platform.python_version(), "playwright_chromium": p.chromium.name}
    out = {"env": env, "web": web, "extension": ext}
    (ROOT / "reports" / "n3_browser.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    w, x = web, ext
    md = ["# N3 — đo trong trình duyệt thật (Chromium + Playwright)", "",
          f"Sinh bởi `scripts/n3_browser.py`. Máy đo: {env['platform']}, Python {env['python']}. Số liệu là đo thật, chạy lại để kiểm.", "",
          "## Trang web (`/audit/`)", "",
          f"* {w['keystrokes']} lần gõ (6 mật khẩu, dài đến 128 ký tự), Bloom 10⁷ đã nạp.",
          f"* Thời gian xử lý đồng bộ mỗi lần gõ: trung vị {w['handler_ms']['median_ms']} ms, p95 {w['handler_ms']['p95_ms']} ms, p99 {w['handler_ms']['p99_ms']} ms, lớn nhất {w['handler_ms']['max_ms']} ms (ngưỡng < 50 ms).",
          f"* Đến khi khung hình kế tiếp được vẽ (2 lần requestAnimationFrame): trung vị {w['frame_ms']['median_ms']} ms, p99 {w['frame_ms']['p99_ms']} ms, lớn nhất {w['frame_ms']['max_ms']} ms (bị chặn dưới bởi tần số làm tươi ≈ 16,7 ms/khung).",
          f"* Yêu cầu mạng trong lúc gõ: **{w['requests_while_typing']}**. Tổng yêu cầu cả phiên: {w['requests_total']}, tất cả GET tới {', '.join(w['origins'])}; yêu cầu không phải GET: {len(w['non_get_requests'])}; WebSocket: {len(w['websockets'])}.",
          f"* Số yêu cầu có chứa mật khẩu (thô, URL-encode, base64, hex) trong URL/thân/tiêu đề: **{len(w['requests_containing_password'])}**.", "",
          "## Tiện ích mở rộng (Chromium thật, nạp bằng `--load-extension`)", ""]
    if "popup_roundtrip_ms" in x:
        md += [f"* {x['popup_keystrokes']} lần gõ trong popup; vòng tin nhắn tới service worker + vẽ: trung vị {x['popup_roundtrip_ms']['median_ms']} ms, p99 {x['popup_roundtrip_ms']['p99_ms']} ms, lớn nhất {x['popup_roundtrip_ms']['max_ms']} ms (đã gồm ≈ 2 khung hình chờ vẽ).",
               f"* Khởi động nguội (tắt service worker rồi đo lần chấm đầu, gồm cả thời gian Chrome đánh thức), {x['cold_stats']['n']} lần: trung vị {x['cold_stats']['median_ms']} ms, IQR {x['cold_stats']['iqr_ms']} ms, p95 {x['cold_stats']['p95_ms']} ms, lớn nhất {x['cold_stats']['max_ms']} ms — {'đạt' if x['cold_stats']['max_ms'] < 50 else 'CHƯA đạt'} ngưỡng < 50 ms trên máy đo này.",
               f"* Đối chiếu kết quả nguội với bản Python trên {x['cold_passwords']} mật khẩu ({x['cold_leaked_cases']} đã lộ): {len(x['cold_mismatches'])} sai khác.",
               f"* Content script hiện huy hiệu khi gõ vào ô mật khẩu của trang thử: {x['content_script_badge_shown']}.",
               f"* Yêu cầu mạng ngoài `chrome-extension://` trong lúc gõ: **{len(x['requests_while_typing_non_extension'])}**; yêu cầu chứa mật khẩu: **{len(x['requests_containing_password'])}**.",
               f"* Manifest: permissions = {x['manifest_permissions']}, host_permissions = {x['manifest_host_permissions']}; CSP trang tiện ích: `{x['csp']}`.",
               "* Ghi chú: Chromium bản đầy đủ có thể tự kết nối dịch vụ của Google (đồng bộ/tài khoản); đó là hành vi của trình duyệt, không phải của tiện ích, và không đi qua trang/popup/service worker của tiện ích. Trình theo dõi của Playwright chỉ thấy các yêu cầu của trang và tiện ích."]
    else:
        md.append(f"* Không đo được phần tiện ích: {x}")
    (ROOT / "reports" / "n3_browser.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    if ext.get("cold_mismatches") or "error" in ext:
        print("TIỆN ÍCH KHÔNG ĐẠT:", ext.get("cold_mismatches") or ext["error"])
        sys.exit(1)
    ok_web = web["handler_ms"]["p99_ms"] < 50 and not web["requests_while_typing"] and not web["requests_containing_password"] and not web["non_get_requests"]
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("WEB ĐẠT" if ok_web else "WEB KHÔNG ĐẠT")
    sys.exit(0 if ok_web else 1)


if __name__ == "__main__":
    asyncio.run(main())
