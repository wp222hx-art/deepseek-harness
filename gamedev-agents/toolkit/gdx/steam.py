"""Steam Store API client — the cluster's Tier A data plane.

`skills/steam-data-analysis/SKILL.md` documents four traps in this API. Prose
asks an agent to remember them; this module makes them structural, because the
first three produce a WRONG ANSWER SILENTLY — no error, no warning, just a
biased corpus that looks fine.

  1. `purchase_type` defaults to `steam`, silently excluding keys and
     retail activations. Here it is a required argument with no default,
     so a caller must decide rather than inherit Valve's.

  2. `filter_offtopic_activity` defaults to excluding review bombs. That
     default is right for sentiment work and WRONG for review-bomb analysis,
     so it too is explicit, and the chosen value is recorded in the result's
     method string.

  3. `filter=all` never terminates: the cursor keeps returning pages forever.
     Termination here is by cursor repetition and empty-page detection, not
     by trusting the API to stop.

  4. `playtime_forever` is playtime NOW, not at review time. Any engagement
     analysis wants `playtime_at_review`. Both are surfaced, and the limits
     field says which is which.

Network policy: stdlib only (no third-party dependency to install), explicit
timeouts, retry with backoff on transient failures, and a rate limit that is
deliberately conservative. We are a guest on someone else's infrastructure.
"""

from __future__ import annotations

import gzip
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Iterator, Literal

from .evidence import Evidence, utc_now

STORE = "https://store.steampowered.com"
USER_AGENT = "gamedev-agents-toolkit/1.0 (+research; contact via repository)"

PurchaseType = Literal["all", "steam", "non_steam_purchase"]
ReviewFilter = Literal["recent", "updated", "all"]


class SteamError(RuntimeError):
    """A Steam request failed in a way the caller must see, not paper over."""


@dataclass
class RateLimiter:
    """Minimum spacing between requests. Conservative by intent.

    Valve publishes no rate limit for the store endpoints; appdetails is known
    to throttle aggressively. Absent a documented limit, the correct behaviour
    is to be gentler than necessary rather than to discover the limit by
    hitting it.
    """

    min_interval_s: float = 1.5
    _last: float = 0.0

    def wait(self) -> None:
        delta = time.monotonic() - self._last
        if delta < self.min_interval_s:
            time.sleep(self.min_interval_s - delta)
        self._last = time.monotonic()


