---
name: performance-budgeting
description: Frame-time budgeting, hardware target selection, minimum/recommended spec setting, and performance regression tracking. Use this Skill when asked what hardware to target, how to set system requirements, how to allocate a frame budget across systems, or to diagnose and track performance problems. Grounds hardware targets in the Steam Hardware Survey and platform-published floors rather than in assumption.
---

# Performance Budgeting

Performance decisions are usually made from a single developer's machine and a guess. Two
things make them defensible instead: a **published hardware distribution** and a **frame
budget written in milliseconds**.

Read `evidence-discipline` first.

## Hardware targets come from the survey, not from intuition

The Steam Hardware & Software Survey is Tier A and the only public spec-distribution truth for
PC. Verified 2026-08-16 (full table in `docs/data-sources.md`):

| Dimension | Reality |
|---|---|
| Windows | 93.67% (Win11 70.26%, Win10 23.30%) |
| Linux / SteamOS | 4.01%; SteamOS Holo 0.89% |
| macOS | 2.32% |
| RAM | 16 GB 40.97%, 32 GB 36.93%, 8 GB 7.98% |
| VRAM | **8 GB 25.32%**, 16 GB 25.90%, 12 GB 12.88%, 6 GB 5.65% |
| Resolution | **1920x1080 51.10%**, 2560x1440 21.46%, 4K 4.95% |
| Common GPUs | RTX 3060 3.71%, RTX 4060 Laptop 3.44%, RTX 5070 3.40% |

Two decisions follow directly and are defensible from this table alone:

- **1080p is the design target.** Over half the population. Optimizing the default experience
  for 1440p serves a fifth of users and degrades the majority.
- **8 GB VRAM is the meaningful floor.** A quarter of the population sits exactly there.
  Exceeding 8 GB in default settings excludes them, and the cumulative share below 8 GB is
  large enough that it must be a deliberate choice rather than an accident.

**The mandatory caveat.** The survey measures machines that launched Steam, not machines that
will buy *your* genre. A hardcore-sim audience skews well above these medians; a pixel-art
roguelike well below. State that the survey is the population baseline and that the title's
own audience may differ — then, if a comparable set exists, check whether those titles'
published requirements sit above or below the survey medians. That comparison is observable
and is better evidence than the survey alone.

Values move monthly. **Re-fetch rather than citing a remembered figure.**

## Platform floors that are published

- **Steam Deck Verified**: default configuration must reach **30 fps at 800p**.
- **Steam Machine Verified**: default configuration must reach **30 fps at 1080p**.
- Deck UI text must never fall below **9 px at 1280x800**.

These are hard, public, and checkable. See `platform-compliance`.

## The frame budget must be in milliseconds

Frames per second is the wrong unit for budgeting because it is non-linear. Going 60→55 fps
costs 1.5 ms; going 30→27 fps costs 3.7 ms. Teams routinely mis-prioritize because they
reason in fps.

Convert first, then allocate:

| Target | Total frame budget |
|---|---|
| 30 fps | 33.3 ms |
| 60 fps | 16.7 ms |
| 120 fps | 8.3 ms |

Then allocate explicitly across systems — rendering, simulation, animation, physics, AI,
audio, UI, scripting, streaming — and **reserve headroom**. A budget summing to exactly 16.7 ms
ships as a game that misses frame time constantly, because worst case is not average case.

Budget **worst case, not average.** The metric that determines whether a game feels good is
the frame-time distribution's tail, not its mean. Report **1% and 0.1% lows**, or better, the
full frame-time histogram. A title averaging 60 fps with regular 45 ms spikes feels worse than
a steady 45 fps, and an average-only report hides this completely.

**Name the owner of each budget line.** An unowned budget is not a budget.

## Measurement discipline

- **Measure on the target hardware.** A developer workstation measurement predicts nothing
  about the 8 GB / RTX 3060 machine that is a quarter of the market. If target hardware is
  unavailable, say that the measurement does not cover the target and stop short of a verdict.
- **State the scene, build config, and settings.** A frame-time number without them is not
  reproducible and therefore not evidence.
- **Never mix debug and release measurements.** Obvious, and still one of the most common
  sources of fictional performance claims.
- **Use platform GPU timing, not wall-clock guesses**, and separate CPU frame time from GPU
  frame time. Which one is the bottleneck determines the entire optimization strategy, and
  conflating them wastes weeks.
- **Report n and variance.** A single capture is an anecdote.

## Regression tracking

Performance decays continuously and invisibly unless it is measured continuously.

Set up: a fixed benchmark scene, a fixed hardware target, an automated capture per build, and
a stored time series of frame-time percentiles. Alert on **percentile movement**, not on
average movement — averages absorb exactly the spikes that matter.

When a regression appears, bisect by build rather than theorizing. The build range is a fact;
the theory is not. Report as:

```
Measurement: 99th-percentile frame time rose 41.2 ms → 52.8 ms between builds
             4471 and 4489 [Tier A, own capture, benchmark scene "market_district",
             RTX 3060 / 8 GB / 1080p / High, release config, n=5 runs, 2026-08-16].
Inference:   the regression is within that 18-build range. Not yet attributed
             to a specific change.
Next:        bisect. Do not optimize before attribution.
```

## Setting published system requirements

Minimum and recommended specs are a public commitment. Getting them wrong produces refunds
and negative reviews — a measurable cost that lands permanently on the review score.

- **Minimum** = the configuration where the game is genuinely playable at lowest settings.
  Verify by measurement on that configuration, not by extrapolation.
- **Recommended** = the configuration reaching the intended experience at the target
  resolution. State which resolution and framerate "recommended" means; without that, the
  claim is unfalsifiable and players will interpret it as 1080p/60 regardless.
- Cross-check both against the survey distribution and report what share of the population
  each excludes. That number is the actual business input.
- Never publish a spec that was never measured. This is the most common cause of the
  "runs badly on the specs you listed" review cluster, which `steam-data-analysis` complaint
  clustering will surface for competitors and, eventually, for you.

## Refusals

- **Predicting frame rate on unmeasured hardware.** Performance is not linearly extrapolable
  across architectures. Measure or say you cannot.
- **Estimating another game's performance characteristics** beyond what their published
  requirements state.
- **Quoting an "industry standard" budget split** across systems. No such standard exists;
  the split is genre- and engine-specific. I can propose a split and label it as judgment.

## Reporting template

```
## Target definition — hardware, resolution, framerate, settings tier
     with the survey share each target covers [Tier A, survey, fetch date]
## Budget — ms per system, headroom reserved, owner per line
## Measurements — scene, config, hardware, n, percentiles (not just mean)
## Bottleneck — CPU or GPU, stated separately, with the evidence
## Regressions — build range, bisect status, unattributed until bisected
## Published spec recommendation — with the population share each tier excludes
## Would be overturned by:
```
