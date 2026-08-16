"""Tests for the dispatcher.

The routing table is what the web UI shows the user, so an error here is not a
silent one — it sends a market question to the QA lead in front of the person
who asked it. Three properties matter and are asserted below:

1. it works in both languages, because the cluster is used in Chinese and the
   sources are English;
2. an ambiguous question surfaces as several candidates rather than one
   confident wrong answer;
3. every non-executable role says what is missing, so the UI never has to
   invent an explanation.

Run:  python3 gamedev-agents/toolkit/tests/test_routing.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gdx.routing import (  # noqa: E402
    COMMANDS,
    ROUTE_BY_ID,
    ROUTES,
    route_question,
    routing_table,
    verify_commands_exist,
)


def top(question: str) -> str:
    cands = route_question(question)
    assert cands, f"no route matched: {question!r}"
    return cands[0].route.role_id


# ── the table itself is well-formed ─────────────────────────────────────────


def test_ids_are_unique_and_well_formed():
    ids = [r.role_id for r in ROUTES]
    assert len(ids) == len(set(ids)), "duplicate role_id in ROUTES"
    for rid in ids:
        assert rid.startswith("gamedev-"), rid
        assert rid.islower() and " " not in rid, rid


def test_orchestrator_is_not_a_routee():
    """The orchestrator IS the router. Listing it as a destination would let a
    question be dispatched to the thing doing the dispatching."""
    assert "gamedev-orchestrator" not in ROUTE_BY_ID


def test_every_route_has_patterns_owns_and_tiers():
    for r in ROUTES:
        assert r.patterns, r.role_id
        assert r.owns.strip(), r.role_id
        assert r.tiers, r.role_id
        for t in r.tiers:
            assert t in ("A", "B", "C", "D"), (r.role_id, t)


def test_every_route_states_its_gap():
    """Every role has a limit, including the ones that run. A role that claims
    no gap is a role that has stopped looking for one."""
    for r in ROUTES:
        assert len(r.gap.strip()) > 30, (
            f"{r.role_id} states no usable gap"
        )


def test_executable_is_derived_from_commands_not_declared():
    """The load-bearing test of this module. An earlier draft set this flag by
    hand and promised hardware data the toolkit has no endpoint for."""
    for r in ROUTES:
        assert r.executable == bool(r.commands), r.role_id
    # And it must not be settable: the dataclass is frozen and it is a property.
    try:
        ROUTES[0].executable = True  # type: ignore[misc]
    except AttributeError:
        pass
    else:
        raise AssertionError("executable should not be assignable")


def test_every_named_command_is_implemented():
    """This is what makes `executable` mean something. Without it, a route
    could claim a command that does not exist and still read as runnable."""
    assert verify_commands_exist() == []


def test_commands_declare_the_two_flags_that_must_not_default():
    """purchase_type and include_offtopic have Valve defaults that are wrong
    for analysis. Any review-corpus command must ask the user, not assume."""
    for name in ("summary", "reviews", "languages", "themes"):
        keys = {p.key for p in COMMANDS[name].params}
        assert "purchase_type" in keys, name
        assert "include_offtopic" in keys, name


def test_at_least_one_role_is_blocked():
    """If every role claimed to be executable, the honesty this table exists
    for would have quietly disappeared."""
    blocked = [r.role_id for r in ROUTES if not r.executable]
    assert blocked, "no blocked roles — did someone mark everything executable?"


def test_toolkit_roles_match_the_role_manifest():
    """roles.mjs is the authority on which roles carry `using-the-toolkit`.
    A role that can run commands here but lacks the skill there is a drift
    between the preset layer and the data plane — exactly the failure this
    project keeps catching."""
    for r in ROUTES:
        if r.executable:
            assert "using-the-toolkit" in r.skills, (
                f"{r.role_id} runs commands but does not list using-the-toolkit"
            )


# ── routing works in Chinese ────────────────────────────────────────────────


def test_chinese_questions_reach_the_right_owner():
    cases = {
        "这个品类的市场规模有多大？": "gamedev-market-analyst",
        "帮我拆解一下竞品的做法": "gamedev-competitive-analyst",
        "商店页愿望单转化怎么提升": "gamedev-store-marketer",
        "最近差评很多，社区舆情怎么处理": "gamedev-community-manager",
        "应该优先做哪几个语种的本地化": "gamedev-localization-manager",
        "次日留存掉得厉害，买量还划算吗": "gamedev-liveops-analyst",
        "这个核心循环的数值该怎么调": "gamedev-game-designer",
        "参考这种画风的配色方案": "gamedev-art-director",
        "上主机需要过哪些认证": "gamedev-compliance-officer",
        "帧率在低配机上掉到 30 以下": "gamedev-performance-engineer",
        "崩溃复现流程该怎么建": "gamedev-qa-lead",
    }
    for q, expected in cases.items():
        got = top(q)
        assert got == expected, f"{q!r} -> {got}, expected {expected}"


def test_english_questions_reach_the_right_owner():
    cases = {
        "how big is the market for this genre": "gamedev-market-analyst",
        "teardown of our main competitor": "gamedev-competitive-analyst",
        "improve store page wishlist conversion": "gamedev-store-marketer",
        "player sentiment after the review bomb": "gamedev-community-manager",
        "which languages should we localize into": "gamedev-localization-manager",
        "d1 retention and cpi payback": "gamedev-liveops-analyst",
        "rebalance the core loop economy": "gamedev-game-designer",
        "art style and colour palette references": "gamedev-art-director",
        "console certification requirements": "gamedev-compliance-officer",
        "frame time regression on low spec": "gamedev-performance-engineer",
        "crash triage and repro steps": "gamedev-qa-lead",
    }
    for q, expected in cases.items():
        got = top(q)
        assert got == expected, f"{q!r} -> {got}, expected {expected}"


def test_every_role_is_reachable():
    """A route nobody can reach is dead weight in the UI."""
    reachable = set()
    for q in (
        "市场规模 品类 趋势",
        "竞品 拆解",
        "商店页 愿望单",
        "社区 舆情 差评",
        "本地化 语种",
        "留存 买量 ltv",
        "核心循环 数值 经济",
        "画风 配色",
        "认证 分级 合规",
        "帧率 性能 优化",
        "崩溃 复现 测试",
    ):
        for c in route_question(q, limit=1):
            reachable.add(c.route.role_id)
    missing = {r.role_id for r in ROUTES} - reachable
    assert not missing, f"unreachable routes: {sorted(missing)}"


# ── ambiguity is surfaced, not hidden ───────────────────────────────────────


def test_ambiguous_question_returns_multiple_candidates():
    """This is the design promise the UI depends on: a question spanning two
    domains must not be presented as if it had one obvious owner."""
    cands = route_question("竞品的画风和配色对比")
    ids = [c.route.role_id for c in cands]
    assert len(cands) >= 2, f"expected ambiguity, got {ids}"
    assert "gamedev-art-director" in ids and "gamedev-competitive-analyst" in ids


def test_scores_are_ordered_and_reflect_hits():
    cands = route_question("市场规模、品类趋势、可比集，顺便看看崩溃")
    scores = [c.score for c in cands]
    assert scores == sorted(scores, reverse=True), scores
    assert cands[0].route.role_id == "gamedev-market-analyst"
    assert cands[0].score >= 3, cands[0].matched


def test_matched_tokens_are_reported():
    """The UI shows *why* a route was chosen. Silent routing is unauditable."""
    cands = route_question("愿望单和折扣节奏")
    assert cands[0].matched, "no matched tokens reported"
    assert any("愿望单" in m for m in cands[0].matched)


def test_limit_is_respected():
    assert len(route_question("市场 竞品 画风 崩溃 本地化 留存", limit=2)) == 2


def test_empty_and_unmatched_questions_return_nothing():
    """Returning an empty list lets the UI say 'no owner matched' instead of
    dispatching to whichever role happened to sort first."""
    for q in ("", "   ", None, "zzzz qqqq"):
        assert route_question(q) == [], f"{q!r} should not match"


def test_routing_is_case_insensitive():
    assert top("CPI and LTV payback") == top("cpi and ltv payback")


# ── the serialised table matches the objects ────────────────────────────────


def test_routing_table_is_json_shaped_and_complete():
    import json

    rows = routing_table()
    assert len(rows) == len(ROUTES)
    json.dumps(rows, ensure_ascii=False)  # must be serialisable for the API
    for row, r in zip(rows, ROUTES):
        assert row["role_id"] == r.role_id
        assert row["executable"] is r.executable
        assert row["gap"] == r.gap
        assert row["tiers"] == list(r.tiers)
        assert len(row["commands"]) == len(r.commands)
        for spec in row["commands"]:
            assert spec["returns"].strip(), spec["name"]
            assert spec["params"], spec["name"]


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
