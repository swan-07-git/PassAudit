"""R2/R6: hợp đồng REST, xử lý dữ liệu sai không làm sập dịch vụ, không nhận mật khẩu người dùng."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from passaudit.api.app import app
from passaudit.policy import Policy, count_policy

client = TestClient(app)
LOWER, DIGITS = "abcdefghijklmnopqrstuvwxyz", "0123456789"


def pol(**kw):
    base = {
        "name": "t",
        "classes": [
            {"name": "thường", "chars": LOWER, "required": True},
            {"name": "số", "chars": DIGITS, "required": True},
        ],
        "min_length": 6,
        "max_length": 8,
        "max_run": None,
        "forbidden": [],
        "casefold": False,
    }
    base.update(kw)
    return base


def test_health_and_root_home_and_ui_served():
    assert client.get("/api/health").json()["status"] == "ok"
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 200 and "Kiểm tra một mật khẩu" in r.text  # trang chủ (trước đây chuyển hướng sang /policy/)
    page = client.get("/policy/")
    assert page.status_code == 200 and "PassAudit" in page.text
    assert client.get("/policy/policy.js").status_code == 200


def test_presets_roundtrip():
    presets = client.get("/api/policy/presets").json()
    assert "classes4_len8" in presets
    for p in presets.values():
        assert client.post("/api/policy/validate", json={"policy": p}).json()["ok"] is True


def test_count_matches_core_and_uses_string_bigints():
    body = {"policy": pol(), "guesses_per_second": 1e6}
    r = client.post("/api/policy/count", json=body)
    assert r.status_code == 200
    d = r.json()
    core = count_policy(Policy.from_dict(pol()))
    assert d["total"] == str(core.total) and isinstance(d["total"], str)
    assert [x["count"] for x in d["by_length"]] == [str(core.by_length[l]) for l in sorted(core.by_length)]
    assert d["method"] == "ie" and d["entropy_bits"] == pytest.approx(core.entropy_bits)
    ex = d["explanation"]
    assert ex["applies_exactly"] and ex["result"] == d["by_length"][-1]["count"]  # giải thích khớp N(ℓ=max)
    assert sum(int(t["value"]) for t in ex["terms"]) == int(ex["result"])
    assert d["bruteforce"]["guesses_per_second"] == 1e6


def test_explain_length_selection_and_validation():
    d = client.post("/api/policy/count", json={"policy": pol(), "explain_length": 6}).json()
    assert d["explanation"]["length"] == 6 and d["explanation"]["result"] == d["by_length"][0]["count"]
    bad = client.post("/api/policy/count", json={"policy": pol(), "explain_length": 12})
    assert bad.status_code == 422 and bad.json()["detail"]["code"] == "policy_error"


def test_count_with_automaton_reports_states():
    d = client.post("/api/policy/count", json={"policy": pol(max_run=2, forbidden=["abc"], casefold=True)}).json()
    assert d["method"] == "dfa" and d["n_states"] > 1 and d["explanation"]["applies_exactly"] is False


def test_compare_endpoint():
    a = pol(min_length=8, max_length=8)
    b = pol(min_length=10, max_length=10)
    d = client.post("/api/policy/compare", json={"a": a, "b": b, "guesses_per_second": 1e9}).json()
    assert d["stronger"] == "B" and d["delta_bits"] < 0 and d["log2_ratio"] < 0
    assert d["a"]["time"]["worst_human"] and len(d["rows"]) == 2


def test_bruteforce_time_endpoint():
    p = pol(classes=[{"name": "d", "chars": DIGITS, "required": False}], min_length=6, max_length=6)
    d = client.post("/api/policy/bruteforce-time", json={"policy": p, "guesses_per_second": 1000}).json()
    assert d["total"] == "1000000"
    assert d["worst_human"] == "16.7 phút"  # 10^6 / 10^3 = 1000 giây
    assert d["worst_seconds_sci"] == "1.0000×10^3"


def test_reduction_endpoint():
    d = client.post("/api/policy/reduction", json={"policy": pol()}).json()
    assert d["required_classes"] == ["thường", "số"]
    for r in d["rows"]:
        assert r["lower_bound"] <= r["lost_fraction"] <= r["upper_bound"] + 1e-12


def test_sample_endpoint_valid_and_seeded():
    p = pol(max_run=2)
    one = client.post("/api/policy/sample", json={"policy": p, "count": 20, "seed": 7}).json()
    two = client.post("/api/policy/sample", json={"policy": p, "count": 20, "seed": 7}).json()
    assert one["samples"] == two["samples"] and one["seeded"] is True
    pp = Policy.from_dict(p)
    assert all(pp.is_valid(s) for s in one["samples"])
    unseeded = client.post("/api/policy/sample", json={"policy": p, "count": 5}).json()
    assert unseeded["seeded"] is False and re.match(r"^\d\.\d+×10\^\d+$", unseeded["expected_rejection_trials"])


def test_verify_endpoint():
    p = pol(classes=[{"name": "a", "chars": "ab"}, {"name": "b", "chars": "xy"}], min_length=0, max_length=6, max_run=2, forbidden=["ax"])
    d = client.post("/api/policy/verify", json={"policy": p}).json()
    assert d["all_match"] is True and len(d["rows"]) == 7
    too_big = client.post("/api/policy/verify", json={"policy": pol(min_length=8, max_length=8)})
    assert too_big.status_code == 422 and "vét cạn" in too_big.json()["detail"]["message"]


def test_validate_warns_about_irrelevant_forbidden():
    d = client.post("/api/policy/validate", json={"policy": pol(forbidden=["ABC", "ab"])}).json()
    assert len(d["warnings"]) == 1 and "ABC" in d["warnings"][0]
    d2 = client.post("/api/policy/validate", json={"policy": pol(max_length=1, min_length=1)}).json()
    assert any("lớp bắt buộc" in w for w in d2["warnings"])


# --------------------------------------------------------------- dữ liệu sai ⇒ 422, không 500
@pytest.mark.parametrize(
    "mutate,code",
    [
        (lambda p: p.update(min_length=9, max_length=3), "policy_error"),
        (lambda p: p.update(classes=[{"name": "a", "chars": "aab"}]), "policy_error"),
        (lambda p: p.update(classes=[{"name": "a", "chars": "ab"}, {"name": "b", "chars": "bc"}]), "policy_error"),
        (lambda p: p.update(forbidden=["x" * 100]), "policy_error"),
    ],
)
def test_policy_errors_are_422_with_code(mutate, code):
    p = pol()
    mutate(p)
    r = client.post("/api/policy/count", json={"policy": p})
    assert r.status_code == 422 and r.json()["detail"]["code"] == code and r.json()["detail"]["message"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"policy": 5},
        {"policy": {"classes": [], "min_length": 1, "max_length": 2}},
        {"policy": pol(max_length=10_000)},
        {"policy": pol(max_run=0)},
        {"policy": pol(), "guesses_per_second": 0},
        {"policy": pol(), "guesses_per_second": "abc"},
    ],
)
def test_malformed_input_is_422(payload):
    assert client.post("/api/policy/count", json=payload).status_code == 422


def test_rate_must_be_finite_positive():
    for bad in (0, -5):
        assert client.post("/api/policy/bruteforce-time", json={"policy": pol(), "guesses_per_second": bad}).status_code == 422
    r = client.post("/api/policy/bruteforce-time", content='{"policy": %s, "guesses_per_second": NaN}' % __import__("json").dumps(pol()), headers={"content-type": "application/json"})
    assert r.status_code == 422


def test_too_complex_policy_reports_code():
    many = [{"name": f"c{i}", "chars": chr(97 + i), "required": True} for i in range(16)]
    r = client.post("/api/policy/count", json={"policy": pol(classes=many, min_length=16, max_length=16, max_run=1)})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "too_complex"


def test_empty_policy_sampling_reports_code():
    p = pol(classes=[{"name": "a", "chars": "a"}], min_length=1, max_length=3, forbidden=["a"])
    r = client.post("/api/policy/sample", json={"policy": p})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "empty_policy"


def test_sample_count_limit():
    assert client.post("/api/policy/sample", json={"policy": pol(), "count": 51}).status_code == 422
    assert client.post("/api/policy/sample", json={"policy": pol(), "count": 0}).status_code == 422


def test_api_has_no_field_for_user_passwords():
    """R6: máy chủ không có trường nào nhận mật khẩu người dùng (chỉ nhận chính sách)."""
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    names = {prop.lower() for s in schemas.values() for prop in s.get("properties", {})}
    assert not {n for n in names if re.search(r"pass(word)?|pwd|secret|credential", n)}


def test_launcher_passes_arguments_to_uvicorn(monkeypatch):
    import sys

    import uvicorn

    from passaudit.api import __main__ as launcher

    seen = {}
    monkeypatch.setattr(uvicorn, "run", lambda app, **kw: seen.update(app=app, **kw))
    monkeypatch.setattr(sys, "argv", ["passaudit.api", "--port", "9123"])
    launcher.main()
    assert seen == {"app": "passaudit.api.app:app", "host": "127.0.0.1", "port": 9123}


# ---------------------------------------------------------------- điểm cuối PIN / mẫu / cụm từ / nghiệm thu
def test_pins_patterns_endpoint_matches_literature():
    r = client.get("/api/pins/patterns").json()
    assert r["total_4_9"] == 389112 and r["by_length"]["4"] == 1624 and r["by_length"]["9"] == 140704
    assert client.get("/api/pins/patterns", params={"length": 5}).json()["count"] == 7152
    assert client.get("/api/pins/patterns", params={"length": 10}).status_code == 422


def test_pins_count_and_stats_endpoints():
    assert client.get("/api/pins/count", params={"length": 4}).json()["count"] == "10000"
    assert client.get("/api/pins/count", params={"length": 4, "max_run": 2}).json()["count"] == "9810"
    rows = client.get("/api/pins/stats").json()["rows"]
    assert [x["length"] for x in rows] == [4, 5, 6, 7, 8]


def test_passphrase_entropy_endpoint():
    r = client.get("/api/passphrase/entropy", params={"words": 5}).json()
    assert r["entropy_bits"] == 60.0 and r["wordlist_size"] == 4096
    assert client.get("/api/passphrase/entropy", params={"words": 5, "strip_diacritics": True}).json()["entropy_bits"] < 50
    assert client.get("/api/passphrase/entropy", params={"words": 0}).status_code == 422


def test_no_route_accepts_a_password_to_score():
    paths = {r.path for r in app.routes if hasattr(r, "path")}  # type: ignore[attr-defined]
    assert not any(p.startswith("/api") and ("audit" in p or "score" in p or "check" in p or "breach" in p) for p in paths)


def test_home_page_and_static_pages_served():
    assert "PassAudit" in client.get("/").text
    for p in ("/audit/", "/generate/", "/pins/", "/acceptance/", "/policy/"):
        assert client.get(p).status_code == 200, p
    assert client.get("/data/bloom.bin", headers={"Range": "bytes=0-31"}).content[:4] == b"PABF"


def test_acceptance_endpoint_404_or_json():
    r = client.get("/api/meta/acceptance")
    assert r.status_code in (200, 404)
    if r.status_code == 200:
        assert r.json()["items"]
