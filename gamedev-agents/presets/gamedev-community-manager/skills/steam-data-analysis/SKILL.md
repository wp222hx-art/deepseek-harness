---
name: steam-data-analysis
description: Query and analyze real Steam data — reviews, sentiment, playtime at review, review bombs, competitor catalogs, pricing and tags. Use this Skill for any question about how a PC title is actually being received, what players complain about, how a competitor's reception evolved, or what a genre's Steam landscape looks like. Contains verified endpoints, exact parameters, pagination that terminates, and the four traps that silently invalidate naive review analysis.
---

# Steam Data Analysis

Steam's public review API is the single richest source of **real, first-party player feedback**
available without a partner agreement. Used correctly it supports serious analysis. Used naively
it produces confidently wrong answers.

Read `evidence-discipline` first. Everything here is Tier A **measurement** — which makes
sloppiness here especially damaging, because the output looks authoritative.

## Endpoint

```
GET https://store.steampowered.com/appreviews/<appid>?json=1
```

No authentication. Be polite: throttle to ~1 req/sec and cache aggressively.

### Parameters (verified against Steamworks documentation)

| Parameter | Values | Default | Notes |
|---|---|---|---|
| `filter` | `recent` \| `updated` \| `all` | `all` | **`all` never terminates** — see Trap 3 |
| `language` | Steam API language code, or `all` | — | `schinese`, `japanese`, `german`, … |
| `day_range` | 1–**365** | — | Only valid with `filter=all` |
| `cursor` | `*` first, then echo returned value | `*` | **URL-encode it** — contains special chars |
| `review_type` | `all` \| `positive` \| `negative` | `all` | |
| `purchase_type` | `all` \| `steam` \| `non_steam_purchase` | **`steam`** | **Not `all`** — see Trap 1 |
| `num_per_page` | up to **100** | 20 | |
| `filter_offtopic_activity` | `0` to include review bombs | filtered out | See Trap 2 |

### Response fields worth knowing

`query_summary` (first request only): `num_reviews`, `review_score`, `review_score_desc`,
`total_positive`, `total_negative`, `total_reviews`.

Each review: `recommendationid`, `language`, `review`, `voted_up`, `votes_up`, `votes_funny`,
`weighted_vote_score`, `comment_count`, `timestamp_created`, `timestamp_updated`,
`steam_purchase`, `received_for_free`, `written_during_early_access`, `developer_response`,
`timestamp_dev_responded`, `primarily_steam_deck`.

Author block: `steamid`, `num_games_owned`, `num_reviews`, `playtime_forever`,
`playtime_last_two_weeks`, **`playtime_at_review`**, `deck_playtime_at_review`, `last_played`.

`playtime_at_review` is the most analytically valuable field in the entire payload. It is the
only public signal of *how much the player had actually experienced when they formed this
opinion*.

## The four traps

These are not edge cases. Each one silently changes the answer.

### Trap 1 — `purchase_type` defaults to `steam`

You are excluding keys, gifts, bundles, and retail activations by default. For a title with
heavy key distribution (influencer campaigns, Humble bundles, retail), the default view can
miss a large share of the player base — and key recipients often review differently from
direct purchasers.

Always state which population you measured. If comparing two titles, ensure both used the same
`purchase_type`.

### Trap 2 — review bombs are hidden by default

`filter_offtopic_activity` defaults to filtering out reviews Valve flagged as off-topic
activity. This is usually what you want for product sentiment.

But if the question is *"what happened during that controversy"*, the default returns exactly
nothing about it. Pass `filter_offtopic_activity=0` when investigating a reputational event —
and say clearly which mode produced your numbers, because the two views can differ sharply.

### Trap 3 — `filter=all` never terminates

`filter=all` sorts by helpfulness with sliding windows and **will always find results to
return**. Paginating it is an infinite loop that silently repeats content.

For a complete dump, use `filter=recent` or `filter=updated`. Those terminate with an empty
list. Stop when `reviews` is empty **or** the cursor stops changing — implement both, since
either can be the practical terminator.

### Trap 4 — `playtime_forever` overstates engagement at review time

`playtime_forever` keeps accumulating after the review was written. A player who reviewed at
30 minutes and later played 80 hours appears as an 80-hour reviewer.

For "how much had they played when they judged the game", use **`playtime_at_review`**, always.

## Correct pagination

