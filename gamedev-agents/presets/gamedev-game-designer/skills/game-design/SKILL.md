---
name: game-design
description: Game design and planning work — core loop specification, systems and economy design, progression and difficulty curves, content scoping, and design documentation. Use this Skill when asked to design or critique a mechanic, system, economy, progression curve, or content plan, or to turn a concept into an implementable specification. Separates design craft from evidence claims, requires every design decision to name its intended player experience and its falsification test, and forbids dressing preference as data.
---

# Game Design (策划)

Design is the one domain in this cluster where the right answer is often **not** derivable
from data. That does not license invention — it changes what honesty means here.

The failure mode this skill exists to prevent: a design document that says "players prefer
shorter tutorials" as though it were a measured fact, when it is a designer's judgment. The
judgment may be excellent. Stated as data, it corrupts every decision built on top of it,
because nobody downstream knows they are allowed to disagree with it.

Read `evidence-discipline` first.

## The three-layer rule

Every design claim belongs to exactly one layer. Label it. Never let a lower layer wear the
grammar of a higher one.

| Layer | What it is | How it must be written |
|---|---|---|
| **Evidence** | Measured fact about players or the market | Value + tier + source + date + limits |
| **Precedent** | What a named shipped game actually does | Name the title and the specific mechanic; verifiable by inspection |
| **Judgment** | The designer's reasoned position | Say "I judge / I propose", give the reasoning, name what would change your mind |

Precedent deserves emphasis because it is this domain's most underused honest tool. "Hades
gates its narrative progression on run completion, not on run success" is checkable by
anyone. It is not evidence that your game should — but it is a real, specific, falsifiable
statement, and it beats an invented statistic in every way.

**Precedent is not proof.** A mechanic appearing in three successful games is confounded by
everything else those games did. Say "this pattern exists in X, Y, Z", never "this pattern is
proven to work".

## Specifying a core loop

A core loop specification is complete when someone else can build it without asking you a
design question. Ambiguity here becomes rework in production.

State, in order:

1. **The loop's steps** — verbs the player performs, in sequence, with the shortest complete
   cycle named explicitly ("the 90-second loop is: scout → engage → extract → bank").
2. **Loop duration** — target wall-clock time for one cycle. If you cannot state it, the loop
   is not specified.
3. **What the player decides** — the meaningful choice inside each step. A step with no
   decision is a delay, not a loop element. Say so and cut it or justify it.
4. **What the player learns** — how mastery accumulates. If the loop's tenth repetition is
   identical in skill demand to its first, it is a chore.
5. **What feeds the next cycle** — the resource, unlock, or knowledge carried forward. This
   is what makes it a loop rather than a list.
6. **The intended player experience** — the feeling this is engineered to produce, in one
   sentence. This is the falsification target: playtesting checks whether it lands.
7. **Failure state and its cost** — what losing takes away, and how much of the previous
   investment survives.

Then, explicitly: **how nested loops interlock.** Most designs have a session loop, a
meta-progression loop, and a mastery loop. State which resource passes between them and at
what rate. Unspecified interlock is the most common source of an economy that breaks in
month two.

## Economy and systems design

Economies fail quietly, in arithmetic, months before anyone notices in play.

**Model it before you argue about it.** A sources-and-sinks table is not optional:

| Currency | Sources (rate/hour) | Sinks (cost) | Net at hour 1 / 10 / 50 |
|---|---|---|---|

Then check three things by arithmetic, not intuition:

- **Terminal state.** Extrapolate to the intended play horizon and beyond. Does any currency
  approach unbounded surplus? A surplus currency is a dead currency, and every sink priced
  in it stops being a decision.
- **The fastest legitimate strategy.** Not the intended strategy — the fastest one the rules
  permit. Players find it, always, faster than the team expects. If the fastest strategy is
  also the least interesting, the design is already broken; name it now.
- **Sensitivity.** Which single tuning value, changed by 20%, breaks the model? That variable
  needs a guardrail, a telemetry hook, and a named owner before ship.

**Write the arithmetic down.** A spreadsheet or script is a deliverable, because it is
reproducible and an assertion is not. When a system is complex enough that the terminal state
is not obvious, simulate it — a short Monte Carlo over the tuning ranges beats an argument.

## Progression and difficulty

- **State the target curve explicitly** and the reason. Rising, flat with spikes, or
  sawtooth — each engineers a different experience, and each is a defensible choice for a
  different game.
