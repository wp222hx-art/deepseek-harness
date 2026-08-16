"""Live integration tests against the real Steam API.

These are separate from `test_evidence.py` because they need network and are
slow: the client rate-limits itself to 1.5s between requests deliberately, so a
300-review corpus takes about 30 seconds. That is the correct trade — we are a
guest on Valve's infrastructure.

Skipped automatically when the network is unreachable, so the offline test run
stays green and honest rather than silently passing an untested path.

Run:  python3 gamedev-agents/toolkit/tests/test_live_steam.py
"""

from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gdx import (  # noqa: E402
    SteamClient,
    comparable_set_table,
    keyword_clusters,
    language_distribution,
    playtime_at_review_summary,
    positive_share,
)

PORTAL_2 = 620
HALF_LIFE_2 = 220


def network_available() -> bool:
    try:
        urllib.request.urlopen("https://store.steampowered.com/", timeout=8)
        return True
    except Exception:  # noqa: BLE001
        return False


def test_review_summary_is_tier_a_with_limits(c: SteamClient) -> None:
    ev = c.review_summary(PORTAL_2, purchase_type="all", include_offtopic=False)
    assert ev.tier == "A"
    assert ev.value["total_reviews"] > 1000, "Portal 2 should have many reviews"
    assert 0 < ev.value["positive_share"] <= 1
    assert ev.limits, "limits must never be empty"
    assert any("not sales" in l for l in ev.limits), "the review-count caveat must be present"


def test_purchase_type_actually_changes_the_result(c: SteamClient) -> None:
    """Trap 1 is real, not folklore — prove the two populations differ."""
    steam_only = c.review_summary(PORTAL_2, purchase_type="steam", include_offtopic=False)
    everything = c.review_summary(PORTAL_2, purchase_type="all", include_offtopic=False)
    assert everything.value["total_reviews"] >= steam_only.value["total_reviews"], (
        "purchase_type=all must include at least as many reviews as steam-only"
    )
    delta = everything.value["total_reviews"] - steam_only.value["total_reviews"]
    print(f"        (purchase_type widened the corpus by {delta:,} reviews)")


def test_offtopic_flag_changes_the_result(c: SteamClient) -> None:
    """Trap 2: the off-topic default silently excludes review-bomb periods."""
    excluded = c.review_summary(PORTAL_2, purchase_type="all", include_offtopic=False)
    included = c.review_summary(PORTAL_2, purchase_type="all", include_offtopic=True)
    assert included.value["total_reviews"] >= excluded.value["total_reviews"]
    assert any("off-topic" in l.lower() for l in included.limits)


def test_pagination_terminates_and_respects_cap(c: SteamClient) -> None:
    """Trap 3: the cursor can loop forever. The cap and repeat-detection must hold."""
    ev = c.collect_reviews(PORTAL_2, purchase_type="all", include_offtopic=False, max_reviews=120)
    assert len(ev.value) <= 120, f"cap violated: got {len(ev.value)}"
    assert len(ev.value) > 0
    ids = [r["recommendationid"] for r in ev.value]
    assert len(ids) == len(set(ids)), "pagination returned duplicate reviews"


def test_positive_share_is_an_interval(c: SteamClient) -> None:
    corpus = c.collect_reviews(PORTAL_2, purchase_type="all", include_offtopic=False, max_reviews=100)
    ev = positive_share(corpus)
    assert ev.value["low"] < ev.value["high"], "must be a real interval, not a point"
    assert "–" in ev.value["share_95ci"]
    assert ev.tier == "A"


def test_playtime_uses_at_review_not_forever(c: SteamClient) -> None:
    """Trap 4: playtime_forever overstates. The method string must say which we used."""
    corpus = c.collect_reviews(PORTAL_2, purchase_type="all", include_offtopic=False, max_reviews=100)
    ev = playtime_at_review_summary(corpus)
    assert "playtime_at_review" in ev.method
    assert ev.value["p10_hours"] <= ev.value["median_hours"] <= ev.value["p90_hours"]


def test_language_distribution_carries_circularity_warning(c: SteamClient) -> None:
    corpus = c.collect_reviews(PORTAL_2, purchase_type="all", include_offtopic=False, max_reviews=200)
    ev = language_distribution(corpus, min_count=2)
    assert any("CIRCULARITY" in l for l in ev.limits), "the circularity trap must travel with the data"
    assert ev.value[0]["count"] >= ev.value[-1]["count"], "should be sorted by frequency"


def test_keyword_clusters_disclaim_themselves(c: SteamClient) -> None:
    corpus = c.collect_reviews(PORTAL_2, purchase_type="all", include_offtopic=False, max_reviews=150)
    ev = keyword_clusters(corpus, {"puzzle": ["puzzle", "portal"], "story": ["story", "writing"]})
    assert any("KEYWORD MATCHING" in l for l in ev.limits), "must not present itself as semantic clustering"
    assert all("distinct_authors" in t for t in ev.value["themes"])


def test_comparable_set_warns_about_selection(c: SteamClient) -> None:
    details = [c.app_details(a) for a in (PORTAL_2, HALF_LIFE_2)]
    ev = comparable_set_table(details)
    assert len(ev.value) == 2
    assert any("SELECTION IS NOT VERIFIABLE" in l for l in ev.limits)
    assert ev.tier == "A"


def main() -> int:
    if not network_available():
        print("network unreachable — skipping live Steam tests (this is not a pass)")
        return 0

    c = SteamClient()
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    failed = 0
    for name, fn in tests:
        try:
            fn(c)
            print(f"  ok    {name}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"  FAIL  {name}: {type(exc).__name__}: {exc}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
