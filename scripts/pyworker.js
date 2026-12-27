/* Chạy đúng mã Python đếm chính sách ngay trong trình duyệt (Pyodide, trong Web Worker). Không có máy chủ. */
importScripts("/vendor/pyodide/pyodide.js");
const boot = (async () => {
  const py = await loadPyodide({ indexURL: "/vendor/pyodide/" });
  const lock = await (await fetch("/vendor/pyodide/pyodide-lock.json")).json();
  // chỉ nạp đúng các gói cần (không kéo theo jinja2, httpx…); anyio cần module ssl
  await py.loadPackage("ssl");
  await py.loadPackage(["pydantic", "pydantic-core", "typing-extensions", "typing-inspection", "annotated-types", "fastapi", "starlette", "anyio", "sniffio", "idna"]
    .map((n) => "/vendor/pyodide/" + lock.packages[n].file_name));
  py.unpackArchive(await (await fetch("/vendor/passaudit.zip")).arrayBuffer(), "zip", { extractDir: "/app" });
  await py.runPythonAsync(`
import sys, json
sys.path.insert(0, "/app")
import fastapi.routing, fastapi.dependencies.utils, starlette.concurrency
async def _inline(func, *a, **k):
    return func(*a, **k)
# trình duyệt không có luồng: chạy hàm đồng bộ trực tiếp
for _m in (starlette.concurrency, fastapi.routing, fastapi.dependencies.utils):
    if hasattr(_m, "run_in_threadpool"):
        _m.run_in_threadpool = _inline
from fastapi import FastAPI
from passaudit.api.policy_routes import router, install_error_handlers
app = FastAPI()
install_error_handlers(app)
app.include_router(router)

async def call(method, path, body):
    data = body.encode()
    out = {"status": 500, "body": b""}
    async def receive():
        return {"type": "http.request", "body": data, "more_body": False}
    async def send(m):
        if m["type"] == "http.response.start":
            out["status"] = m["status"]
        elif m["type"] == "http.response.body":
            out["body"] += m.get("body", b"")
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method, "scheme": "http",
             "path": path, "raw_path": path.encode(), "query_string": b"", "root_path": "",
             "headers": [(b"content-type", b"application/json")], "client": ("local", 0), "server": ("local", 80)}
    await app(scope, receive, send)
    return json.dumps([out["status"], out["body"].decode()])
`);
  return py.globals.get("call");
})();
onmessage = async ({ data: { id, method, path, body } }) => {
  try {
    const call = await boot;
    const [status, text] = JSON.parse(await call(method, path, body));
    postMessage({ id, status, text });
  } catch (e) { postMessage({ id, error: String(e) }); }
};
