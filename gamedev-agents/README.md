# Game Development Agent Cluster

A professional-grade agent cluster for game development, built on the DeepSeek
Harness preset system. Twelve roles, fourteen skills, one verified data-source
registry.

The design premise, stated plainly: **the line between a professional agent and a
plausible-sounding one is not prompt quality — it is whether every conclusion can
be traced to a verifiable source.** So the build order was sources first, roles
second, skills third. No role in this cluster was given an analytical capability
that no verified data source supports.

---

## What this is not

Before the capability list, the refusals — because they are the load-bearing part.

- It does **not** predict sales from wishlist counts. Valve states verbatim that
  "there's no formula to accurately predict sales from wishlists." An agent
  quoting a fixed conversion ratio as fact is contradicting the platform holder.
- It does **not** reconstruct Sony TRC or Nintendo Lotcheck requirements. Those
  are NDA-gated. Not approximately, not from memory, not when the user says they
  already have access.
- It does **not** predict commercial performance from art style. No dataset
  supports a causal claim of that shape.
- It does **not** average incompatible benchmark panels. GameAnalytics D1 median
  and Adjust D1 median are measured on different populations; blending them
  invents a number nobody measured.
- It does **not** emit a synthesized cross-role confidence score. There is no
  defensible arithmetic combining a telemetry measurement with a design judgment.

Each refusal is encoded in a skill body and restated in the persona of every role
that could be asked to violate it.

---

## Layout

```
gamedev-agents/
├── docs/data-sources.md        # the verified source registry — the cluster's foundation
├── skills/                     # 15 skill bundles (the knowledge layer)
├── presets/                    # 12 generated, mountable agent presets
├── toolkit/                    # the EXECUTABLE data plane — real queries, real numbers
│   ├── gdx/                    #   evidence envelope, Steam client, analysis, routing
│   ├── gdx_cli.py              #   command-line entry point
│   ├── server.py               #   the dispatch console (stdlib HTTP, no build step)
│   ├── web/                    #   the console frontend — zero dependencies
│   └── tests/                  #   offline unit tests + live Steam integration tests
└── scripts/
    ├── roles.mjs               # role manifest — the single source of truth
    ├── generate-presets.mjs    # emits presets/ from the manifest
    ├── validate-presets.py     # structural validation, incl. the isolate-realm rule
    ├── check-server.py         # boots the console on a real socket and probes it
    └── check.sh                # everything above, in one command
```

## Running it

The toolkit needs no installation — Python 3 standard library only.

```bash
cd gamedev-agents/toolkit

# real query against live Steam, provenance attached
python3 gdx_cli.py reviews 620 --purchase-type all --offtopic exclude --max 300

# offline unit tests (fast) — proves the guardrails refuse bad provenance
python3 tests/test_evidence.py

# live integration tests (slow, rate-limited by design)
python3 tests/test_live_steam.py
```

### The dispatch console

```bash
python3 gamedev-agents/toolkit/server.py --port 8080
```

Ask a question in Chinese or English; it returns the roles that could own it,
what each of them can actually fetch today, and — for the ones that can — a form
that runs the real query. `?q=...` deep-links a dispatch so it can be shared.

Three things the UI does on purpose, all of them the opposite of what a
dashboard usually does:

- **It shows the runner-up.** A question matching two roles is ambiguous. The
  console lists both with their match scores rather than picking one and
  looking confident about it.
- **It never collapses the limits.** Every result renders its full limits list
  inline, at full size. `renderEvidence` refuses to draw a value whose envelope
  has no limits, and there is a browser fixture asserting that refusal — a
  disclosure that can be hidden is a disclosure that will be.
- **It says what each role *cannot* get.** Every role carries a `gap`, including
  the working ones. Four of the eleven can fetch nothing today, and the console
  states why (your telemetry, a playtest, an image channel) instead of producing
  a plausible essay.

Whether a role is executable is **derived**, never declared: it is true if and
only if the routing table names toolkit commands that exist. An earlier draft
set that flag by hand and immediately promised hardware-survey data the client
has no endpoint for; `verify_commands_exist()` now makes that class of drift a
startup failure rather than a UI lie.

Sample output — note that the caveats are printed *with* the number, not
filed away somewhere else:

