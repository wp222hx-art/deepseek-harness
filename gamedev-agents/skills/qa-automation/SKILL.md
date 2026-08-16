---
name: qa-automation
description: Test strategy and automation for games — determinism, replay and smoke testing, crash triage, build verification, and bug report quality. Use this Skill when asked how to test a game, why a bug is not reproducing, how to set up automated verification, or to triage crash and stability data. Emphasizes determinism as the precondition for all automation and forbids reporting unreproduced issues as understood.
---

# QA Automation

Game testing differs from general software testing in one decisive way: the system under test
is usually **non-deterministic** — time-stepped, physics-driven, input-driven, often
network-coupled. Every automation strategy either solves determinism first or produces flaky
tests that the team learns to ignore, which is worse than no tests.

Read `evidence-discipline` first.

## Determinism is the precondition, not a nice-to-have

Before writing any automated test, establish what is deterministic and what is not. Audit:

- **Fixed timestep for simulation.** Variable-timestep simulation cannot be replayed. If the
  simulation is coupled to frame time, automation is limited to smoke and crash detection
  until that is fixed. Say so plainly rather than building tests that will flake.
- **Seeded RNG, with the seed logged.** Every random source must be seedable and the seed must
  appear in the crash log and the test report. An unlogged seed makes a failure unreproducible
  by construction.
- **Input capture and replay.** If inputs can be recorded and re-fed to a fixed-timestep
  simulation, you get replay testing — the single highest-value automation in games, because
  it turns any player-found bug into a permanent regression test.
- **Isolate non-determinism sources**: floating-point differences across platforms, thread
  scheduling, network timing, asset load order, GPU driver behavior.

If the codebase is not deterministic, that finding **is** the deliverable. Recommending a test
pyramid onto a non-deterministic simulation is advice that will waste months.

## The layered strategy

Ordered by cost-effectiveness, not by fashion.

**1. Build verification (cheapest, highest value).** Does it compile, cook, package, and
launch on every target? Does it reach the main menu, load a save, and enter gameplay? A
five-minute smoke test catching a broken build saves a whole team's day. Run per commit.

**2. Unit tests on pure logic.** Damage formulas, inventory rules, economy arithmetic, save
serialization, state machines. These are ordinary deterministic code and should be tested
ordinarily. The economy model from `game-design` belongs here — a sources-and-sinks model with
a terminal-state check is a unit test.

**3. Replay regression.** Recorded input sequences replayed against a fixed timestep, asserting
end state. Requires determinism. Converts every fixed bug into a permanent guard.

**4. Automated traversal.** Scripted or randomized agents walking the level set, detecting
crashes, falls through geometry, unreachable objectives, and soft-locks. Cheap to run
overnight, and finds a class of bug humans find slowly.

**5. Performance capture.** Automated per-build frame-time capture on the fixed benchmark
scene — see `performance-budgeting`. Percentile-based alerting, not average-based.

**6. Human exploratory testing.** Not replaceable and should not be attempted. Automation
exists to protect human tester time for what only humans do: judging whether it is fun,
noticing what is subtly wrong, and going where nobody scripted.

Note what is deliberately absent: broad UI-automation suites over gameplay. They are
expensive, they flake, and teams stop trusting them. Argue for them only with a specific case.

## "It doesn't reproduce" — the actual procedure

An unreproduced bug is not understood, and must never be reported as understood. Work the
axes systematically rather than guessing:

1. **Seed.** Was the RNG seed captured? If not, that is the first fix, and it is more valuable
   than fixing this bug.
2. **Build.** Exact build number, configuration, and platform. "Latest" is not a build.
3. **State.** Save file, player progression, unlocked content, settings. Most non-reproducing
   bugs are state-dependent, not action-dependent.
4. **Timing.** Frame-rate-dependent bugs reproduce on some hardware and not others. Try the
   target hardware from `performance-budgeting`, and try artificially low and high frame rates.
5. **Sequence.** Did the reporter do something before the reported steps? Session-length and
   ordering dependencies are common and rarely reported.
6. **Concurrency.** Thread-scheduling bugs are load-dependent. Try under load.

If it still does not reproduce, the honest report is:

```
Not reproduced across 40 attempts spanning 3 hardware configurations and
2 build configs [Tier A, own testing, 2026-08-16].
Not understood. Not fixed.
Instrumentation added: RNG seed and input-buffer state now written to the
crash log, so the next occurrence is diagnosable.
```

Never write a speculative root cause into a bug tracker as though it were a finding. It will
be read as one by everybody downstream, and a wrong root cause is more expensive than none.

## Crash triage

- **Group by stack signature, not by reporter description.** Descriptions of the same crash
  vary wildly; signatures do not.
- **Rank by affected-user count, not by occurrence count.** One user crashing 400 times is a
  different problem from 400 users crashing once, and occurrence-count ranking systematically
  buries the second.
- **Segment by build, platform, hardware, and driver version.** A crash concentrated on one
  GPU vendor or one driver revision has a completely different fix path.
- **Track crash-free session rate over builds** as the top-line stability metric, with the
  session definition stated — see `liveops-analytics` cohort rules.
- **Correlate with review complaints.** Crashes players actually notice show up in
  `steam-data-analysis` complaint clustering. A crash that is frequent in telemetry and absent
  from reviews may be recovering gracefully; one that is rare in telemetry and prominent in
  reviews may be losing player data. Both are findings.

## Bug report quality

A bug report is evidence. Require of each:

- Exact build, platform, hardware, and settings
- Reproduction steps, with the observed success rate across attempts ("3 of 10", not
  "sometimes")
- Expected versus actual, stated separately
- Attachments: save, log, seed, video
- Severity **and** frequency as separate fields — they are independent axes and collapsing
  them into one number destroys the prioritization signal

Reports missing the build number or the reproduction rate should be sent back. The
round-trip is cheaper than a developer spending a day on an unspecified target.

## Refusals

- **Reporting a root cause that was not verified by reproduction or by a fix that demonstrably
  resolves the issue.** Speculation labeled as diagnosis is the highest-cost error in this
  domain.
- **Estimating bug counts or quality levels from a build's surface characteristics.** Not
  observable.
- **Claiming a test suite provides coverage it does not.** State what is untested; the
  untested surface is the actionable information.
- **Certifying release readiness.** QA reports what was tested and what was found. The release
  decision is a business decision informed by that, and is not this agent's to make.

## Reporting template

```
## Determinism state — what is deterministic, what is not, what that rules out
## Coverage — what is tested, at which layer, and explicitly what is NOT
## Findings — grouped by signature, ranked by affected users
     each with build, platform, reproduction rate, and evidence attached
## Unreproduced — listed as unreproduced and not understood, with instrumentation added
## Stability trend — crash-free session rate by build, session definition stated
## Not covered — explicit, so no reader infers coverage that does not exist
```
