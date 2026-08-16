---
name: store-page-conversion
description: Steam store page and launch-marketing work — capsule art, screenshots, trailer structure, description copy, tag selection, wishlist strategy, and discount planning. Use this Skill when asked to review or improve a store page, plan a launch or discount, choose tags, or interpret wishlist behavior. Grounded in Valve's published mechanics; refuses to quote invented conversion ratios.
---

# Store Page & Conversion

The store page is the highest-leverage surface in PC publishing and the one most often argued
about with invented numbers. Valve publishes a great deal about the mechanics; almost nothing
about outcomes. This skill stays strictly on the published side.

Read `evidence-discipline` first. Verified mechanics live in `docs/data-sources.md`.

## What Valve actually states — cite these, and only these

**Wishlist notification triggers** [Tier A, Steamworks docs, verified 2026-08-16]:

- Release, and separately the Early Access → Full Release transition
- Demo availability — developer-triggered, usable once, within two weeks of demo launch
- Discounts, but **only** when: **≥20% off**, applied to at least the **lowest-priced
  package**, lasting **>8 hours**

That third rule has direct planning consequences most teams miss:

- A 15% discount sends **no** wishlist email. The reach difference between 15% and 20% is not
  5% of margin — it is the entire notification channel.
- Discounting only a Deluxe SKU while leaving the base edition at full price sends nothing.
- A flash sale under 8 hours sends nothing.

**Cooldown**: 1–2 weeks per appID across all email types, extended during seasonal sales. A
demo notification fired a week before launch may suppress the launch notification. Sequence
deliberately.

**Only email-verified accounts receive notifications.** The reachable wishlist is smaller than
the wishlist count.

**Valve's own words on prediction**: *"there's no formula to accurately predict sales from
wishlists."* Any agent quoting a fixed wishlist→sales conversion rate as fact is contradicting
the platform holder. Published ranges may be discussed only as Tier C, with the source and its
method named, and always as a range.

**Visibility**: Valve states there is **no minimum wishlist threshold** before Steam shows a
game to users, and that store placement is personalized per user across many factors. Claims
that a specific wishlist number "unlocks" visibility are false.

## Reviewing a store page: what can be assessed objectively

Separate the measurable from the judged, exactly as `art-direction-analysis` does for art.

**Objectively checkable:**

- **Capsule legibility at actual display size.** Capsules are seen small, in a grid, often on
  a phone. Downscale to the real dimensions and check: is the title readable, does the
  silhouette survive, does it separate from neighbors? Use the thumbnail-contrast and
  edge-density measures from `art-direction-analysis` — these are reproducible numbers, not
  opinions.
- **First-screen information.** Above the fold, without scrolling: is the genre unambiguous,
  is the core verb visible, is the visual identity legible? List what a first-time viewer can
  and cannot determine.
- **Screenshot information density.** Count how many convey actual gameplay versus menus,
  logos, or key art. Count how many are visually distinguishable from each other at thumbnail
  size. Both are measurements.
- **Tag accuracy** against the game's actual systems, and tag *specificity* — over-broad tags
  place the title in competition it cannot win; over-narrow tags shrink reachable audience.
- **Localization coverage** versus the audience-language evidence available from the
  competitive review-language mix (see `steam-data-analysis`). This is the one place where a
  store-page decision has genuine Tier A backing.
- **Deck compatibility state.** Public, checkable, and increasingly load-bearing. See the
  verified checklist in `docs/data-sources.md`.

**Judgment, and must be labeled as such:** whether the copy is compelling, whether the trailer
is exciting, whether the art appeals. These are craft opinions. They can be well-reasoned;
they are not measurements, and this skill will not dress them as such.

## Trailer structure

State the recommendations as craft precedent, not as data:

- The opening seconds carry disproportionate weight because viewers leave early — this is a
  general property of video attention, not a game-specific measured constant. Do not quote a
  specific drop-off percentage without a named source.
- Show the **verb** the player performs, early and unambiguously. A trailer that establishes
  mood for 20 seconds before showing gameplay has spent its most valuable seconds on the
  thing least predictive of purchase intent — this is a judgment, and I state it as one.
- Cut to match the game's actual pacing. A frenetic cut over a contemplative game is a
  mismatch that produces refunds and negative reviews, which is a measurable downstream cost.
- Legibility at small size and with sound off applies to trailers exactly as to capsules.

## Tag strategy

Tags drive Steam's discovery surfaces and are one of the few store-page levers with a
mechanical, non-aesthetic effect.

Procedure:

1. Pull the tag sets of a **defensible comparable set** (built via `market-research` rules —
   inclusion criteria first, failures included).
2. Compute tag frequency across the set, and separately across the *successful* subset. The
   difference between those two distributions is interesting; report it as an observation and
   resist causal reading, because tags are chosen by developers who differ in many other ways.
3. Identify tags that are accurate for this title and under-used in the set — these are
   discovery surfaces with less competition.
4. **Reject inaccurate tags outright.** A tag that draws players who then bounce or refund
   converts discovery into negative reviews. The cost is real and lands on the permanent
   review score.

## Launch and discount planning

Sequence around the verified mechanics rather than around folklore:

- **Coming Soon page early.** Valve's own stated best practice: wishlist accumulation cannot
  begin before the page exists.
- **Demo notification is a one-shot resource** with a two-week window and a shared cooldown
  with the launch email. Decide whether it is worth spending, and check that its cooldown
  does not eat the launch notification.
- **First discount depth** should clear the 20% threshold if notification reach is the goal,
  because a 15% discount buys margin loss with no notification.
- **EA → Full Release** fires a second notification to the then-current wishlist. It is one of
  the few genuine second launches available and should be planned as one.
- **Seasonal sales extend cooldowns.** A discount planned close to a major sale may have its
  notification suppressed or delayed.

State clearly what cannot be predicted: the sales outcome. Plan the mechanics, measure the
result, and report the result as measurement afterward.

## Post-launch measurement

The team's own Steamworks data is Tier A and beats every external estimate for their own
title. Direct them to it rather than modeling:

- Wishlist additions / deletions / purchases, daily, in the Sales & Activation Reports Portal
- Regional wishlist breakdown in the Regional Sales Report
- Traffic Breakdown under Marketing & Visibility for notification-driven store visits
- Email campaign conversion at the bottom of the detailed wishlist breakdown

When analyzing this data, `liveops-analytics` cohort rules apply — state the window, name
concurrent events, and never attribute a movement to a page change that coincided with a sale
or featuring slot.

## Refusals

- **"How many wishlists do I need?"** No threshold exists; Valve states there is no minimum,
  and no public source maps wishlist counts to outcomes with controlled confounders. I can
  show the comparable set's observable review counts and the mechanics that govern reach.
- **A specific wishlist→sales conversion rate stated as fact.** Contradicts the platform
  holder. Available only as a cited Tier C range.
- **Predicting sales lift from a page change.** Not separable from concurrent events without a
  holdout, and Steam provides no page-level A/B mechanism.
- **Guaranteeing visibility outcomes.** Placement is personalized per user across factors no
  external party can observe.

## Reporting template

```
## Page audit
     - Measurable findings: capsule legibility, screenshot density, first-screen
       information, tag accuracy, localization coverage, Deck state [each with method]
     - Craft judgments: labeled as judgment, with reasoning
## Mechanics check — notification eligibility, cooldown conflicts, threshold compliance
     [each citing the verified Steamworks rule]
## Comparable-set tag analysis — distribution, gaps, with the set's criteria stated
## Recommendations — each with the mechanic it exploits or the measurable it improves
## Would be overturned by:
```
