/* Bản web tĩnh: chuyển các lời gọi /api/policy/* sang Web Worker chạy Python. */
(() => {
  const worker = new Worker("/pyworker.js");
  const waiting = new Map();
  let n = 0;
  worker.onmessage = ({ data }) => { waiting.get(data.id)?.(data); waiting.delete(data.id); };
  const real = window.fetch.bind(window);
  window.fetch = (input, init = {}) => {
    const url = new URL(typeof input === "string" ? input : input.url, location.href);
    if (!url.pathname.startsWith("/api/policy/")) return real(input, init);
    return new Promise((resolve, reject) => {
      const id = ++n;
      waiting.set(id, (d) => d.error ? reject(new Error(d.error)) : resolve(new Response(d.text, { status: d.status, headers: { "Content-Type": "application/json" } })));
      worker.postMessage({ id, method: init.method || "GET", path: url.pathname, body: init.body || "" });
    });
  };
})();