```python
import time, requests
from urllib.parse import quote

def fetch_reviews(appid, max_reviews=5000, language="all",
                  purchase_type="all", include_offtopic=False):
    """Terminating pagination over Steam reviews.

    Uses filter=recent because filter=all never exhausts (Trap 3).
    Returns (reviews, query_summary).
    """
    out, cursor, summary = [], "*", None
    while len(out) < max_reviews:
        r = requests.get(
            f"https://store.steampowered.com/appreviews/{appid}",
            params={
                "json": 1,
                "filter": "recent",            # terminates; 'all' does not
                "language": language,
                "purchase_type": purchase_type,
                "num_per_page": 100,           # documented maximum
                "filter_offtopic_activity": 0 if include_offtopic else 1,
                "cursor": cursor,
            },
            timeout=30,
        )
        r.raise_for_status()
        data = r.json()
        if data.get("success") != 1:
            break
        if summary is None:
            summary = data.get("query_summary", {})

        batch = data.get("reviews", [])
        if not batch:                          # primary terminator
            break
        out.extend(batch)

        nxt = data.get("cursor")
        if not nxt or nxt == cursor:           # secondary terminator
            break
        cursor = nxt
        time.sleep(1.0)                        # be a good citizen

    return out[:max_reviews], summary
```

## Analyses this data genuinely supports

### Engagement-at-judgment distribution

Bucket `playtime_at_review` and split by `voted_up`. This reveals *where* opinion turns.

A large negative mass under 2 hours (the refund window) points at onboarding, performance, or
storefront-expectation mismatch. Negative reviews concentrated at 20h+ point at endgame,
grind, or content exhaustion. These call for completely different fixes, and the distribution
distinguishes them.

Report medians per bucket, not means — playtime is heavily right-skewed.

### Sentiment trend over time

Bucket by `timestamp_created` (weekly or monthly), compute positive share per bucket, and
overlay the title's own event history: patches, price changes, sales, DLC, controversies.

Never attribute a movement to a product change without checking whether a sale or promotion
happened in the same window — discounted cohorts review differently, and sales change *who*
is reviewing, not just how they feel.

### Complaint clustering

Filter `voted_up=false`, then cluster the review text. Report each cluster with its share, a
representative verbatim quote, and the median `playtime_at_review` of its members.

Clusters ranked by share alone mislead. A 5% cluster from 40-hour players may matter more than
a 20% cluster from 15-minute players — or much less, depending on whether you are fixing
conversion or retention. State which objective you ranked for.

### Localization health

Compare positive share per `language`. A language markedly below the title's global average is
a concrete, actionable signal: usually translation quality, missing font/IME support, payment
friction, or absent regional pricing.

Requires enough reviews per language to be meaningful. Below ~100 reviews in a language,
report the count and decline to compute a rate.

### Early Access transition

`written_during_early_access` separates EA-era from post-launch sentiment. This is the honest
way to check whether a 1.0 release actually resolved the EA complaints, rather than reading a
blended lifetime score that hides the transition.

### Developer responsiveness

`developer_response` and `timestamp_dev_responded` show response coverage and latency. Useful
for community-management benchmarking against competitors.

## Sentiment scoring — do not use the raw ratio

The raw positive ratio is unstable at low volume. A title at 9/10 (90%) is not better than one
at 880/1000 (88%); the second is far more certain.

Use the lower bound of the Wilson score interval, which is what Steam itself effectively does:

```python
from math import sqrt

def wilson_lower_bound(positive, total, z=1.96):
    """Lower bound of the 95% Wilson interval. Volume-aware sentiment ranking."""
    if total == 0:
        return 0.0
    p = positive / total
    denom = 1 + z*z/total
    centre = p + z*z/(2*total)
    margin = z * sqrt((p*(1-p) + z*z/(4*total)) / total)
    return (centre - margin) / denom
```

Always report the raw count alongside. A rate without a denominator is not a finding.

## Competitor landscape

For catalog-level questions — what shipped in this genre, at what price, with what tags —
combine:

- `store.steampowered.com/api/appdetails?appids=<id>` — price, genres, tags, release date,
  requirements. Undocumented and throttles hard; cache aggressively.
- **IGDB** (Twitch OAuth, **4 req/sec**) for cross-platform coverage. Steam alone cannot
  answer "what shipped across console and PC".

For owner estimates, SteamSpy is Tier C only. Restate its limits every time: owned ≠ sold,
free-weekend inflation, unreliable below 30,000 owners, unreliable for recent releases.

## Reporting template

```
## <Title> — Steam reception analysis

Data: <N> reviews via store.steampowered.com/appreviews [Tier A], fetched <date>
Parameters: filter=recent, purchase_type=<...>, language=<...>,
            filter_offtopic_activity=<...>
Population caveat: <who is included/excluded by those parameters>

### Measured
- Lifetime: <total_positive>/<total_reviews> (<pct>%), Wilson lower bound <x>%
- Median playtime_at_review: <positive> vs <negative>
- Trend: <per-period positive share>

### Inferred (not measured)
- <hypothesis>, based on <specific field pattern>.
  Steam exposes no cohort retention, so this is inference.

### Confounders checked
- Sales/promotions in window: <yes/no>
- Review-bomb filtering: <mode used>
- EA-vs-1.0 split: <applied/not applicable>

### Recommendation
- <action>, ranked for <objective>
- Would be overturned by: <specific falsifying evidence>
```

The final line is mandatory. A recommendation with no falsifier is opinion.
