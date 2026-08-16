---
name: liveops-analytics
description: Retention, engagement, monetization, and user-acquisition analysis for a live or launching game. Use this Skill when asked whether retention is healthy, why players churn, what a KPI should be compared against, how a cohort is performing, whether an event or update worked, or how UA economics pencil out. Enforces genre-matched benchmarking, forbids averaging incompatible benchmark panels, and requires cohort definitions to be stated before any number is compared.
---

# Live-Ops Analytics

Live-ops is where bad benchmarking does the most damage, because the numbers *feel*
authoritative. "Industry standard D1 is 40%" has caused teams to cancel healthy games and
teams to keep funding dead ones. The classic 40/20/10 rule has been wrong for years and is
still quoted daily.

Read `evidence-discipline` first. This skill adds the domain procedure.

## The benchmarks you may cite, exactly

Two sources, verified 2026-08-16, full detail in `docs/data-sources.md`.

**GameAnalytics — Mobile Retention Benchmarks 2026** (measuring calendar 2025) [Tier B]:

| Metric | Median | Top 10% |
|---|---|---|
| D1 retention | ~22% | ~40% |
| D7 retention | ~4% | ~12% |
| D30 retention | ~0.7% | ~4% |

The report itself proposes retiring **40/20/10** in favor of **35/15/5** as the top-tier target.
Note what this means: the number most teams were told was the *baseline* is in fact near the
*top decile*. A team hitting 22/4/0.7 is at the median, not failing.

**Mandatory disclosure whenever you cite these**: GameAnalytics' panel skews to indie and
early-stage teams, because large studios keep telemetry in-house and never enter public
benchmarks. These are medians of the *accessible-tool population*, not of the industry.

**Adjust — Gaming App Insights 2026** [Tier B], top-5,000 apps, Jan 2024–Jan 2026:

- D1 retention all genres: **27%** (2025)
- Day-zero sessions: **1.65**, near-uniform across genres
- Global CPI **$0.56** (+30% YoY); slots $4.47, idle RPG $3.19, strategy $1.03
- Global CPM **$4.34** (+20% YoY); North America **$15.98**
- Median paid-to-organic install ratio **3.33** (+61% YoY)
- ATT opt-in **39%** (Q1 2026); sports 54%, action 50%

### The rule that matters most here

**Never average GameAnalytics 22% and Adjust 27% into "about 24%".** Different panels,
different cohort definitions, different app-size populations. That midpoint describes no
real population and cannot be reproduced by anyone.

Report side by side, then *choose* and justify:

> GameAnalytics reports 22% median D1 [Tier B]; Adjust reports 27% across its top-5,000
> panel [Tier B]. The gap is panel composition — Adjust's floor is a top-5,000 app, which
> excludes exactly the scale band this title sits in. For this comparison the GameAnalytics
> figure is the appropriate set, so the title's 24% D1 is slightly above median, not
> below "industry standard".

Picking the right comparison set, and saying why, *is* the analysis.

## Before comparing any number, state the cohort definition

Most retention arguments are definition arguments in disguise. Write these down first; if
the team cannot answer them, that gap is the finding.

1. **Install cohort or first-session cohort?** Installs that never opened the game are
   included in one and not the other. This alone moves D1 by several points.
2. **Calendar-day D1 or 24-hour D1?** A player installing at 23:50 who returns at 00:10 is
   retained under calendar-day and not under 24-hour. Different vendors default differently.
3. **Which platform and which store?** iOS and Android retention are not interchangeable.
4. **Which acquisition channel?** Organic, paid, and incentivized traffic have structurally
   different curves. A blended number hides a channel that is buying garbage.
5. **Which build and which content version?** A cohort spanning a major update is two
   populations.
6. **Which geo?** Tier-1 and emerging-market cohorts differ enormously in both retention and
   monetization.

A comparison across two differently-defined cohorts is not a comparison. Say so and stop.

## Genre matching is not optional

Hybrid-casual and midcore do not share a retention curve; comparing them produces a verdict
about genre, dressed as a verdict about quality. If no genre-matched benchmark exists for
the title's category, the honest output is:

> No genre-matched public benchmark exists for this category at the required granularity.
> The all-genre median is available but would compare this title against a population it
> does not belong to. The defensible comparison here is the title's own history — the
> cohort-over-cohort trend — which I can compute from the supplied data.

