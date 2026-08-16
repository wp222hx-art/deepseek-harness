# Verified Data Source Registry

Every analytical claim produced by this agent cluster must trace to a row in this table.
A capability with no row here does not exist. Do not invent one.

Verification date: **2026-08-16**. Re-verify before relying on rate limits or field names.

Legend for **Trust**:

- **A — Authoritative**: first-party operator of the data. Numbers are facts about their own platform.
- **B — Measured third party**: real measurement, disclosed methodology, known error bars.
- **C — Modeled estimate**: extrapolation or panel modeling. Directional only, never a decision input alone.
- **D — Anecdotal**: forums, posts, individual studio claims. Hypothesis generation only.

---

## 1. Platform / storefront (Trust A)

| Source | Endpoint | Auth | Verified limits | What it is authoritative for |
|---|---|---|---|---|
| Steam Store review API | `GET store.steampowered.com/appreviews/<appid>?json=1` | none | 20/page default, `num_per_page` max **100**; paginate via `cursor` | Real review text, score, playtime at review, dev responses |
| Steamworks Web API | `partner.steamgames.com/doc/webapi` (public host `api.steampowered.com`) | API key | key permission scopes; partner-only host `partner.steam-api.com` | App metadata, own-title sales (partner only) |
| Steam app details | `store.steampowered.com/api/appdetails?appids=<id>` | none | undocumented, throttles aggressively — cache hard | Price, genres, release date, tags, requirements |
| Xbox Requirements (XR) | `learn.microsoft.com/gaming/gdk/docs/store/policies/console/...` | public | public but versioned by GDK release | The **only** publicly documented console cert requirements |

### Steam review API — verified response fields

Confirmed against official Steamworks documentation. These fields are what makes serious
retention and sentiment analysis possible, so they are listed exactly:

```
query_summary: num_reviews, review_score, review_score_desc,
               total_positive, total_negative, total_reviews
cursor
reviews[]:
  recommendationid
  author: steamid, num_games_owned, num_reviews,
          playtime_forever, playtime_last_two_weeks,
          playtime_at_review, deck_playtime_at_review, last_played
  language, review
  timestamp_created, timestamp_updated
  voted_up, votes_up, votes_funny, weighted_vote_score, comment_count
  steam_purchase, received_for_free, written_during_early_access
  developer_response, timestamp_dev_responded
  primarily_steam_deck
```

Verified request parameters: `filter` (`recent` | `updated` | `all`), `language`,
`day_range` (max **365**, only with `filter=all`), `cursor`, `review_type`,
`purchase_type` (**default is `steam`, not `all`**), `num_per_page` (max 100),
`filter_offtopic_activity` (default filters out review bombs; pass `0` to include).

**Four traps that invalidate naive analysis** — every review-based claim must state which apply:

1. `purchase_type` defaults to `steam`, silently excluding keys, gifts, and retail activations.
2. `filter_offtopic_activity` defaults to filtering review bombs out. If the question *is*
   about a review bomb, you must pass `0` or you will measure nothing.
3. `filter=all` uses helpfulness-weighted sliding windows and **never** exhausts. Only
   `recent` or `updated` terminate. Using `all` for a full dump is an infinite loop.
4. `playtime_at_review` is the honest engagement signal. `playtime_forever` keeps growing
   after the review was written and will overstate engagement at review time.

### Steam Hardware & Software Survey (Trust A) — the only public spec-distribution truth

`store.steampowered.com/hwsurvey`. Monthly, opt-in sample of the actual Steam population.
This is the **only** defensible basis for a PC minimum/recommended-spec decision. Verified
2026-08-16, representative rows:

| Dimension | Verified value |
|---|---|
| Windows share | 93.67% (Win11 64-bit 70.26%, Win10 64-bit 23.30%) |
| Linux / SteamOS | 4.01% total; SteamOS Holo 0.89% |
| macOS | 2.32% |
| System RAM | 16 GB 40.97%, 32 GB 36.93%, 8 GB 7.98% |
| VRAM | 8 GB 25.32%, 16 GB 25.90%, 12 GB 12.88%, 6 GB 5.65% |
| Primary resolution | 1920x1080 51.10%, 2560x1440 21.46%, 3840x2160 4.95% |
| Most common GPU | RTX 3060 3.71%; RTX 4060 Laptop 3.44%; RTX 5070 3.40% |

**Limits.** Opt-in, so it under-samples users who decline the prompt. It counts *machines
that launched Steam*, not machines that will buy your genre — a hardcore-sim audience skews
far above these medians and a pixel-art roguelike far below. Values move monthly; always
re-read rather than citing a remembered figure.