```
{ "positive": 98, "total": 100, "share_95ci": "0.93–0.9945" }

  [Tier A] Steam Store review API, appid 620  n=100
  retrieved: 2026-08-16T11:11:35+00:00
  method:    Wilson score 95% interval on 98/100 positive
  limits:
    - sample of 100 reviews via filter=recent, NOT a random sample of all reviews…
    - `playtime_forever` is playtime NOW, not at review time…
    - reviewers are not players — the population that writes reviews is self-selected…
```

**The toolkit makes the evidence rules structural rather than aspirational.**
`Evidence` cannot be constructed without a non-empty `limits` list; `derive()`
takes the *worst* tier of its inputs and has no parameter to override it; UA
arithmetic returns intervals and reports "STRADDLES BREAK-EVEN" when the inputs
do not determine the decision. The unit tests assert each of these refusals.

The live tests also confirm the documented API traps are real rather than
folklore. On Portal 2, `purchase_type=all` versus Valve's `steam` default is a
difference of **76,439 reviews** — an analysis run on the default silently
omits them.

Presets are **generated**, not hand-written. The twelve compositions are
structurally identical and differ only in persona, skills, and a few capability
flags; maintaining them by hand guarantees drift, and the rule that drifts most
easily also fails hardest — a service row outside an `isolate` realm publishes
process-globally, so the second session mounting the preset collides with the
first. Encoding the realm structure once means it is either right everywhere or
wrong everywhere, and wrong everywhere is caught by the first mount.

```bash
node gamedev-agents/scripts/generate-presets.mjs   # regenerate
python3 gamedev-agents/scripts/validate-presets.py # verify before shipping
```

The validator parses both YAML files per preset, resolves `!!js` nodes as opaque
tokens so surrounding structure still validates, and checks: the isolate-realm
rule, row id uniqueness, preset id regex `[a-z0-9][a-z0-9-]*`, `order` uniqueness
across the cluster, that `preset.yml` carries no `id` (it comes from the
directory name), that skill discovery actually points at the preset's own
`skills/`, and that every carried skill has parseable frontmatter with a
kebab-case `name` matching its directory.

---

## The twelve roles

| Preset id | Role | Domain | Owns |
|---|---|---|---|
| `gamedev-orchestrator` | 调度 | — | Routing, multi-role composition, evidence handoff contract |
| `gamedev-market-analyst` | 市场分析 | 市场 | Sizing, comparable sets, category trends |
| `gamedev-competitive-analyst` | 竞品情报 | 市场 | Competitor teardown from public signals |
| `gamedev-store-marketer` | 商店页与发行 | 市场 | Store conversion, wishlist mechanics, launch cadence |
| `gamedev-art-director` | 美术方向 | 画风 | Style analysis, palette/value structure, reference sets |
| `gamedev-game-designer` | 策划 | 策划 | Core loops, economy, progression, scope |
| `gamedev-liveops-analyst` | 运营分析 | 运营 | Retention, churn, attribution, UA economics |
| `gamedev-community-manager` | 社区运营 | 运营 | Feedback to priority, review bombs, crisis comms |
| `gamedev-compliance-officer` | 平台合规 | 工程 | Cert readiness, Deck compatibility, age rating |
| `gamedev-performance-engineer` | 性能预算 | 工程 | Target specs, frame budgets, regression tracking |
| `gamedev-qa-lead` | QA 与自动化 | 工程 | Test strategy, reproduction, crash triage |
| `gamedev-localization-manager` | 本地化 | 工程 | Language priority, i18n audit, loc QA |

The four domains the request named — 画风, 市场, 运营, 策划 — are each covered,
with 市场 and 运营 split across multiple roles because the questions inside them
draw on different evidence and demand different refusals.

---

## Roles → skills → data sources

Every skill is carried by at least one role. `evidence-discipline` and
`cluster-orchestration` are carried by **all** of them: the first is the
cluster's constitution, the second is the handoff contract each role owes its
callers.

