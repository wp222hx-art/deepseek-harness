---
name: localization-strategy
description: Language prioritization, localization QA, and internationalization readiness. Use this Skill when asked which languages to support, whether localization is paying off, how to audit localization quality, or how to prepare a codebase for international release. Grounds language priority in observed review-language distributions rather than in general population statistics.
---

# Localization Strategy

Language decisions are usually made from world population or internet-user statistics, which
are close to irrelevant. What matters is the language distribution of **people who buy games
in your genre**, and that is observable.

Read `evidence-discipline` first.

## Language priority from evidence, not from population

The defensible method uses Steam review language distributions across a comparable set.

**Why this works.** The Steam review API returns a `language` field per review [Tier A, see
`docs/data-sources.md`]. Aggregated across a genre-matched comparable set, this gives the
language mix of people who bought *and cared enough to review* titles like yours. That is a
far closer proxy for your addressable audience than any general statistic.

Procedure:

1. Build a comparable set using `market-research` rules — inclusion criteria written first,
   failures included.
2. For each title, pull reviews with `language=all` and aggregate the `language` field.
3. Report the distribution as a **share range across titles**, not a single pooled number.
   Variance between titles in the same genre is itself a finding: a language that is 12% for
   one title and 2% for another is telling you something about those titles' localization
   choices, not about the language.
4. Cross-reference against which of those titles actually shipped that language. This is the
   critical step most analyses skip.

**The circularity trap, and how to handle it.** A title that never shipped Simplified Chinese
will show few Chinese reviews — not because the audience is absent, but because it was never
served. Language share and localization presence are entangled.

The honest read compares titles that **did** localize a language against those that did not,
and reports the difference as an observation with its confounders named:

> Across the 14-title comparable set, the 6 titles shipping Simplified Chinese show
> zh-Hans review shares of 9–31% (median 17%); the 8 that did not show 1–4%
> [Tier A, Steam review API, fetched 2026-08-16, n=87,412 reviews].
> Inference: the audience exists and is gated by localization presence. This is
> correlational — titles choosing to localize may differ systematically in budget,
> genre positioning, and marketing reach, none of which are controlled here.

That is a genuinely useful, genuinely honest finding. "Chinese is a big market" is not.

## Cost side must enter the same analysis

A language decision is a two-sided calculation and half of it is usually missing.

Enumerate per language, in production units:

- Word count of shipped text, split by **UI strings** (short, context-poor, highest error
  rate) versus **narrative** (long, context-rich, higher volume)
- Whether **voice** is in scope — an order-of-magnitude different cost and it makes future
  text changes expensive forever
- **Ongoing** cost: every future update re-incurs translation. A live title's localization is
  a recurring liability, not a one-time cost. Teams routinely budget the launch and not the
  next two years.
- **Support** cost: localized players file localized support requests and write localized
  reviews. If nobody on the team reads that language, you have created a blind spot in your
  own feedback channel — including in the `steam-data-analysis` complaint clustering that
  should be informing your roadmap.

**Never estimate translation cost from a rate you did not source.** Rates vary by language
pair, domain, quality tier, and vendor. Ask for the team's actual quotes, or give a range with
the assumption named and marked Tier C.

## Internationalization readiness — the technical audit

i18n failures are cheap to prevent before content lock and expensive after. Audit:

- **No concatenated strings.** `"Found " + n + " items"` cannot be translated correctly into
  languages with different word order or grammatical number. Use parameterized templates.
- **Plural rules.** Many languages have more than two plural forms. A binary
  singular/plural branch is a bug in those languages.
- **Text expansion headroom.** German and Russian commonly run substantially longer than
  English. UI that fits English exactly will truncate. Test with the longest supported
  language, not with English.
- **Font coverage** for every target script, including CJK glyph coverage and the memory cost
  of those atlases — this interacts with `performance-budgeting` and is a common late surprise.
- **RTL support** if Arabic or Hebrew are in scope. This is a layout-engine question, not a
  string question, and it cannot be retrofitted cheaply.
- **Locale-correct formatting** for dates, numbers, and currency.
- **No text baked into textures.** Every baked string is a per-language art task forever.
- **Deck text floor interaction**: the 9-px minimum at 1280x800 applies to the *localized*
  UI. A language that expands text may force a smaller font and fail the check — see
  `platform-compliance`.

## Localization QA

Translated is not localized. QA distinctly:

- **Linguistic**: correctness, register, consistency of key terms. Requires a native speaker;
  the agent cannot substitute for one and should say so.
- **Contextual**: the most common real failure. A string translated without knowing whether
  it is a button, a title, or narration will be grammatically fine and wrong in place. Ship
  context to translators — screenshots, character limits, part of speech.
- **Functional**: does it fit, render, wrap, and not overlap at every supported resolution.
  This is automatable and should be automated (see `qa-automation`).
- **Cultural**: content that is fine in one market and a compliance problem in another. Route
  legal questions to counsel; do not opine.

## Measuring whether localization paid off

After shipping a language, this becomes a `liveops-analytics` question with all its cohort
rules — and the same trap:

- The language's review share and revenue share are Tier A from the team's own Steamworks
  regional reports.
- **The confound is severe**: localization usually ships alongside a marketing push, a sale,
  or a platform feature in that region. Attribution requires either a staged rollout or an
  explicit statement that the effect is not separable.
- Judge at a horizon long enough to pass the launch spike.

## Refusals

- **Recommending languages from population or GDP statistics alone.** Not evidence about game
  buyers. The review-distribution method exists and is better.
- **Assessing translation quality in a language without a native reviewer.** The agent can
  check consistency, placeholder integrity, and formatting mechanically. It cannot certify
  register or naturalness, and should not imply that it can.
- **Quoting per-word rates without a source.**
- **Predicting revenue lift from a language.** No controlled public dataset supports it.

## Reporting template

```
## Comparable set and inclusion criteria
## Observed language distribution — share ranges per language, n, fetch date [Tier A]
     with localization-presence cross-reference and the circularity confound stated
## Cost side — word counts, voice scope, ongoing update liability, support burden
## i18n readiness findings — severity ranked, with the Deck text-floor interaction
## Recommendation — languages, in priority order, each with the evidence and the cost
## Would be overturned by:
```
