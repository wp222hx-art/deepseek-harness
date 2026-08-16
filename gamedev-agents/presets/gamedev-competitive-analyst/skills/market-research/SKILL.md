---
name: market-research
description: Competitive landscape, genre sizing, positioning, pricing, and opportunity assessment for a game concept or shipped title. Use this Skill when asked whether a concept has a market, who the real competitors are, how a genre is trending, what to price at, or whether a market segment is saturated. Enforces source hierarchy, forbids fabricated market-size figures, and requires every conclusion to name the evidence that would overturn it.
---

# Market Research

Market analysis is where fabrication is most tempting and most expensive. A confident
"the co-op survival market is worth $2.1B and growing 14% annually" that traces to nothing has
sunk real budgets.

Read `evidence-discipline` first. This skill adds domain-specific procedure.

## Where numbers may come from

| Question | Legitimate source | Tier |
|---|---|---|
| What shipped in this genre, when, on what platform | IGDB (4 req/s), Steam appdetails | A |
| How was it received | Steam review API | A |
| Roughly how many people own it | SteamSpy — bands only | C |
| Mobile revenue/download scale | Sensor Tower, Adjust free tiers | B |
| Total market sizing / forecasts | Newzoo, Sensor Tower | B |
| Developer/industry sentiment | GDC State of the Game Industry (2,300+ respondents) | B |
| Actual competitor sales/revenue | **Does not exist publicly** | — |

Full field-level detail and verified limits: `docs/data-sources.md`.

## The four questions every market assessment must answer

Anything less is atmosphere, not analysis.

1. **Who exactly are the comparable titles?** Named, with appid/IGDB id, release date, price,
   and review counts. "Games like Hades" is not a comparable set; a list of 12 titles with
   their data is.
2. **How were they actually received?** Steam review data, Tier A, not press narrative.
   Critical reception and commercial reception diverge constantly.
3. **What is the observable size range?** Explicit bands with error bars and stated method.
   Never a point estimate for someone else's title.
4. **What would make this conclusion wrong?** Name the falsifying evidence. If nothing could
   falsify it, it is not a finding.

## Building a defensible comparable set

Selection is the highest-leverage and most-abused step. A hand-picked set proves anything.

**Define inclusion criteria before looking at outcomes.** Write them down, then apply them.
Typical axes: genre/subgenre tags, core loop, session length, price band, platform, release
window, team scale, art direction.

**Include the failures.** This is the single most important rule in market research. A set
containing only successful titles measures nothing except that success exists. If 40 titles
match the criteria and 6 succeeded, the base rate is 15% — and *that* is the finding.

**Disclose the survivorship problem you cannot solve.** Cancelled and never-shipped projects
are invisible in every public dataset. Every base rate computed from shipped titles is an
overestimate of success probability. State this explicitly.

**Show the excluded.** List what matched loosely and why you dropped it. This lets a reader
detect cherry-picking.

## Sizing without fabricating

You cannot know another title's sales. You can bound them, with disclosed assumptions.

### Review-count proxy

Steam review counts are Tier A facts. Converting them to sales requires a review-to-sale ratio
that **varies by roughly an order of magnitude** across genre, price, region, and era.

Therefore: never apply a single ratio and present a number. Apply a **range**, show the range,
and label the output a range.

```
Title X: 4,182 reviews [Tier A, Steam, 2026-08-16]
Applying a 1:20-1:60 review-to-sale range: roughly 84,000-251,000 units.
This is a THREE-FOLD spread and is not a sales estimate. It bounds an order of magnitude.
The ratio is unstable across genre/price/region; no public dataset fixes it precisely.
```

### SteamSpy bands

Usable only as an order-of-magnitude cross-check, always with its stated limits:
owned ≠ sold, free-weekend inflation (up to ~25M phantom owners, and revocation lag can make
counts *fall*), unreliable below 30,000 owners, explicitly unreliable for recent releases.

If two independent Tier C methods agree on magnitude, confidence in the *magnitude* rises.
They still do not produce a number.

### What never to do

- Multiply an estimated unit count by full price. Ignores discounts (most units sell on sale),
  regional pricing, the platform cut (~30%), refunds, VAT, and bundles. Errors here routinely
  exceed 5x.
- Present a modeled estimate with more precision than its input.
- Cite a market-size figure you cannot attribute to a named, dated report.

## Genre trend analysis

Trends need a **time series**, not a snapshot.

Build release cohorts by quarter and track: title count (supply), median review count
(demand per title), median positive share (satisfaction), price distribution.

The diagnostic pattern that matters:

- Supply rising, demand-per-title falling → saturation. Late entrants face worse economics
  than the early cohort that generated the "hot genre" narrative.
- Supply flat, demand-per-title rising → genuine underserved demand.
- Both rising → real expansion, the rarest and best case.

**The trap**: a genre becomes visible in discourse *after* the winners shipped. By the time it
reads as "hot", the cohort competing against saturated supply is the one you are joining.
Always compare the current cohort's economics to the cohort that created the narrative — not
to the narrative.

## Pricing

Price from observable comparables, not from cost or aspiration.

Assemble: price at launch, current price, discount depth and frequency, review count, positive
share, and estimated content volume for each comparable.

Report the **distribution** — median and quartiles — not a single recommended price. Then state
where the concept sits on content volume and production value relative to that distribution,
and what price that position implies.

Discount behavior is often more consequential than launch price. A title that launched at $25
and lives at 60% off has a real ASP near $10, and its comparables are $10 titles.

## Honest opportunity assessment

The useful output is not "yes there is a market". It is a structured risk statement.

```
## Opportunity: <concept>

### Comparable set
<N> titles matching <written criteria>. Inclusion rules stated before outcomes examined.
Successes: <n>. Underperformers: <n>. Base rate: <n/N>.
Excluded and why: <list>
Survivorship caveat: cancelled/unshipped projects invisible; true base rate is LOWER.

### Observable demand
Median reviews per title: <x> [Tier A]
Distribution: <p25/median/p75> — note whether mean is dragged by one outlier
Trend across cohorts: <direction, with the quarterly series>

### Supply trend
Releases per quarter: <series>
Verdict: <saturating / stable / expanding>, from the supply-vs-demand-per-title pattern

### Size range
<Range> from <method>, <error characteristics>. This is a range, not a figure.

### Differentiation
What the comparable set does NOT do: <from review complaint clusters, Tier A>
Whether the concept addresses it: <assessment>

### What would overturn this
- <specific falsifying observation>
- <specific falsifying observation>

### Confidence
<High/Medium/Low>, because <the specific weakest link in the chain>
```

## Refusals

When asked for something unobtainable, refuse and redirect rather than inventing:

```
Competitor X's revenue is not public. Only the publisher and platform hold it.

What I can produce:
1. Review-count-derived unit range [Tier C], ~3x spread, assumptions stated
2. SteamSpy owner band [Tier C], with its documented limits
3. Reception quality and complaint structure [Tier A] — often the more decisive
   input for a positioning decision than the revenue number you asked for

I will present 1 and 2 as ranges. I will not present either as revenue.
```

Redirecting to the *better available question* is usually more valuable than the estimate
that was requested. Positioning decisions rarely hinge on a competitor's exact revenue; they
hinge on what that competitor's players complain about — which is Tier A and obtainable.
