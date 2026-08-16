"""Analysis primitives that keep their provenance.

Each function here corresponds to a method a SKILL.md prescribes. The reason
they are code and not prose: the statistical mistakes these prevent are the
ones that look right. A naive positive-share on 40 reviews reads as a number;
a Wilson interval on it reads as the honest "we don't know yet" that it is.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Iterable, Sequence

from .evidence import Evidence, Range

# ── proportion estimation ───────────────────────────────────────────────────


def wilson_interval(successes: int, total: int, z: float = 1.96) -> Range:
    """Wilson score interval for a binomial proportion.

    Used instead of the naive successes/total because the naive figure is
    catastrophically overconfident at small n, which is exactly where game
    analysis lives: a new title with 40 reviews, a language cohort with 12.

    9/10 positive is a naive 90%. Its Wilson 95% interval is roughly 60%–98% —
    the same number, reported honestly.
    """
    if total <= 0:
        raise ValueError("total must be positive")
    if not 0 <= successes <= total:
        raise ValueError("successes must be within [0, total]")

    p = successes / total
    z2 = z * z
    denom = 1 + z2 / total
    centre = (p + z2 / (2 * total)) / denom
    margin = (z * math.sqrt(p * (1 - p) / total + z2 / (4 * total * total))) / denom
    return Range(max(0.0, centre - margin), min(1.0, centre + margin))


def positive_share(reviews_ev: Evidence) -> Evidence:
    """Positive share of a review corpus, as an interval, never a point."""
    rows = reviews_ev.value
    total = len(rows)
    if total == 0:
        raise ValueError("empty review corpus")
    pos = sum(1 for r in rows if r.get("voted_up"))
    interval = wilson_interval(pos, total)

    return reviews_ev.derive(
        {
            "positive": pos,
            "total": total,
            "share_95ci": str(interval),
            "low": interval.low,
            "high": interval.high,
        },
        method=f"Wilson score 95% interval on {pos}/{total} positive",
        extra_limits=(
            "reported as an interval because a point estimate on a finite sample "
            "invites false precision, especially below a few hundred reviews",
        ),
        n=total,
    )


# ── language distribution ───────────────────────────────────────────────────


def language_distribution(reviews_ev: Evidence, *, min_count: int = 1) -> Evidence:
    """Review-language shares — the input to localization priority.

    `localization-strategy` requires this be read comparatively, never alone:
    a title that never shipped a language shows few reviews in it, so the low
    share is caused by the missing localization rather than a missing audience.
    That circularity is stated in the limits so it travels with the number.
    """
    rows = reviews_ev.value
    counts = Counter(r.get("language", "unknown") for r in rows)
    total = sum(counts.values())
    if total == 0:
        raise ValueError("empty review corpus")

    dist = []
    for lang, c in counts.most_common():
        if c < min_count:
            continue
        ci = wilson_interval(c, total)
        dist.append({"language": lang, "count": c, "share": c / total, "share_95ci": str(ci)})

    return reviews_ev.derive(
        dist,
        method=f"frequency of the `language` field over {total:,} reviews, Wilson 95% CI per language",
        extra_limits=(
            "CIRCULARITY: a title that never shipped a language shows few reviews in "
            "it. A low share is evidence about localization presence at least as much "
            "as about audience size. Read only against a comparable set split by "
            "whether each title shipped the language.",
            "review language is the reviewer's Steam client language, which is a proxy "
            "for — not identical to — their preferred play language",
        ),
        n=total,
    )


# ── engagement ──────────────────────────────────────────────────────────────


def playtime_at_review_summary(reviews_ev: Evidence) -> Evidence:
    """Distribution of playtime AT REVIEW, in hours.

    Deliberately uses `playtime_at_review` rather than `playtime_forever`.
    Trap 4: `playtime_forever` is playtime now, so a review written at 20
    minutes by someone who later played 300 hours reports 300. Using it to
    answer "how long before players formed this opinion" inverts the answer.

    Percentiles, not a mean: playtime distributions are heavily right-skewed
    and the mean describes nobody.
    """
    vals = sorted(
        (r.get("author", {}).get("playtime_at_review") or 0) / 60.0
        for r in reviews_ev.value
        if r.get("author", {}).get("playtime_at_review") is not None
    )
    if not vals:
        raise ValueError("no playtime_at_review values present")

    def pct(p: float) -> float:
        if len(vals) == 1:
            return vals[0]
        idx = p / 100 * (len(vals) - 1)
        lo, hi = int(math.floor(idx)), int(math.ceil(idx))
        return vals[lo] + (vals[hi] - vals[lo]) * (idx - lo)

    return reviews_ev.derive(
        {
            "n": len(vals),
            "p10_hours": round(pct(10), 2),
            "median_hours": round(pct(50), 2),
            "p90_hours": round(pct(90), 2),
            "under_1h_share": round(sum(1 for v in vals if v < 1) / len(vals), 4),
            "under_2h_share": round(sum(1 for v in vals if v < 2) / len(vals), 4),
        },
        method="percentiles of author.playtime_at_review (hours); mean deliberately "
        "omitted because the distribution is right-skewed and the mean describes nobody",
        extra_limits=(
            "the under-2h share is notable because it is Steam's no-questions refund "
            "window; a review written inside it is by someone who could still refund",
        ),
        n=len(vals),
    )


# ── theme clustering ────────────────────────────────────────────────────────


def keyword_clusters(
    reviews_ev: Evidence,
    themes: dict[str, Sequence[str]],
    *,
    voted_up: bool | None = None,
    max_playtime_hours: float | None = None,
) -> Evidence:
    """Count reviews mentioning each theme, by DISTINCT AUTHOR.

    `community-management` requires counting distinct authors rather than
    posts: one motivated player producing forty posts is one player. The Steam
    corpus is one-review-per-author per app, so this is mostly a guard for when
    the same method is pointed at forums.

    This is keyword matching, not semantic clustering, and it is honest about
    that in the limits. It is a triage tool for finding candidate themes to
    hand-verify — never a measurement to report on its own.
    """
    rows = reviews_ev.value
    pool = []
    for r in rows:
        if voted_up is not None and bool(r.get("voted_up")) != voted_up:
            continue
        if max_playtime_hours is not None:
            pt = (r.get("author", {}).get("playtime_at_review") or 0) / 60.0
            if pt > max_playtime_hours:
                continue
        pool.append(r)

    if not pool:
        raise ValueError("filter selected no reviews")

    out = []
    for theme, words in themes.items():
        pat = re.compile("|".join(re.escape(w) for w in words), re.I)
        authors = {
            r.get("author", {}).get("steamid") or r.get("recommendationid")
            for r in pool
            if pat.search(r.get("review") or "")
        }
        ci = wilson_interval(len(authors), len(pool))
        out.append(
            {
                "theme": theme,
                "distinct_authors": len(authors),
                "share": len(authors) / len(pool),
                "share_95ci": str(ci),
            }
        )
    out.sort(key=lambda x: -x["distinct_authors"])

    filters = []
    if voted_up is not None:
        filters.append(f"voted_up={voted_up}")
    if max_playtime_hours is not None:
        filters.append(f"playtime_at_review <= {max_playtime_hours}h")

    return reviews_ev.derive(
        {"pool_size": len(pool), "filters": filters, "themes": out},
        method=(
            "case-insensitive keyword match per theme, counted by DISTINCT AUTHOR over "
            f"a pool of {len(pool):,} reviews"
            + (f" filtered to {', '.join(filters)}" if filters else "")
        ),
        extra_limits=(
            "KEYWORD MATCHING, NOT SEMANTIC CLUSTERING. It misses paraphrase, is fooled "
            "by negation ('the tutorial is NOT too long' matches 'tutorial'), and splits "
            "one issue across wordings. Treat every cluster as a CANDIDATE to verify by "
            "reading the matched reviews — never report these shares as a finding.",
            "themes are supplied by the caller, so this measures the caller's hypotheses "
            "and is blind to any problem nobody thought to name",
        ),
        n=len(pool),
    )


# ── comparable sets ─────────────────────────────────────────────────────────


def comparable_set_table(details: Iterable[Evidence]) -> Evidence:
    """Assemble app-details Evidence into one comparable-set table.

    `market-research` demands the selection criteria be fixed BEFORE outcomes
    are seen, and that failures be included. Code cannot enforce either — they
    are decisions made before this function is called — so the limits say so
    plainly rather than letting the tidy table imply a rigour it cannot verify.
    """
    items = list(details)
    if not items:
        raise ValueError("empty comparable set")

    rows = [e.value for e in items]
    base, *rest = items
    return base.derive(
        rows,
        others=rest,
        method=f"comparable-set table over {len(rows)} titles from Steam appdetails",
        extra_limits=(
            "SELECTION IS NOT VERIFIABLE FROM THIS TABLE. State the criteria that were "
            "fixed before outcomes were seen, and confirm that titles which "
            "underperformed are present. A set assembled from successes measures only "
            "the assembler's hindsight.",
            f"n={len(rows)} titles — small sets give wide intervals on every derived "
            "share; do not report a median of this table as a market figure",
        ),
        n=len(rows),
    )


# ── UA arithmetic ───────────────────────────────────────────────────────────


def ua_payback(
    cpi: Range | float,
    conversion_rate: Range | float,
    arppu: Range | float,
) -> dict[str, Any]:
    """Revenue per install and payback ratio, as intervals.

    `liveops-analytics` forbids multiplying three point estimates: the product
    carries none of their uncertainty, and that is how a business case becomes
    fiction. Inputs are coerced to Ranges so the output is always an interval,
    and `spread` is returned so a reader can see how wide it actually is.
    """

    def as_range(x: Range | float) -> Range:
        return x if isinstance(x, Range) else Range(float(x), float(x))

    cpi_r, conv_r, arppu_r = as_range(cpi), as_range(conversion_rate), as_range(arppu)
    rev = conv_r * arppu_r
    ratio = Range(
        rev.low / cpi_r.high if cpi_r.high else float("inf"),
        rev.high / cpi_r.low if cpi_r.low else float("inf"),
    )
    return {
        "revenue_per_install": str(rev),
        "payback_ratio": str(ratio),
        "payback_spread": round(ratio.spread, 2),
        "verdict": (
            "profitable across the whole input range"
            if ratio.low > 1
            else "unprofitable across the whole input range"
            if ratio.high < 1
            else "STRADDLES BREAK-EVEN — the inputs do not determine whether this is "
            "profitable. Narrow the inputs before deciding."
        ),
    }
