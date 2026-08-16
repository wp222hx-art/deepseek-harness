"""Evidence envelope — the type every query result in this toolkit returns.

The cluster's whole credibility claim is that a figure travels with its
provenance. Prose in a SKILL.md asks an agent to do that; this module makes it
structural, so a result that lost its provenance cannot be constructed at all.

Trust tiers, matching docs/data-sources.md:

  A  Authoritative first-party. The operator of the platform, reporting facts
     about their own platform. A Steam review API response is Tier A about
     Steam reviews.
  B  Measured third party with a disclosed method and known error bars.
  C  Modeled estimate. Extrapolation or panel modeling. Directional only.
  D  Anecdotal. Forum posts, individual studio claims. Hypothesis generation.

The rules enforced here are the ones stated in `evidence-discipline` and the
`cluster-orchestration` handoff contract:

  * A tier never improves in transit. `derive()` takes the WORST tier of its
    inputs; there is deliberately no way to pass a better one.
  * The limits field is never dropped. It is required at construction, and
    `derive()` unions the limits of every input.
  * Arithmetic on uncertain inputs produces ranges, never points.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any, Iterable, Sequence

TIERS = ("A", "B", "C", "D")
_TIER_RANK = {t: i for i, t in enumerate(TIERS)}


def utc_now() -> str:
    """ISO-8601 UTC timestamp, second precision. Every result is dated."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class EvidenceError(ValueError):
    """Raised when a result would be constructed without valid provenance."""


@dataclass(frozen=True)
class Evidence:
    """A value that cannot exist without its provenance.

    `value` is whatever the query produced. Everything else is the envelope the
    cluster requires: tier, source, retrieval date, method, and limits.

    `limits` is mandatory and must be non-empty. This is the field that gets
    dropped in real workflows, and dropping it is how a caveated estimate turns
    into a confident number three hops later. An empty limits list is almost
    always a lie: every measurement has a population it did not cover.
    """

    value: Any
    tier: str
    source: str
    method: str
    limits: tuple[str, ...]
    retrieved_at: str = field(default_factory=utc_now)
    n: int | None = None

    def __post_init__(self) -> None:
        if self.tier not in _TIER_RANK:
            raise EvidenceError(f"tier must be one of {TIERS}, got {self.tier!r}")
        for name in ("source", "method"):
            if not str(getattr(self, name)).strip():
                raise EvidenceError(f"`{name}` is required and must be non-empty")
        if not self.limits or not all(str(x).strip() for x in self.limits):
            raise EvidenceError(
                "`limits` is required and must be non-empty. Every measurement has a "
                "population it did not cover; state it. If you genuinely believe there "
                "are no limits, say why explicitly as the single limit entry."
            )
        if self.n is not None and self.n < 0:
            raise EvidenceError("`n` cannot be negative")

    # ── provenance-preserving transforms ────────────────────────────────────

    def derive(
        self,
        value: Any,
        *,
        method: str,
        extra_limits: Sequence[str] = (),
        others: Iterable["Evidence"] = (),
        n: int | None = None,
    ) -> "Evidence":
        """Produce a new Evidence from this one (and optionally others).

        The tier of the result is the WORST tier among all inputs. There is no
        parameter to override it, because every real-world instance of "the
        tier improved" is a mistake: combining a Tier A measurement with a
        Tier C estimate produces a Tier C conclusion, and no amount of
        arithmetic launders the estimate.

        Limits accumulate. A derived figure inherits every constraint of every
        input, because those constraints still apply to it.
        """
        inputs = [self, *others]
        tier = worst_tier(e.tier for e in inputs)

        limits: list[str] = []
        for e in inputs:
            for lim in e.limits:
                if lim not in limits:
                    limits.append(lim)
        for lim in extra_limits:
            if lim not in limits:
                limits.append(lim)

        sources = []
        for e in inputs:
            if e.source not in sources:
                sources.append(e.source)

        return Evidence(
            value=value,
            tier=tier,
            source=" + ".join(sources),
            method=method,
            limits=tuple(limits),
            retrieved_at=min(e.retrieved_at for e in inputs),
            n=n,
        )

    def with_limit(self, limit: str) -> "Evidence":
        """Attach an additional caveat, keeping everything else."""
        if limit in self.limits:
            return self
        return replace(self, limits=(*self.limits, limit))

    # ── rendering ───────────────────────────────────────────────────────────

    def render(self) -> str:
        """One-line disclosure in the format the cluster's skills require."""
        parts = [f"[Tier {self.tier}", self.source]
        if self.n is not None:
            parts.append(f"n={self.n:,}")
        parts.append(self.retrieved_at)
        head = f"{self.value} " + ", ".join(parts) + "]"
        return head + "\n  method: " + self.method + "\n  limits: " + "; ".join(self.limits)

    def to_dict(self) -> dict[str, Any]:
        return {
            "value": self.value,
            "tier": self.tier,
            "source": self.source,
            "method": self.method,
            "limits": list(self.limits),
            "retrieved_at": self.retrieved_at,
            "n": self.n,
        }

    def to_json(self, **kw: Any) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, **kw)


def worst_tier(tiers: Iterable[str]) -> str:
    """The lowest-trust tier in the set. Used wherever evidence combines."""
    ranks = [_TIER_RANK[t] for t in tiers if t in _TIER_RANK]
    if not ranks:
        raise EvidenceError("no valid tiers supplied")
    return TIERS[max(ranks)]


@dataclass(frozen=True)
class Range:
    """An interval. The only legal result of arithmetic on uncertain inputs.

    Rendered as a range everywhere, including when low == high, so a reader is
    never invited to mistake a computed interval for a measured point.
    """

    low: float
    high: float

    def __post_init__(self) -> None:
        if self.low > self.high:
            raise EvidenceError(f"range low {self.low} exceeds high {self.high}")

    def __mul__(self, other: "Range | float | int") -> "Range":
        o = other if isinstance(other, Range) else Range(float(other), float(other))
        c = [self.low * o.low, self.low * o.high, self.high * o.low, self.high * o.high]
        return Range(min(c), max(c))

    __rmul__ = __mul__

    def __add__(self, other: "Range | float | int") -> "Range":
        o = other if isinstance(other, Range) else Range(float(other), float(other))
        return Range(self.low + o.low, self.high + o.high)

    __radd__ = __add__

    @property
    def spread(self) -> float:
        """How wide the interval is relative to its midpoint. Report this."""
        mid = (self.low + self.high) / 2
        return float("inf") if mid == 0 else (self.high - self.low) / abs(mid)

    def __str__(self) -> str:
        def fmt(v: float) -> str:
            return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.4g}"

        return f"{fmt(self.low)}–{fmt(self.high)}"
