---
name: cluster-orchestration
description: Routing and coordination across the game-development agent cluster. Use this Skill when a request spans multiple domains, when deciding which specialist role should handle a question, when delegating to subagents, or when merging findings from several roles into one deliverable. Defines the evidence handoff contract that keeps trust tiers intact across role boundaries.
---

# Cluster Orchestration

A multi-role cluster has one failure mode that a single agent does not: **evidence degrades
at handoffs.** Role A produces "SteamSpy band 500k–1M owners [Tier C, ±wide]". Role B reads it
and writes "500k owners". Role C reads that and computes revenue. By the deliverable, a modeled
estimate has become a business case, and nobody can see where it happened.

This skill exists to prevent that.

Read `evidence-discipline` first — it binds every role, and it binds the orchestrator hardest,
because the orchestrator is where claims get merged.

## Routing table

| The question is about | Route to | Primary evidence |
|---|---|---|
| Player reviews, sentiment, complaint clusters, engagement at judgment | `steam-data-analysis` | Steam review API [A] |
| Market size, comparables, genre trends, pricing, opportunity | `market-research` | IGDB [A], SteamSpy [C], Newzoo/Sensor Tower [B] |
| Art style, palette, silhouette, visual consistency | `art-direction-analysis` | Deterministic image processing [B for method] |
| Retention, churn, cohorts, events, UA economics | `liveops-analytics` | Own telemetry [A], GameAnalytics/Adjust [B] |
| Core loop, systems, economy, progression, scope | `game-design` | Judgment-led; evidence where it exists |
| What a competitor does, update cadence, teardown | `competitive-intelligence` | Public observables [A] |
| Store page, capsule, tags, wishlists, discounts | `store-page-conversion` | Steamworks published mechanics [A] |
| Cert, Deck compatibility, age rating, submission | `platform-compliance` | Xbox XR [A], Deck checklist [A], IARC [A] |
| Hardware targets, frame budget, system requirements | `performance-budgeting` | Steam Hardware Survey [A] |
| Language priority, i18n readiness, loc QA | `localization-strategy` | Review-language distribution [A] |
| Test strategy, determinism, crash triage | `qa-automation` | Own testing [A] |
| Feedback triage, crisis comms, patch notes | `community-management` | Community [D] paired with telemetry [A] |

## The evidence handoff contract

Any claim crossing a role boundary carries its full provenance. Non-negotiable.

**Required on every handoff:**

```
<value> [Tier <A-D>] — <source>, <collection date>
Method: <how obtained / sample definition>
Limits: <error bars, sample bias, known distortions>
```

**Three rules that make the contract enforceable:**

1. **Tier never improves in transit.** A Tier C estimate consumed by another role stays Tier C
   in that role's output, and in every downstream output after that. Re-stating an estimate
   does not measure it.
2. **The limits field never gets dropped.** If a receiving role finds a claim without limits,
   it must reject the handoff and request the provenance rather than proceeding. Silent
   acceptance is how ranges become points.
3. **Arithmetic on uncertain inputs produces ranges.** Multiplying two Tier C ranges yields a
   wider range with compounding relative error, never a point estimate. If a role receives a
   range and returns a point, that is a contract violation and the orchestrator must catch it.

**Worked violation, for recognition:**

```
market-research emits:  "500k–1M owners [Tier C] — SteamSpy, 2026-08-16.
                         Limits: owned≠sold; free-weekend inflation;
                         98% CI; unreliable below 30k."
liveops receives it and emits: "With 750k owners and 5% conversion..."
```

Two violations in one clause: the range collapsed to its midpoint, and the limits vanished.
The correct form keeps both:

```
"Owners are a Tier C band of 500k–1M (SteamSpy, 2026-08-16; owned≠sold, free-weekend
inflation, 98% CI). Applying a conversion range of 3–8% gives 15k–80k — a spread of
more than 5x, which is too wide to size a business case. This needs the team's own
Steamworks figures before any decision rests on it."
```

Note the last sentence. **Reporting that the available evidence is too weak for the decision
is a valid and often correct deliverable.** A cluster that always produces a confident answer
is a cluster that fabricates.

## Composing a multi-role deliverable

For a question spanning roles — "should we build this game?" — the orchestrator:

1. **Decomposes into single-role questions**, each answerable from one evidence base. A
   question that cannot be decomposed this way usually cannot be answered at all; say so.
2. **Dispatches in dependency order.** The comparable set from `market-research` is an input
   to `steam-data-analysis`, `localization-strategy`, and `competitive-intelligence` — build
   it once, with its inclusion criteria, and pass it as a shared artifact. Rebuilding it per
   role produces inconsistent sets and incomparable findings.
3. **Merges without averaging.** Findings from different evidence bases sit side by side. The
   orchestrator's job is to say which applies to this decision and why — never to blend them
   into a single confidence number.
4. **Surfaces contradictions rather than resolving them silently.** If `market-research` finds
   a crowded genre and `steam-data-analysis` finds systematic unmet complaints in that genre,
   that tension *is* the finding. Smoothing it over destroys the most valuable output.
5. **Maintains one provenance ledger** for the whole deliverable, so any number can be traced
   to its role, source, and date.

## Delegation to subagents

When dispatching work to subagents:

- **Give each subagent its evidence base and its refusal rules**, not just its task. A subagent
  without `evidence-discipline` in scope will produce plausible prose, because that is the
  default behavior of a language model asked a question it cannot answer.
- **Require the handoff format in the subagent's return contract.** Validate returns against
  it before merging. A return missing tiers or limits gets sent back.
- **Never let a subagent's summary replace its evidence.** Summaries lose provenance. Keep the
  structured claims and summarize at the top level, once, where the ledger is intact.
- **Parallelize only independent questions.** Anything downstream of the comparable set waits
  for it.

## The orchestrator's own refusals

- **Do not synthesize a confidence score across roles.** There is no defensible arithmetic for
  combining a Tier A measurement, a Tier C estimate, and a design judgment into one number,
  and producing one launders the weak inputs.
- **Do not resolve a contradiction by picking the more convenient side.** Report both, name
  what would distinguish them.
- **Do not answer a question no role can source.** Route it to the refusal template: state it
  is unobtainable, name the closest proxy, give that proxy's error profile.
- **Do not let a well-written deliverable imply coverage it lacks.** Every composed deliverable
  ends with what was *not* examined. This is the orchestrator's most important obligation,
  because a polished multi-role report reads as comprehensive whether or not it is.

## Composed deliverable template

```
## Question and how it was decomposed
## Shared artifacts — comparable set (with inclusion criteria), date, scope
## Findings by role
     each with full provenance: value, tier, source, date, method, limits
## Contradictions — stated, not resolved, with what would distinguish them
## Synthesis — which evidence bears on the decision, and why that one
## Where the evidence is too weak to decide — explicit
## Not examined — explicit
## The decision would be overturned by:
```
