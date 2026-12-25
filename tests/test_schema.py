from __future__ import annotations

import pytest

from passaudit.policy import CharClass, Policy, PolicyError, presets, standard_classes


def mk(**kw):
    base = dict(classes=(CharClass("a", "ab"), CharClass("b", "cd")), min_length=1, max_length=3)
    base.update(kw)
    return Policy(**base)


def test_sizes_and_alphabet():
    p = Policy(standard_classes(), 8, 8)
    assert p.size == 94 and p.class_sizes == (26, 26, 10, 32)
    assert len(set(p.alphabet)) == 94


@pytest.mark.parametrize(
    "kw,msg",
    [
        (dict(classes=()), "ít nhất một lớp"),
        (dict(min_length=-1), "≥ 0"),
        (dict(min_length=5, max_length=2), "tối đa"),
        (dict(max_run=0), "max_run"),
        (dict(max_run=True), "max_run"),
        (dict(forbidden=("",)), "rỗng"),
        (dict(min_length=True), "số nguyên"),
        (dict(classes=(CharClass("a", "ab"), CharClass("b", "bc"))), "rời nhau"),
        (dict(classes=(CharClass("a", "ab"), CharClass("a", "cd"))), "khác nhau"),
    ],
)
def test_invalid_policy_rejected(kw, msg):
    with pytest.raises(PolicyError, match=msg):
        mk(**kw)


@pytest.mark.parametrize("name,chars", [("", "ab"), ("  ", "ab"), ("x", ""), ("x", "aab")])
def test_invalid_class_rejected(name, chars):
    with pytest.raises(PolicyError):
        CharClass(name, chars)


def test_is_valid_basic():
    p = mk(min_length=2, max_length=3)
    assert p.is_valid("ac") and p.is_valid("bda")
    assert not p.is_valid("ab")  # thiếu lớp b
    assert not p.is_valid("a")  # quá ngắn
    assert not p.is_valid("acac")  # quá dài
    assert not p.is_valid("ax")  # ký tự ngoài Σ


def test_is_valid_not_required_class():
    p = Policy((CharClass("a", "ab", False), CharClass("b", "cd", True)), 1, 3)
    assert p.is_valid("cc") and not p.is_valid("ab")


def test_is_valid_run_and_forbidden():
    p = mk(min_length=0, max_length=6, max_run=2, forbidden=("ad",))
    assert p.is_valid("aacc") and not p.is_valid("aaacc")
    assert not p.is_valid("cadc")
    assert p.is_valid("") is False  # rỗng không chứa đủ lớp bắt buộc


def test_casefold_matching():
    cls = (CharClass("lo", "ab"), CharClass("up", "AB"))
    strict = Policy(cls, 0, 4, forbidden=("ab",), casefold=False)
    folded = Policy(cls, 0, 4, forbidden=("ab",), casefold=True)
    assert strict.is_valid("aAbB") is True and strict.is_valid("ab") is False
    assert folded.is_valid("aBAb") is False  # 'aB' khớp 'ab' khi gập hoa/thường


def test_class_only_and_length_only():
    p = mk(max_run=2, forbidden=("ab",), casefold=True)
    assert not p.class_only().has_extra_constraints
    lo = p.length_only()
    assert lo.required_indices == () and lo.size == p.size


def test_dict_roundtrip_and_presets():
    for p in presets().values():
        assert Policy.from_dict(p.to_dict()) == p


@pytest.mark.parametrize("bad", [{}, {"classes": [{"name": "a"}], "min_length": 1, "max_length": 2}, {"classes": 5}])
def test_from_dict_missing_fields(bad):
    with pytest.raises(PolicyError):
        Policy.from_dict(bad)
