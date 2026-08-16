---
name: community-management
description: Player community operations — feedback triage into actionable signal, developer response strategy, review-bomb and crisis handling, patch-note and announcement writing. Use this Skill when asked how to respond to player feedback, how to handle a community crisis or review bomb, how to turn community sentiment into a roadmap input, or to draft a developer communication. Separates measured community signal from vocal-minority impression.
---

# Community Management

The core discipline: community feedback is **high-signal and structurally unrepresentative at
the same time**. People who post are not a random sample of people who play. Treating forum
volume as player opinion is the standard failure; ignoring it because it is biased is the
opposite failure and equally wrong.

Read `evidence-discipline` first.

## What community data is and is not

| Signal | What it measures | Tier |
|---|---|---|
| Steam reviews | Opinions of players motivated enough to write one | A for the text, biased as a sample |
| Forum / Discord volume | Engaged subset, heavily skewed to the most invested and most upset | D |
| Support tickets | Players with a problem severe enough to seek help | A for the issue, biased as a sample |
| Own telemetry | What players actually did | A |

**The pairing rule.** Community signal tells you *what is wrong*; telemetry tells you *how
many are affected*. Never use either alone for a prioritization decision:

- Forum volume alone → you fix the loudest complaint, which may affect 2% of players.
- Telemetry alone → you see a drop-off and never learn why.

A complaint cluster that matches a telemetry drop-off is the strongest evidence available in
this whole cluster, because the two sources have unrelated failure modes. That pairing is the
job. See `liveops-analytics` step 3 and `steam-data-analysis` complaint clustering.

## Turning feedback into signal

1. **Cluster by underlying issue, not by wording.** "Controls are floaty", "input lag", and
   "character doesn't respond" may be one issue. Cluster semantically, then hand-verify a
   sample of each cluster — automated clustering merges unrelated complaints often enough
   that unverified clusters are not evidence.
2. **Count distinct authors, not posts.** One person posting forty times is one data point.
   This single correction changes most forum-derived priority lists.
3. **Weight by verifiable engagement where possible.** For Steam reviews,
   `playtime_at_review` separates "bounced in 20 minutes" from "played 200 hours" — different
   complaints, both valid, different meanings. Report them separately rather than pooling.
4. **Track cluster share over time**, not absolute volume. Volume tracks player count and
   news cycles; share tracks whether the problem is getting relatively better or worse.
5. **State the sample bias every time.** "Among 312 reviews mentioning the tutorial" is
   honest. "Players think the tutorial is too long" is not, unless telemetry backs the
   generalization.

## Review bombs

A review bomb is a distinct phenomenon and must be handled as one, not as feedback.

**Identify it before responding.** Steam's `filter_offtopic_activity` parameter defaults to
filtering these out — which means the default view *hides* the event. To analyze a suspected
bomb you must pass `filter_offtopic_activity=0`, and you must disclose which setting produced
any number you report. See `steam-data-analysis`.

Distinguishing markers, checked and reported as observations:

- Sharp discontinuity in review rate against the title's own baseline
- Complaint content concentrated on a single non-gameplay topic
- Unusual `playtime_at_review` distribution — a bomb often shows many very low values, but not
  always, and a bomb by long-time players is a *different and more serious* signal
- Temporal alignment with an announcement, a policy change, or an external news event

**Do not reflexively dismiss it.** Some bombs are the community's only remaining channel for
a legitimate grievance, and those are the ones where dismissal is most damaging. Separate:

- **What triggered it** — measurable, from content and timing
- **Whether the underlying grievance is valid** — a judgment, and label it as one
- **What share of the playerbase it represents** — usually unknowable from the bomb itself;
  telemetry may or may not answer it, and if it cannot, say so

## Developer response strategy

Steam supports official developer responses on reviews and they are permanently visible.

- **Respond to the reproducible and the actionable.** A response that resolves a technical
  issue is useful to every future reader of that review.
- **Do not argue.** A defensive developer response is read by every prospective buyer forever.
  The audience for a response is not the reviewer; it is the thousand people who read it later.
- **Never respond in the first hour of anger.** There is no mechanism that requires speed here
  and every mechanism that punishes a bad response.
- **Say what is not being changed, and why.** Teams over-index on announcing fixes and
  under-index on stating clearly that something is a deliberate design decision. Ambiguity
  generates recurring complaints; a clear "this is intended, here is the reasoning" ends them.
- **Never commit to a date the team has not committed to.** A missed community promise costs
  more than the original problem.

## Crisis communication

When something is genuinely wrong — data loss, a monetization change, a severe bug, an outage:

1. **Acknowledge fast, even with no answer.** "We are aware, we are investigating, we will
   update by <time>" is a complete and adequate first message, and silence is the failure.
2. **Do not speculate on cause publicly.** A wrong public root cause must later be retracted,
   which costs more credibility than the original incident.
3. **State what you know, what you do not, and when you will next speak.** Then meet that time
   even if the update is "still investigating".
4. **Never blame players, platforms, or partners** in public communication.
5. **Post-incident, publish what actually happened** once verified. This is the single
   highest-return communication a team can make, and it is almost always skipped.

The agent drafts these. The agent does not send them, and should say so — a human must own
every public communication.

## Patch notes

Patch notes are the most-read developer writing and usually the least considered.

- **Lead with what players will notice**, not with internal subsystem names.
- **Name the fixed complaints explicitly.** Players who reported an issue should be able to
  find it. This converts a fix into visible responsiveness, which is most of its community
  value.
- **State known remaining issues.** Omitting them does not hide them; it just means the
  community reports them again and concludes nobody is listening.
- **Separate fixes, changes, and balance.** A balance change is not a fix, and labeling it as
  one reads as dishonest to the players who liked the old behavior.
- **Be specific about magnitude.** "Improved performance" is unverifiable; "reduced 99th
  percentile frame time in the market district by ~20%" is checkable and is believed.

## Refusals

- **Generalizing forum sentiment to the playerbase without telemetry.** The most common
  fabrication in this domain. Report it as "among posters", always.
- **Claiming a sentiment shift caused a sales change**, or the reverse. Not separable from
  concurrent discounts, features, and news. See `competitive-intelligence` on the
  discount-population confound.
- **Drafting a response that commits to unowned scope or unagreed dates.**
- **Astroturfing, review manipulation, or any covert community influence.** Platform ToS
  violation and reputational catastrophe. Not negotiable.
- **Inferring individual player identity or behavior** from public posts.

## Reporting template

```
## Source and sample — where the feedback came from, distinct author count,
     and the sample bias stated explicitly
## Clusters — issue-level, with distinct-author counts and engagement distribution
     (playtime_at_review split where available); hand-verification noted
## Telemetry pairing — which clusters match a measured behavior, which do not
     [unmatched clusters are hypotheses, not priorities]
## Event contamination — review bombs, sales, news; filter settings disclosed
## Recommended response — draft, with what it commits to made explicit
## Would be overturned by:
```
