---
name: using-the-toolkit
description: Run the gdx command-line data plane to fetch and analyse real Steam data with provenance attached. Use whenever a question needs actual numbers rather than recalled ones — review sentiment, language distribution, playtime, comparable sets, or UA arithmetic.
---

# Using the toolkit

The other skills describe method. `gdx` is the part that runs. Use it whenever a
question needs a real number, because a recalled number is not evidence and this
cluster's entire claim is that its figures are traceable.

The toolkit lives at `gamedev-agents/toolkit/`. It needs no installation —
Python 3 standard library only.

```bash
cd gamedev-agents/toolkit
python3 gdx_cli.py --help
```

## The two flags you must always decide

Every review command requires `--purchase-type` and `--offtopic`. They have no
defaults, deliberately. Valve's defaults are reasonable for Valve and silently
wrong for about half of real analyses, and "silently" is the problem: the API
returns a clean, plausible corpus either way.

| Flag | Choose | When |
|---|---|---|
| `--purchase-type steam` | Steam-purchased only | You want purchase-verified sentiment |
| `--purchase-type all` | Includes keys, retail | Almost always — a key-heavy title's players are mostly outside `steam` |
| `--offtopic exclude` | Valve's classifier removes bomb periods | Sentiment, quality, retention work |
| `--offtopic include` | Bomb periods retained | Review-bomb analysis — and only that |

If you find yourself unsure which to pick, that uncertainty is a real finding
about the question, not a reason to guess. Say which one you chose and why, in
the deliverable.

## Commands

```bash
# Aggregate counts (cheap, one request)
python3 gdx_cli.py summary 620 --purchase-type all --offtopic exclude

# Positive share as a Wilson interval + playtime-at-review percentiles
python3 gdx_cli.py reviews 620 --purchase-type all --offtopic exclude --max 300

# Review-language distribution — the localization priority input
python3 gdx_cli.py languages 620 --purchase-type all --offtopic exclude --max 500

# Keyword theme triage, negative reviews from short sessions
python3 gdx_cli.py themes 620 \
  --purchase-type all --offtopic exclude --max 400 \
  --theme "perf:fps,stutter,lag,crash" \
  --theme "tutorial:tutorial,intro,onboarding" \
  --negative-only --max-hours 2

# Store metadata; comparable-set table
python3 gdx_cli.py details 620
python3 gdx_cli.py compare 620 400 220 --json

# UA arithmetic — intervals in, interval out
python3 gdx_cli.py ua --cpi 0.4-0.8 --conversion 0.01-0.05 --arppu 10-30
```

Add `--json` to any command to get the full evidence envelope for onward
processing.

## What comes back

Every result carries `tier`, `source`, `method`, `retrieved_at`, `n`, and a
non-empty `limits` list. That envelope is not decoration — it is what makes the
number usable by another role under the handoff contract.

**When you quote a figure from this toolkit, carry its limits with it.** Not a
summary of them, not "with caveats" — the actual lines. They are written to be
pasted.

## Using it from Python

```python
import sys; sys.path.insert(0, "gamedev-agents/toolkit")
from gdx import SteamClient, positive_share, keyword_clusters

c = SteamClient()
corpus = c.collect_reviews(620, purchase_type="all", include_offtopic=False, max_reviews=300)
print(positive_share(corpus).render())
```

`Evidence.derive()` is how you compute something new without losing provenance.
It takes the **worst** tier of its inputs and unions their limits. There is no
parameter to override the tier, because every real instance of "the tier
improved" is a mistake.

```python
combined = tier_a_result.derive(
    my_value, method="what I did", others=[tier_c_result]
)
assert combined.tier == "C"   # a Tier C input makes a Tier C conclusion
```

## What the toolkit refuses

- **`Evidence` cannot be built without limits.** An empty limits list raises.
  Every measurement has a population it did not cover.
- **UA arithmetic returns intervals.** When the interval straddles break-even,
  the verdict says so instead of picking a side. That is the honest answer:
  the inputs do not determine the decision.
- **Pagination is capped and terminates by cursor-repeat detection.** Steam's
  `filter=all` cursor never stops on its own.
- **`keyword_clusters` disclaims itself in its own limits.** It is triage for
  finding candidate themes to hand-verify, never a finding to report.

## Rate limiting

The client waits 1.5s between requests. A 500-review corpus therefore takes
roughly a minute. Do not remove it and do not run many instances in parallel —
Valve publishes no rate limit for these endpoints, and the correct behaviour
absent a documented limit is to be gentler than necessary.

Cache aggressively: `--json > corpus.json` once, then analyse the file
repeatedly rather than refetching.

## Extending it

Adding a source is the same discipline as adding a role:

1. Verify the source and add its row to `docs/data-sources.md` — endpoint,
   auth, real rate limits, actual field names, commercial-use status.
2. Write the client so every return value is an `Evidence` with honest limits.
3. Add a live test that proves the traps are handled, not just that the call
   succeeds.

A source with no row in the registry does not get a client.
