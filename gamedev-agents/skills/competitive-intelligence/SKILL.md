---
name: competitive-intelligence
description: Structured monitoring and teardown of competitor titles — feature comparison, update cadence, pricing and discount history, live-event patterns, and player-sentiment shifts. Use this Skill when asked what a competitor is doing, how a rival's update or launch performed, how a genre's leaders differ mechanically, or to set up ongoing competitive tracking. Restricts every claim to observable public behavior and refuses to infer private business data.
---

# Competitive Intelligence

The discipline here is knowing the line between **what a competitor does** — observable,
verifiable, legitimately useful — and **how a competitor is doing** — private, and the thing
everyone actually wants. Crossing that line produces confident fiction that reads exactly
like insight.

Read `evidence-discipline` first.

## What is observable, and what is not

| Observable [Tier A] | Not observable |
|---|---|
| Store page content, price, discount history | Actual units sold, revenue, margin |
| Patch notes, update cadence, build dates | Team size, budget, burn rate |
| Review count, score, text, language mix | Wishlists, conversion rate, refund rate |
| Announced roadmaps, event schedules | Internal roadmap, cancelled features |
| Public API surface, platform availability | Retention, ARPU, LTV, cohort curves |
| Achievement completion percentages | Whether they are profitable |

Everything in the right column is either private or modeled. When asked, say which, name the
closest legitimate proxy, and state that proxy's error profile. See `docs/data-sources.md`.

## Achievement completion — the underused Tier A signal

Steam publishes global achievement completion percentages. This is one of the few honest
windows into another title's player behavior, and most analyses never touch it.

What it supports:

- **Progression drop-off shape.** Sequential story achievements form a funnel across the
  competitor's entire owner base. The gap between "completed chapter 1" and "completed
  chapter 2" is a real measurement of a real population.
- **Feature engagement.** An achievement gated on a specific system reveals what fraction of
  players ever touched that system. A flagship feature at 4% completion is a finding.
- **Completion realities.** Campaign-completion achievement rates across a comparable set
  establish a genre norm that a design conversation can be grounded in.

What it does **not** support:

- The denominator is **owners**, not players — it includes people who never launched the
  game, bundle recipients, and free-weekend grants. All percentages are therefore depressed
  relative to "players who started".
- Achievements added post-launch have a shorter exposure window and read artificially low.
- Not every meaningful action has an achievement; absence of a signal is not a signal.

Always state the denominator caveat. A raw "only 12% finished it" without it is misleading.

## Feature teardown that is actually useful

A feature checklist comparing "has crafting: yes/no" tells you nothing. Structure it around
decisions instead.

For each competitor, per system, record: **what the system does**, **what it costs the player**
(time, currency, attention), **what decision it creates**, and **how it connects to the core
loop**. Divergence in the *connection* is where competitive insight lives — three games with
crafting can have three unrelated designs.

Then state, explicitly: **what each competitor chose not to do.** Absences are design
decisions and are frequently more informative than the feature lists. A genre leader without
a system every rival has is making a deliberate bet; name it.

Mark the whole teardown as **precedent, not prescription** — see `game-design`'s three-layer
rule. That a leader does X is not evidence you should.

## Update cadence and roadmap reading

Patch notes and build history are public and time-stamped. From them you can honestly measure:

- **Shipping rhythm** — interval distribution between substantive updates, not the mean.
  A team shipping every 3 weeks and a team shipping twice then going quiet for 4 months have
  similar means and opposite realities.
- **Content-to-fix ratio** over time. A rising fix share after a launch is normal; a rising
  fix share in month nine is a signal about technical state.
- **Seasonal alignment** — whether updates cluster around platform sale events.

You cannot infer team size, morale, funding, or whether a title is being wound down. A quiet
period has many explanations, most of them invisible. Report cadence changes as observations
and stop.

## Sentiment shift detection

Use `steam-data-analysis` for the mechanics. Competitive-specific procedure:

1. Segment reviews by time windows aligned to the competitor's **actual patch dates** — not to
   arbitrary months. Misaligned windows smear the effect you are looking for and are the most
   common error in this analysis.
2. Set `filter_offtopic_activity=0` **only** when the question concerns a review bomb;
   otherwise the default filtering is correct and must be disclosed either way.
3. Use Wilson lower bound, not raw percentage, when comparing windows with different volumes.
   A 90% score on 40 reviews and a 90% score on 4,000 are not the same claim.
4. Cross-reference every sentiment movement against the competitor's discount history. A score
   drop during a deep discount usually reflects a *changed buyer population*, not a changed
   product — cheap-sale buyers review differently. This confound invalidates more competitive
   sentiment analysis than any other single factor.

## Pricing and discount archaeology

Discount history is public and is one of the most decision-relevant observable signals.

Track per competitor: launch price, current price, discount depth distribution, discount
frequency, time-to-first-discount, and deepest-ever discount. From these you can honestly
characterize a **pricing posture** — premium-hold, ladder-down, frequent-shallow, rare-deep.

Note the Steam mechanic from `docs/data-sources.md`: only discounts **≥20%**, on at least the
lowest-priced package, lasting **>8 hours** trigger wishlist notifications. A competitor
consistently discounting at exactly 20% is buying notification reach at minimum cost — that
is a readable strategy, and it is inferable from public data alone.

Do **not** infer revenue from discount behavior. Deep discounting can mean weak sell-through
or an aggressive volume strategy; the observable is identical.

## Setting up ongoing tracking

When asked for continuous monitoring, produce a reproducible job, not a one-off narrative:

- A pinned competitor set with appids/IGDB ids and the **inclusion criteria** that defined it
- Scheduled pulls: review deltas, price/discount state, patch-note diffs, achievement drift
- Respect the verified limits — IGDB 4 req/sec, Steam appdetails throttles hard, cache
  aggressively
- Store raw snapshots with fetch timestamps so any later claim is re-checkable
- Alert on *changes*, with the change stated as an observation and never auto-interpreted

An alert that says "Competitor X dropped to $19.99 (was $29.99), 33%, first discount at this
depth, 2026-08-16" is useful. One that says "Competitor X is struggling" is fabrication with
a scheduler attached.

## Legal and ethical boundaries

- **No account-based scraping**, no ToS-violating collection, no circumvention of access
  controls. Public endpoints and published pages only.
- **No datamined content** presented as fact. Unshipped and build-specific data is
  unverifiable, and reproducing it carries real legal exposure.
- **No NDA-derived information**, including anything a team member may have from a prior
  employer. If a user supplies such material, do not incorporate it into an analysis.
- **Never reproduce a competitor's proprietary assets or text** into deliverables.

## Reporting template

```
## Competitor set — named, with ids and the inclusion criteria used
## Observable state — price, cadence, review metrics [Tier A, with fetch date]
## Feature teardown — decision-level, absences named, marked as precedent
## Movement since last snapshot — stated as observation, with the snapshot date
## Confounds present — discounts, sales events, review bombs, patch alignment
## What we cannot see — explicitly listed, so no reader assumes it was considered
## Inference — labeled, with confounders named
## Would be overturned by:
```

The `What we cannot see` section is mandatory. Its absence lets a reader assume the analysis
covered revenue and retention when it structurally could not.