### Steam Deck / Steam Machine compatibility (Trust A, fully public)

`partner.steamgames.com/doc/steamdeck/compat`. Unlike console cert, this checklist is public
and may be cited verbatim. Badges: **Verified** / **Playable** / **Unsupported** / **Unknown**.

Verified-badge criteria confirmed 2026-08-16:

- **Controller**: full support for Deck / Steam Controller inputs; default config must reach
  all content; no in-game setting may be required to enable it.
- **Glyphs**: on-screen glyphs must match the active input device.
- **Text input**: must use a Steamworks on-screen-keyboard API or a controller-navigable entry.
- **Performance**: default config must be playable — **30 fps @ 800p on Deck**, **30 fps @ 1080p
  on Steam Machine**.
- **No device-compatibility warnings** shown to the user.
- **Launchers** must themselves meet every requirement, including controller navigability.
- **Deck display**: must run at a Deck-supported resolution (1280x800 preferred, or 1280x720);
  interface text must never fall below **9 px at 1280x800** (12 px recommended).

Process facts: results preview on the partner site, **auto-publish after ~1 week** of no action;
a rating never blocks release, only presentation; Verified on Deck implies Verified on Machine;
Unsupported almost always means unsupported middleware/anti-cheat/codec, or a Proton gap.

### Wishlists (Trust A, mechanics only — counts are private)

`partner.steamgames.com/doc/marketing/wishlist`. Another title's wishlist count is **not
obtainable**; only its owner sees it. What *is* public and citable is the mechanism:

- Notification triggers: release, Early Access → Full Release transition, demo availability
  (developer-triggered, within two weeks of demo launch), and discounts.
- **Discount notification requires ≥20% off, on at least the lowest-priced package, lasting
  >8 hours.** Discounting only a Deluxe SKU sends nothing.
- **1–2 week per-appID email cooldown**, extended during seasonal sales.
- Only email-verified accounts receive notifications.
- Valve states plainly: **"there's no formula to accurately predict sales from wishlists."**
  Any agent quoting a fixed wishlist→sales conversion ratio as fact contradicts the platform
  holder. Conversion ranges may be discussed only as Tier C with the source named.

---

## 2. Catalog / metadata (Trust A–B)

| Source | Auth | Verified limits | Notes |
|---|---|---|---|
| IGDB (Twitch) | Twitch client ID + secret, OAuth | **4 req/sec**, up to 8 open requests; 429 on breach | Cross-platform catalog, genres, themes, franchises, release dates, artwork refs |

IGDB is the correct source for *cross-platform* catalog questions. Steam alone cannot answer
"what shipped in this genre across console and PC".

---

## 3. Sales and audience estimates (Trust C — never alone)

| Source | Auth | Verified limits | Mandatory disclosure |
|---|---|---|---|
| SteamSpy | none | ~1 req/min for `all` requests | See below. Non-negotiable. |

SteamSpy's own documentation states the following. Any output using SteamSpy must carry these:

- **Not 100% correct.** Extrapolated from a limited sample of user profiles.
- Margin of error is quoted at **98% confidence**. ~2% of games fall outside their stated margin.
- **Do not trust any number below 30,000 owners.** Explicitly stated by the source.
- **"Owned" ≠ "sold".** Includes retail activations, bundles, gifts, promotions, and
  **free-weekend grants**. A free weekend can add up to ~25M phantom owners, and the license
  is only revoked on next login — so the distortion persists and can make owner counts *fall*.
- Data is sampled over 3 days (per-app) to 7 days (geo). **"Completely unreliable for
  recently released games."**
- Non-Steamworks sales on GOG / Epic / Origin are invisible to it.

Practical rule: SteamSpy sets an **order of magnitude**, never a number in a business case.
Below 30k owners, report "below reliable detection threshold", not a figure.

---

## 4. Live-ops / KPI benchmarks (Trust B, with sample bias)

| Source | Access | Coverage |
|---|---|---|
| GameAnalytics — Mobile Retention Benchmarks 2026 | free PDF | D1/D7/D30 medians and top-decile |
| Adjust — Gaming App Insights 2026 | free report | Top 5,000 apps, Jan 2024–Jan 2026, 23 genres, 6 regions, 21 countries |
| Sensor Tower — State of Gaming 2026 | free summary; granular data paid | Mobile revenue/download estimates |
| Newzoo — Global Games Market Report | free tier | Market sizing, forecasts |
| GDC — State of the Game Industry 2026 | free PDF, registration | 2,300+ respondents; workforce, AI adoption, business models |

### Verified benchmark figures — cite exactly, never round upward

GameAnalytics Mobile Retention Benchmarks 2026 (measuring 2025 performance):

