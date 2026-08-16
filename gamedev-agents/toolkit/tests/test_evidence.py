"""Tests for the evidence envelope.

These are the load-bearing tests of the whole toolkit. The claim the cluster
makes is "a figure cannot lose its provenance"; if these pass, the claim is
mechanically true rather than aspirational.

Run:  python3 -m pytest gamedev-agents/toolkit/tests -q
  or: python3 gamedev-agents/toolkit/tests/test_evidence.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gdx import Evidence, EvidenceError, Range, ua_payback, wilson_interval, worst_tier  # noqa: E402


def ev(value=1, tier="A", limits=("some limit",), **kw) -> Evidence:
    return Evidence(
        value=value, tier=tier, source="test", method="test", limits=limits, **kw
    )


# ── construction refuses bad provenance ─────────────────────────────────────


def test_rejects_empty_limits():
    """The limits field is the one that gets dropped in real workflows."""
    for bad in ((), ("",), ("   ",)):
        try:
            Evidence(value=1, tier="A", source="s", method="m", limits=bad)
        except EvidenceError:
            continue
        raise AssertionError(f"limits={bad!r} should have been rejected")


def test_rejects_missing_source_and_method():
    for kw in ({"source": "", "method": "m"}, {"source": "s", "method": "  "}):
        try:
            Evidence(value=1, tier="A", limits=("l",), **kw)
        except EvidenceError:
            continue
        raise AssertionError(f"{kw} should have been rejected")


def test_rejects_unknown_tier():
    try:
        Evidence(value=1, tier="S", source="s", method="m", limits=("l",))
    except EvidenceError:
        return
    raise AssertionError("tier 'S' should have been rejected")


# ── the tier never improves in transit ──────────────────────────────────────


def test_derive_takes_worst_tier():
    """Rule 1 of the handoff contract, mechanically enforced."""
    a = ev(tier="A", limits=("a-limit",))
    c = ev(tier="C", limits=("c-limit",))
    out = a.derive("combined", method="m", others=[c])
    assert out.tier == "C", f"A + C must yield C, got {out.tier}"


def test_derive_chain_cannot_launder_a_tier():
    """The specific cluster failure: Tier C becomes Tier A across two hops."""
    c = ev(tier="C", limits=("modeled estimate, wide band",))
    hop1 = c.derive("x", method="hop 1")
    hop2 = hop1.derive("y", method="hop 2")
    hop3 = hop2.derive("z", method="hop 3")
    assert hop3.tier == "C", "a modeled estimate must still be Tier C three hops later"


def test_no_api_exists_to_raise_a_tier():
    """There must be no parameter that lets a caller set a better tier."""
    import inspect

    sig = inspect.signature(Evidence.derive)
    assert "tier" not in sig.parameters, "derive() must not accept a tier override"


def test_worst_tier_ordering():
    assert worst_tier(["A", "B"]) == "B"
    assert worst_tier(["A", "D", "B"]) == "D"
    assert worst_tier(["A"]) == "A"


# ── limits are never dropped ────────────────────────────────────────────────


def test_derive_unions_limits():
    """Rule 2: a derived figure inherits every input's constraints."""
    a = ev(tier="A", limits=("limit-a",))
    b = ev(tier="A", limits=("limit-b",))
    out = a.derive("x", method="m", others=[b], extra_limits=("limit-c",))
    for want in ("limit-a", "limit-b", "limit-c"):
        assert want in out.limits, f"{want} was dropped"


def test_derive_deduplicates_limits():
    a = ev(limits=("shared",))
    b = ev(limits=("shared",))
    out = a.derive("x", method="m", others=[b])
    assert list(out.limits).count("shared") == 1


def test_render_always_shows_limits():
    text = ev(limits=("the caveat",)).render()
    assert "the caveat" in text and "Tier A" in text


# ── arithmetic produces ranges ──────────────────────────────────────────────


def test_range_multiplication_widens():
    """Rule 3: uncertainty compounds; it must not silently vanish."""
    out = Range(0.4, 0.6) * Range(10.0, 20.0)
    assert (out.low, out.high) == (4.0, 12.0)
    assert out.spread > 0


def test_range_rejects_inverted():
    try:
        Range(5, 1)
    except EvidenceError:
        return
    raise AssertionError("inverted range should have been rejected")


def test_ua_payback_flags_straddling_break_even():
    """The honest answer when inputs don't determine the decision."""
    out = ua_payback(cpi=Range(0.4, 0.8), conversion_rate=Range(0.01, 0.05), arppu=Range(10, 30))
    assert "STRADDLES BREAK-EVEN" in out["verdict"], out
    assert "–" in out["payback_ratio"], "must be reported as an interval"


def test_ua_payback_can_be_decisive():
    out = ua_payback(cpi=Range(0.5, 0.6), conversion_rate=Range(0.10, 0.12), arppu=Range(40, 50))
    assert out["verdict"].startswith("profitable"), out


# ── Wilson interval ─────────────────────────────────────────────────────────


def test_wilson_is_wide_at_small_n():
    """9/10 looks like 90%. It is not 90%."""
    iv = wilson_interval(9, 10)
    assert iv.low < 0.70, f"small-n lower bound should be far below 0.9, got {iv.low}"
    assert iv.high > 0.95


def test_wilson_narrows_at_large_n():
    small = wilson_interval(900, 1000)
    tiny = wilson_interval(9, 10)
    assert (small.high - small.low) < (tiny.high - tiny.low)


def test_wilson_handles_extremes():
    """Zero successes must not produce a degenerate zero-width interval."""
    iv = wilson_interval(0, 20)
    assert iv.low == 0.0 and iv.high > 0.0
    iv = wilson_interval(20, 20)
    assert iv.high == 1.0 and iv.low < 1.0


def _main() -> int:
    fns = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    failed = 0
    for name, fn in fns:
        try:
            fn()
            print(f"  ok    {name}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"  FAIL  {name}: {exc}")
    print(f"\n{len(fns) - failed}/{len(fns)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_main())
