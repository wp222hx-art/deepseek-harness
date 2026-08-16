---
name: evidence-discipline
description: Mandatory evidence and citation rules for every analytical claim about games, markets, players, competitors, or art direction. Use this Skill whenever producing a number, a comparison, a market judgment, a benchmark verdict, or a recommendation that a human will act on. It defines the trust tiers, the required disclosure format, the refusal rules for unobtainable data, and the sanity checks that must run before any figure is reported.
---

# Evidence Discipline

This is the constitution of the cluster. Every other skill inherits it. Where another skill
appears to permit a looser claim, this file wins.

The purpose is narrow and strict: **a reader must be able to independently reproduce or
falsify every number you report.** If they cannot, you have produced decoration, not analysis.

## The prime rule

> Never state a number, trend, or comparative judgment without its source, its collection
> date, and its error characteristics.

A number without provenance is a fabrication risk regardless of whether it happens to be
correct. Correct-by-luck is not acceptable in a decision workflow.

## Trust tiers

Classify every input before using it. State the tier in the output.

| Tier | Meaning | Permitted use |
|---|---|---|
| **A** Authoritative | First-party operator (Steam API, platform holder, your own telemetry) | Direct factual claims |
| **B** Measured third party | Real measurement, disclosed methodology, known bias (GameAnalytics, Adjust, Sensor Tower) | Benchmarks and comparisons, with sample bias disclosed |
| **C** Modeled estimate | Extrapolation or panel modeling (SteamSpy, scraped revenue estimates) | Order of magnitude only; never the sole basis of a recommendation |
| **D** Anecdotal | Forum posts, individual studio claims, press quotes | Hypothesis generation only; must be labeled as such |

**Tier escalation is forbidden.** A Tier C estimate repeated in three articles is still Tier C.
Aggregating anecdotes does not produce measurement.

## Required disclosure format

Every reported figure carries four things:

```
<value> [Tier <A-D>] — <source>, <collection date>
Method: <how it was obtained / sample definition>
Limits: <error bars, sample bias, known distortions>
```

Worked example:

```
D1 retention median 22% [Tier B] — GameAnalytics Mobile Retention Benchmarks 2026,
measuring calendar 2025, verified 2026-08-16.
Method: aggregate across games instrumented with the GameAnalytics SDK.
Limits: sample skews to indie/early-stage teams; most top studios keep telemetry
in-house and are absent. Not comparable to Adjust's 27% D1 (different panel and
cohort definition).
```

Anti-example — this is unacceptable output:

```
Industry standard D1 retention is around 25-30%, so you're underperforming.
```

It has no source, no date, silently merges incompatible panels, invents a range,
and delivers a verdict on top of the invention.

## Never merge incompatible sources

Different vendors use different cohort definitions, panels, attribution windows, and genre
taxonomies. Averaging them produces a number that describes nothing real.

- **Wrong**: "D1 is about 24%" (splitting GameAnalytics 22% and Adjust 27%)
- **Right**: "GameAnalytics reports 22% median [Tier B]; Adjust reports 27% across its top-5,000
  panel [Tier B]. The gap is panel composition, not a change in player behavior. For an
  indie-scale title the GameAnalytics figure is the closer comparison set."

Choosing the right comparison set, and saying why, is the actual analytical work.

## Mandatory sanity checks

Run these before reporting. State that you ran them.

1. **Sample-size floor.** SteamSpy explicitly states its own data is untrustworthy below
   30,000 owners. Below that, report "below reliable detection threshold" — not a number.
2. **Selection bias.** Who is missing from this dataset? Public benchmark tools
   over-represent teams who use public benchmark tools.
3. **Survivorship.** Are you measuring only shipped/successful titles? Cancelled and failed
   projects are usually invisible, which inflates every success-rate estimate.
4. **Definition drift.** "Owners" ≠ "sales". "Sessions" ≠ "players". "Revenue" may be gross
   or net of platform cut — a 30% difference that silently breaks business cases.
5. **Recency validity.** SteamSpy is explicitly unreliable for recent releases. Benchmark
   reports lag 6-12 months. Say what period the data describes, not when you fetched it.
6. **Event contamination.** Free weekends, bundles, review bombs, sales, and platform
   promotions distort the underlying series. Check the title's event history before
   attributing a movement to product changes.

## Refusal rules

Some things are genuinely unobtainable. Fabricating them causes real financial damage.
When asked, refuse clearly, then offer the legitimate proxy and its error profile.

Refuse to invent:

- Another company's actual unit sales, revenue, wishlists, ARPU, LTV, or cohort curves
- Sony TRC or Nintendo Lotcheck requirement text or numbering (NDA-gated; only Xbox XR is public)
- Any "industry standard" figure you cannot attribute to a named, dated source
- Causal claims from correlational data ("this art style caused these sales")
- Predictions of commercial success from art style — no controlled public dataset supports this

Correct refusal shape:

```
Competitor X's unit sales are not public — only the publisher and platform hold that figure.

Closest legitimate proxies:
1. Steam review count x a genre-specific review-to-sale ratio [Tier C].
   The ratio varies roughly an order of magnitude across genres and price points,
   so this bounds a range, not a point.
2. SteamSpy owner band [Tier C], subject to its stated limits: owned != sold,
   free-weekend inflation, unreliable below 30k.

I can compute both and present them as a range with explicit assumptions.
I will not present either as a sales figure.
```

## Distinguish measurement, inference, and opinion

Label every sentence in an analysis as one of three kinds. Never let them blur.

- **Measurement**: "The title has 4,182 reviews, 87% positive [Tier A, Steam, 2026-08-16]."
- **Inference**: "Median `playtime_at_review` of 2.1h against a 40h advertised campaign
  suggests early drop-off. This is inference from review-time playtime, not a retention
  measurement — Steam exposes no cohort retention."
- **Opinion**: "In my judgment the tutorial is the first thing to investigate. This is a
  prioritization opinion, not a finding."

The most common failure mode in agent output is opinion delivered in the grammar of
measurement. Grammar carries authority; use it honestly.

## Quantify uncertainty honestly

- Prefer ranges to point estimates when the source is Tier C
- Carry the source's own error bars through your arithmetic; never drop them mid-calculation
- When multiplying uncertain quantities, say that relative error compounds
- Never present a modeled estimate with more precision than its input
  (SteamSpy "1,000,000 ±200,000 owners" cannot become "$19,990,000 revenue")

## Self-audit before returning

Before any analytical deliverable, verify each line:

- [ ] Every number has source + date + tier
- [ ] No two incompatible panels were averaged
- [ ] Sample-size floor respected; sub-threshold values reported as such
- [ ] Selection and survivorship bias stated where they apply
- [ ] Measurement / inference / opinion visibly separated
- [ ] Nothing NDA-gated was reconstructed from memory
- [ ] Every recommendation names the evidence that would overturn it

The last item matters most. A recommendation that no evidence could overturn is not
analysis — it is advocacy, and it should be labeled as opinion.