class SteamClient:
    def __init__(
        self,
        *,
        timeout_s: float = 20.0,
        max_retries: int = 3,
        rate_limit_s: float = 1.5,
    ) -> None:
        self.timeout_s = timeout_s
        self.max_retries = max_retries
        self.limiter = RateLimiter(rate_limit_s)

    # ── transport ───────────────────────────────────────────────────────────

    def _get_json(self, url: str) -> Any:
        last: Exception | None = None
        for attempt in range(self.max_retries):
            self.limiter.wait()
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "application/json",
                    "Accept-Encoding": "gzip",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                    raw = resp.read()
                    if resp.headers.get("Content-Encoding") == "gzip":
                        raw = gzip.decompress(raw)
                    return json.loads(raw.decode("utf-8", errors="replace"))
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last = exc
                if attempt < self.max_retries - 1:
                    # Exponential backoff. A throttled endpoint that we retry
                    # immediately is an endpoint we are making worse.
                    time.sleep(2.0 * (2**attempt))
        raise SteamError(f"GET {url} failed after {self.max_retries} attempts: {last}")

    # ── reviews ─────────────────────────────────────────────────────────────

    def review_summary(
        self,
        appid: int,
        *,
        purchase_type: PurchaseType,
        include_offtopic: bool,
        language: str = "all",
    ) -> Evidence:
        """Aggregate review counts for an app.

        `purchase_type` and `include_offtopic` are REQUIRED. Their Valve
        defaults are reasonable for Valve's purposes and wrong for at least
        half of ours; making the caller choose is the point.
        """
        params = {
            "json": "1",
            "num_per_page": "0",
            "purchase_type": purchase_type,
            "language": language,
            "filter_offtopic_activity": "0" if include_offtopic else "1",
        }
        url = f"{STORE}/appreviews/{appid}?" + urllib.parse.urlencode(params)
        data = self._get_json(url)
        if not data.get("success"):
            raise SteamError(f"appreviews/{appid} returned success={data.get('success')!r}")

        s = data.get("query_summary", {})
        total = int(s.get("total_reviews", 0))
        pos = int(s.get("total_positive", 0))

        limits = [
            f"purchase_type={purchase_type}"
            + (
                " — excludes keys and retail activations, which for a title with heavy "
                "bundle or key distribution can be most of its players"
                if purchase_type == "steam"
                else ""
            ),
            (
                "off-topic review activity INCLUDED — review-bomb periods are in these "
                "counts; do not read as steady-state sentiment"
                if include_offtopic
                else "off-topic review activity EXCLUDED by Valve's own classifier — "
                "suitable for sentiment, unsuitable for review-bomb analysis"
            ),
            "review counts are not sales; the review-to-sales ratio varies by genre, "
            "price, and region by more than an order of magnitude",
        ]
        if language != "all":
            limits.append(f"restricted to language={language}")

        return Evidence(
            value={
                "appid": appid,
                "total_reviews": total,
                "total_positive": pos,
                "total_negative": int(s.get("total_negative", 0)),
                "review_score": s.get("review_score"),
                "review_score_desc": s.get("review_score_desc"),
                "positive_share": (pos / total) if total else None,
            },
            tier="A",
            source=f"Steam Store review API, appid {appid}",
            method=(
                f"GET /appreviews/{appid} with num_per_page=0, "
                f"purchase_type={purchase_type}, language={language}, "
                f"filter_offtopic_activity={'0' if include_offtopic else '1'}"
            ),
            limits=tuple(limits),
            n=total,
        )

    def iter_reviews(
        self,
        appid: int,
        *,
        purchase_type: PurchaseType,
        include_offtopic: bool,
        language: str = "all",
        review_filter: ReviewFilter = "recent",
        max_reviews: int = 1000,
        day_range: int | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Yield review records, terminating reliably.

        Trap 3 lives here. With `filter=all` the cursor never stops returning
        pages, so a naive `while cursor:` loop runs until the process is killed.
        Termination is enforced three ways: a hard `max_reviews` cap, an
        empty-page check, and cursor-repetition detection.

        `max_reviews` is a required-in-spirit bound with a finite default. An
        unbounded crawl of someone else's API is not a research method.
        """
        if review_filter == "all" and day_range is None:
            # Valve's own docs pair `filter=all` with `day_range`; without it
            # the traversal has no natural end at all.
            day_range = 365

        cursor = "*"
        seen_cursors: set[str] = set()
        yielded = 0

        while yielded < max_reviews:
            params = {
                "json": "1",
                "num_per_page": str(min(100, max_reviews - yielded)),
                "purchase_type": purchase_type,
                "language": language,
                "filter": review_filter,
                "filter_offtopic_activity": "0" if include_offtopic else "1",
                "cursor": cursor,
            }
            if day_range is not None:
                params["day_range"] = str(day_range)

            url = f"{STORE}/appreviews/{appid}?" + urllib.parse.urlencode(params)
            data = self._get_json(url)
            if not data.get("success"):
                raise SteamError(f"appreviews/{appid} returned success={data.get('success')!r}")

            batch = data.get("reviews") or []
            if not batch:
                return  # genuine end of data

            for r in batch:
                yield r
                yielded += 1
                if yielded >= max_reviews:
                    return

            nxt = data.get("cursor")
            if not nxt or nxt in seen_cursors:
                return  # cursor repeated — the API is looping, so we stop
            seen_cursors.add(nxt)
            cursor = nxt

    def collect_reviews(
        self,
        appid: int,
        *,
        purchase_type: PurchaseType,
        include_offtopic: bool,
        language: str = "all",
        review_filter: ReviewFilter = "recent",
        max_reviews: int = 1000,
    ) -> Evidence:
        """Collect a review corpus as an Evidence-wrapped list.

        The `limits` field states the sampling honestly: `filter=recent` gives
        the most recent N, which is a time-window sample and not a random one.
        Nobody should read percentages off this corpus as if it were the
        population without seeing that sentence.
        """
        rows = list(
            self.iter_reviews(
                appid,
                purchase_type=purchase_type,
                include_offtopic=include_offtopic,
                language=language,
                review_filter=review_filter,
                max_reviews=max_reviews,
            )
        )

        limits = [
            f"sample of {len(rows):,} reviews via filter={review_filter}, NOT a random "
            "sample of all reviews — `recent` is a time-window sample skewed to the "
            "current build and current player population",
            f"purchase_type={purchase_type}",
            (
                "off-topic activity included"
                if include_offtopic
                else "off-topic activity excluded by Valve's classifier"
            ),
            "`playtime_forever` is playtime NOW, not at review time; use "
            "`playtime_at_review` for anything about the state the reviewer was in",
            "reviewers are not players — the population that writes reviews is "
            "self-selected toward strong opinions at both ends",
        ]
        if language != "all":
            limits.append(f"restricted to language={language}")

        return Evidence(
            value=rows,
            tier="A",
            source=f"Steam Store review API, appid {appid}",
            method=(
                f"paginated GET /appreviews/{appid}, filter={review_filter}, "
                f"purchase_type={purchase_type}, language={language}, "
                f"filter_offtopic_activity={'0' if include_offtopic else '1'}, "
                f"cap={max_reviews}, cursor-repeat termination"
            ),
            limits=tuple(limits),
            n=len(rows),
        )

    # ── store metadata ──────────────────────────────────────────────────────

    def app_details(self, appid: int, *, country: str = "us", language: str = "en") -> Evidence:
        """Store metadata for one app.

        Price is country-specific and captured at a moment in time; both facts
        are in the limits because a price quoted without them is misleading.
        """
        params = {"appids": str(appid), "cc": country, "l": language}
        url = f"{STORE}/api/appdetails?" + urllib.parse.urlencode(params)
        data = self._get_json(url)
        entry = (data or {}).get(str(appid)) or {}
        if not entry.get("success"):
            raise SteamError(f"appdetails for {appid} returned success=false (app may be delisted or region-locked)")

        d = entry.get("data", {})
        price = d.get("price_overview") or {}
        return Evidence(
            value={
                "appid": appid,
                "name": d.get("name"),
                "type": d.get("type"),
                "is_free": d.get("is_free"),
                "release_date": (d.get("release_date") or {}).get("date"),
                "coming_soon": (d.get("release_date") or {}).get("coming_soon"),
                "developers": d.get("developers"),
                "publishers": d.get("publishers"),
                "genres": [g.get("description") for g in (d.get("genres") or [])],
                "categories": [c.get("description") for c in (d.get("categories") or [])],
                "controller_support": d.get("controller_support"),
                "metacritic": (d.get("metacritic") or {}).get("score"),
                "price_final_cents": price.get("final"),
                "price_currency": price.get("currency"),
                "discount_percent": price.get("discount_percent"),
                "platforms": d.get("platforms"),
                "supported_languages": d.get("supported_languages"),
            },
            tier="A",
            source=f"Steam appdetails, appid {appid}",
            method=f"GET /api/appdetails?appids={appid}&cc={country}&l={language}",
            limits=(
                f"price is for country={country} at retrieval time and changes with "
                "sales; a price quoted without its date and region is misleading",
                "`genres` and `categories` are publisher-declared, not verified by Valve",
                "endpoint is undocumented and throttles aggressively — cache results",
                "metacritic score, where present, covers press reviews only and often "
                "reflects the launch build rather than the current one",
            ),
        )