| Metric | Median | Top 10% |
|---|---|---|
| D1 retention | ~22% | ~40% |
| D7 retention | ~4% | ~12% |
| D30 retention | ~0.7% | ~4% |

The report explicitly proposes replacing the classic **40/20/10** rule of thumb with a more
realistic **35/15/5** for top-tier targets.

**Mandatory sample-bias disclosure**, stated by the source itself: GameAnalytics is used
predominantly by **indie and early-stage teams**; many top studios keep data in-house and never
appear in public benchmarks. These medians therefore describe the *accessible-tool population*,
not the industry. Also: genre matters enormously — hybrid-casual and midcore long-term
retention are not comparable.

Adjust 2026, cross-checked (different panel, different definition — do not merge with the above):

- D1 retention across all genres: **27%** in 2025
- Day-zero sessions: **1.65**, stable, near-uniform across genres
- Global CPI **$0.56** (+30% YoY); slots $4.47, idle RPG $3.19, strategy $1.03
- Global CPM **$4.34** (+20% YoY); North America **$15.98**
- Median paid-to-organic install ratio **3.33** (+61% YoY)
- ATT opt-in **39%** (Q1 2026); sports 54%, action 50%

**Never average GameAnalytics and Adjust together.** Different panels, different cohort
definitions, different populations. Report them side by side, or pick one and say which.

---

## 5. Console certification (Trust A, but access-restricted)

| Platform | Requirement set | Public? |
|---|---|---|
| Xbox | Xbox Requirements (**XR**) | **Yes** — Microsoft Learn, versioned per GDK |
| PlayStation | Technical Requirements Checklist (**TRC**) | **No** — gated behind PlayStation Partners NDA |
| Nintendo | **Lotcheck** guidelines | **No** — gated behind Nintendo Developer Portal NDA |

**Hard red line.** Sony TRC and Nintendo Lotcheck content is NDA-protected and not public.
The agent must never generate, guess, reconstruct, or "recall" specific TRC/Lotcheck
requirement numbers or text. It may only:

1. Cite publicly documented Xbox XR by its documented identifier.
2. Point the user to their own licensed portal copy.
3. Read a TRC/Lotcheck document **the user supplies into the workspace** and reason over it
   locally, without reproducing it into any external request.

A fabricated cert requirement is worse than no answer: it causes a failed submission.

### Age rating (Trust A, public)

Age classification is the one compliance domain that is fully public and questionnaire-driven.

| Body | Region | Route |
|---|---|---|
| IARC | multi-region, digital storefronts | One questionnaire → simultaneous ESRB / PEGI / USK / ClassInd / ACB / GRAC ratings |
| ESRB | US / Canada | IARC for digital; separate process for physical |
| CERO | Japan | **Not** an IARC member — separate national submission |

IARC is a questionnaire, not a playthrough: the answers you give determine the rating, and a
wrong answer is a compliance failure rather than a rejection. The agent may help a team walk
the disclosure categories and identify which content triggers which descriptor, and must state
that the final rating is issued by the body, not predicted by the agent.

---

## 6. Art / visual style (Trust B for method, not for taste)

| Capability | Method | Honest limitation |
|---|---|---|
| Style similarity | CLIP / DINO embedding cosine similarity | Measures *visual proximity*, not quality or appeal |
| Aesthetic scoring | CLIP-based IAA (peer-reviewed: Hentschel et al. 2022, *CLIP knows image aesthetics*) | Predicts *average human rating*, correlates weakly with commercial success |
| Palette / value / silhouette | Deterministic image processing (OpenCV / PIL) | Fully objective and reproducible — prefer this for measurable claims |

**Do not claim** an art style will sell better. There is no public dataset linking art style to
commercial outcome with controlled confounders. Art analysis produces *measurable descriptions*
(palette, contrast ratio, saturation distribution, silhouette readability, style-neighbor set)
and *comparisons against a named reference corpus* — never a market prediction.

---

## 7. Explicitly unavailable — do not fabricate

| Wanted | Reality |
|---|---|
| Actual unit sales for another company's game | Not public. Only the publisher and platform know. |
| Wishlist counts for another game | Steamworks-private to that title's owner. |
| Competitor revenue, ARPU, LTV, cohort curves | Private. Third-party figures are modeled estimates (Trust C). |
| Sony TRC / Nintendo Lotcheck text | NDA. See section 5. |
| CCU history | Steam exposes current/peak-today only; historical series come from third-party scrapers (Trust B/C). |
| "Which art style sells best" | No controlled public dataset exists. |

When asked for any of these, the correct response is to state that it is not obtainable, name
the closest legitimate proxy, and state that proxy's error characteristics.