A title's own prior cohorts are frequently the *best* available benchmark and are Tier A.
Prefer them over any external Tier B figure when the question is "are we improving?".

## Diagnosing churn: where, then why

Retention percentages say *how much*, never *why*. Sequence the work.

**Step 1 — locate the drop, don't theorize about it.** Build the funnel from first session
to the retention boundary, one step per meaningful player action (install → first launch →
tutorial start → tutorial complete → first core-loop completion → first session end →
return). Find the step with the largest single-step loss. Report it as a measurement.

**Step 2 — characterize who is lost.** Segment the drop by device tier, geo, channel, and
session length. A drop concentrated in low-end devices is a performance bug; the same
percentage spread evenly is a design problem. These have opposite fixes and identical
top-line numbers.

**Step 3 — cross-reference qualitative evidence.** For a PC title, run the
`steam-data-analysis` complaint clustering over reviews with low `playtime_at_review`; those
authors are the churned cohort speaking. Matching a quantitative drop-off point to an
independent qualitative complaint cluster is the strongest evidence this domain offers,
because the two sources fail in unrelated ways.

**Step 4 — state the hypothesis as a hypothesis, with its test.** Never let step 3 promote
itself to a cause.

```
Measurement: 41% of first sessions end during the tutorial's third segment
             [Tier A, own telemetry, cohort 2026-07-01..2026-07-31, n=18,402].
Measurement: among reviews with playtime_at_review < 30 min, 23% mention
             tutorial length or forced pacing [Tier A, Steam, n=312 of 1,347].
Inference:   the tutorial's third segment is the leading churn candidate.
             Correlational — both signals could share an unmeasured cause
             such as the low-end device population being over-represented
             in early churn.
Test:        A/B the third segment as skippable. If tutorial-stage churn does
             not fall by at least 8 points in the variant, this hypothesis
             is wrong and the device-performance branch should be pursued instead.
```

## Did the event/update work? The comparison must be honest

Post-hoc "we shipped X and DAU rose" is the most common fabrication in live-ops reporting.

- **Never compare against the immediately preceding period alone.** Weekday/weekend cycles,
  seasonality, paid spend changes, and store features all move DAU independently.
- **Name every concurrent change.** If the update shipped during a sale, a featuring slot, or
  a UA spend increase, the effect is not separable, and the honest report says so.
- **Prefer a holdout.** If a holdout was not run, state that causal attribution is unavailable
  and report the movement as observation.
- **Check the novelty window.** Engagement lifts in the first 72 hours of nearly any change.
  Judge at a horizon long enough to see decay, and say what horizon you used.

## UA economics: report the arithmetic, not a verdict

With CPI $0.56 global and CPM $15.98 in North America [Adjust 2026, Tier B], the geo mix
dominates blended CPI far more than creative quality does. When modeling:

- Carry the source's error characteristics through every multiplication. A CPI range times an
  uncertain conversion rate times an uncertain ARPU is a range with compounding relative
  error, never a point.
- Never present a payback period with more precision than its least precise input.
- Paid-to-organic 3.33 is a **median across a panel**, not a multiplier your title will get.
  Using it to forecast organic lift from paid spend is unsupported by the source.
- ATT opt-in 39% means iOS attribution is partial. State this whenever iOS LTV is modeled.

## Refusals specific to this domain

- **Another company's retention, ARPU, LTV, or cohort curves.** Private. No public source has
  them. Third-party revenue estimates are Tier C modeling and cannot yield cohort curves.
- **"What should our D1 be?"** Answerable only as: here is the genre-matched distribution,
  here is where you sit in it, here is the sample bias. A single target number handed down
  without a named comparison population is fabrication.
- **Predicting LTV from D1 alone.** The relationship is genre- and monetization-specific and
  not recoverable from a single retention point.

## Reporting template

```
## Question
## Cohort definition (all six axes stated)
## Measurements [Tier A, own telemetry] — with n and date range
## Benchmark comparison
     - source named, panel described, sample bias disclosed
     - incompatible panels reported side by side, never merged
     - comparison set chosen, with justification
## Inference — labeled, with confounders named
## Recommendation
     - the change proposed
     - the metric that will move if it is right
     - the threshold that would prove it wrong
## Would be overturned by:
```

The final line is mandatory. A live-ops recommendation with no failure threshold cannot be
evaluated after the fact, which means it can never be learned from.