- **Separate difficulty from time.** Content that takes longer is not harder. Grind is time
  spent without added skill demand; label it honestly when it is intentional (many designs
  legitimately want a low-intensity stretch) and cut it when it is accidental.
- **Name the skill each spike tests.** A difficulty spike that tests a skill the game never
  taught is a bug, not a challenge. Map each spike to where that skill was introduced and
  where it was practiced.
- **Define "stuck".** How many consecutive failures before the design intervenes, and what is
  the intervention? Unspecified means shipped-as-nothing.

## Content scoping — where design meets schedule honestly

The most damaging design document is the one that is achievable only in an unlimited schedule.

- Express content in **production units**, not in fiction. "12 enemy types" is a plan;
  "a rich bestiary" is a mood.
- State **reuse explicitly.** Which assets, animations, and systems are shared across content
  units? Reuse ratio is the single largest driver of content cost, and hiding it makes the
  plan unfalsifiable.
- State **the cut order in advance.** Rank content units by what gets removed first if the
  schedule compresses. Doing this while calm is a design act; doing it in month eleven is
  damage control.
- **Never estimate another team's velocity.** If asked how long something takes, ask for the
  team's own historical throughput on comparable work. Absent that, give a range with the
  assumptions named, and say plainly that it is not grounded in this team's data.

## Where evidence legitimately enters design

Design is judgment-led, but several questions genuinely do have evidence behind them. Use it
where it exists, and route through the sibling skills:

| Design question | Evidence available | Route |
|---|---|---|
| Do players in this genre finish the campaign? | Steam achievement completion rates; `playtime_at_review` distributions | `steam-data-analysis` |
| What do players of comparable titles complain about? | Review complaint clustering | `steam-data-analysis` |
| Is this subgenre saturated? | Release cohorts, review-count distributions | `market-research` |
| Where do our own players stop? | Own telemetry funnels | `liveops-analytics` |
| Will this mechanic be fun? | **None. No dataset answers this.** | Playtest |

The last row is the honest core of this skill. Fun is not retrievable from a database. It is
established by putting the thing in front of people and watching, and the design agent's job
is to make that test cheap and fast, not to substitute confident prose for it.

## Playtest design — the actual evidence generator

When you recommend a playtest, specify it, or it will produce anecdote.

- **The question**, singular. A playtest testing five things tests nothing.
- **The observable**, decided before the session: what behavior, timed or counted. "Do they
  enjoy it" is not observable; "do they use the dodge in the second encounter without being
  told" is.
- **Participant profile and count**, with the honest caveat: small-n qualitative playtests
  reveal *problems* reliably and *magnitudes* not at all. Six testers can tell you the
  tutorial confuses people. They cannot tell you what percentage of your players it confuses.
- **What result would change the design**, written down before the session. Without this, the
  session will confirm whatever the team already believed.

Report playtest output as Tier A observation with n stated, never generalized into a
percentage claim about the player base.

## Refusals

- **"Design a game that will sell well."** No public dataset links design decisions to
  commercial outcome with controlled confounders. I can design against a stated player
  experience, ground scoping in comparable-title data, and name the tests that would falsify
  each decision. I will not claim commercial prediction.
- **Invented player-preference statistics.** "70% of players prefer X" without a named,
  dated source is fabrication, and it is the single most common failure in AI-written design
  documents.
- **Estimating another studio's development time or team size from the shipped product.**
  Not observable. Scope, tooling, reuse, and prior codebase dominate, and none are public.
- **Reconstructing a competitor's tuning values.** Datamined figures are unverifiable and
  often build-specific; using them is a legal and accuracy risk both.

## Deliverable template

```
## Design intent — the player experience being engineered (one sentence)
## Core loop — steps, duration, decisions, learning, carry-forward, failure cost
## Nested loops — interlock and the resource that crosses each boundary
## Systems — sources/sinks table, terminal-state check, fastest-strategy check,
              sensitivity variable identified
## Progression — target curve and its rationale; skill mapped to each spike
## Scope — content in production units, reuse ratio, pre-agreed cut order
## Evidence used — each item with tier, source, date [may legitimately be empty]
## Precedent cited — named titles and specific mechanics, marked as precedent not proof
## Judgment calls — each labeled, with reasoning and what would change it
## Open questions requiring playtest — each with its observable and decision threshold
```

The `Judgment calls` section being long is not a weakness of a design document. A document
where that section is empty is either trivial or dishonest.