| Skill | Carried by | Primary sources | Trust |
|---|---|---|---|
| `evidence-discipline` | **all 12** | — (methodology) | — |
| `cluster-orchestration` | **all 12** | — (methodology) | — |
| `using-the-toolkit` | orchestrator, market, competitive, liveops, community, store, localization | the `gdx` toolkit (live Steam) | A |
| `market-research` | orchestrator, market, competitive, art, game-designer, store, localization | IGDB, SteamSpy, Steam | A / B / C |
| `competitive-intelligence` | orchestrator, market, competitive, art, game-designer, store | Steam reviews, achievements, price history | A |
| `steam-data-analysis` | market, competitive, liveops, community, localization | Steam review API, appdetails | A |
| `store-page-conversion` | market, competitive, community, store | Steamworks wishlist docs, Steam tags | A |
| `community-management` | liveops, community, store, qa | Steam reviews, forums, own telemetry | A / D |
| `platform-compliance` | compliance, performance, qa, localization | Xbox XR, Steam Deck checklist, IARC | A |
| `liveops-analytics` | orchestrator, game-designer, liveops, community | GameAnalytics 2026, Adjust 2026, own telemetry | A / B |
| `game-design` | orchestrator, game-designer, liveops | precedent + own playtests | A / precedent |
| `qa-automation` | compliance, performance, qa | own capture, crash telemetry | A |
| `performance-budgeting` | compliance, performance, qa | Steam Hardware Survey, own capture | A |
| `localization-strategy` | compliance, localization | Steam review `language` field | A |
| `art-direction-analysis` | art | CIELAB extraction, CLIP/DINO embeddings | A (own compute) |

This table is derived from `scripts/roles.mjs`; regenerate the presets and
re-read the manifest rather than trusting it if the two ever disagree.

Full endpoint, auth, rate-limit, and field-level detail lives in
[`docs/data-sources.md`](docs/data-sources.md). **A capability with no row in
that registry does not exist.** That file is the thing to update first when the
cluster needs a new analytical power.

---

## The evidence model

Four trust tiers, applied to every figure that enters a deliverable:

| Tier | Meaning | Example |
|---|---|---|
| **A** | Authoritative first-party | Steam review API response; your own telemetry |
| **B** | Measured third party, disclosed method | Adjust benchmark medians |
| **C** | Modeled estimate | SteamSpy owner bands |
| **D** | Anecdotal | Forum posts, individual studio claims |

Every reported figure carries **value + tier + source + date + method + limits**.
A number without that envelope is not an analysis result.

Three rules cross role boundaries, enforced by the orchestrator:

1. **A tier never improves in transit.** Tier C that passes through two roles is
   still Tier C in the deliverable.
2. **The limits field is never dropped.** A receiving role must reject a handoff
   lacking provenance rather than repair it.
3. **Arithmetic on uncertain inputs produces ranges, never points.** Multiplying
   three point estimates produces a fourth with none of their error — that is how
   a business case becomes fiction.

The failure mode this exists to prevent is specific to clusters: Role A produces
"SteamSpy band 500k–1M owners [Tier C, wide]". Role B reads it and writes
"500k owners". Role C computes revenue from that. By the deliverable, a modeled
estimate has become a business case and nobody can see where it happened.

Every recommendation ends with **what would overturn it**. A claim with no
falsifier is an opinion and must be labeled as one.

---

## Installing a role

Presets are self-contained: each directory carries its own `skills/`, and the
composition resolves them relative to itself, so a preset directory works
wherever it is dropped.

```bash
cp -r gamedev-agents/presets/gamedev-market-analyst \
      "${DSH_HOME:-$HOME/.dsh}/.agent-presets/"
```

The preset id comes from the directory name and must match
`[a-z0-9][a-z0-9-]*`. Do not edit the shipped preset install beside the
deployment's own config — an upgrade overwrites it.

To customize a role, edit `scripts/roles.mjs` and regenerate rather than editing
a generated `agent.cordis.yml`; hand edits are overwritten on the next run.

---

## Extending the cluster

Adding a role is three steps, in this order, and the order is the discipline:

1. **Verify the sources first.** Add rows to `docs/data-sources.md` with endpoint,
   auth, real rate limits, actual field names, and commercial-use status. If no
   source supports the role's analysis, stop here — the role does not get
   invented capabilities.
2. **Write the skill.** State what is measurable and what is judgment, give the
   method, and write the refusals explicitly. A skill that only describes
   capabilities and never describes limits will be over-trusted.
3. **Add the role to `scripts/roles.mjs`**, regenerate, and validate.

The generator refuses to write on a malformed preset id, a duplicate `order`, or
a named skill that does not exist. The validator refuses on a broken realm
structure or malformed skill frontmatter. Both refuse loudly rather than
producing a preset that fails at mount time in front of a user.
