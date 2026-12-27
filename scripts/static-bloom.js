/* Bản web tĩnh: một số dịch vụ lưu trữ kẹt với tệp > 10 MB, nên bộ lọc được chia phần và ghép lại ở đây.
   Luôn tải đủ mọi phần (không phụ thuộc mật khẩu). Nạp trước /pyworker hay /js khác đều được. */
(() => {
  const PARTS = 3;
  const TOTAL = 20000000; // build_site.py kiểm tra con số này
  const real = window.fetch.bind(window);
  window.fetch = async (input, init) => {
    const url = new URL(typeof input === "string" ? input : input.url, location.href);
    if (url.pathname !== "/data/bloom.bin") return real(input, init);
    let i = 0;
    let reader = null;
    const body = new ReadableStream({
      async pull(out) {
        for (;;) {
          if (!reader) {
            if (i === PARTS) return out.close();
            const r = await real(`/data/bloom.part${i++}.bin`);
            if (!r.ok) return out.error(new Error(`bloom: HTTP ${r.status}`));
            reader = r.body.getReader();
          }
          const { done, value } = await reader.read();
          if (!done) return out.enqueue(value);
          reader = null;
        }
      },
    });
    return new Response(body, { headers: { "Content-Length": String(TOTAL) } });
  };
})();
