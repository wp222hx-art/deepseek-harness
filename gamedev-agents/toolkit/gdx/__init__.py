"""gdx — the game-development agent cluster's executable data plane.

The skills describe method. This package is the part that actually runs: it
fetches from verified sources and returns results that carry their provenance
as a matter of type, not of discipline.

Design rule: every public function returns an `Evidence`, and `Evidence`
cannot be constructed without source, method, and a non-empty limits list.
An agent using this toolkit cannot accidentally produce a bare number.

    from gdx import SteamClient, positive_share

    c = SteamClient()
    reviews = c.collect_reviews(
        620, purchase_type="all", include_offtopic=False, max_reviews=200
    )
    print(positive_share(reviews).render())
"""

from .analysis import (
    comparable_set_table,
    keyword_clusters,
    language_distribution,
    playtime_at_review_summary,
    positive_share,
    ua_payback,
    wilson_interval,
)
from .evidence import Evidence, EvidenceError, Range, worst_tier
from .routing import (
    COMMANDS,
    ROUTE_BY_ID,
    ROUTES,
    Candidate,
    Route,
    route_question,
    routing_table,
    verify_commands_exist,
)
from .steam import SteamClient, SteamError

__all__ = [
    "COMMANDS",
    "ROUTES",
    "ROUTE_BY_ID",
    "Candidate",
    "Evidence",
    "EvidenceError",
    "Range",
    "Route",
    "SteamClient",
    "SteamError",
    "comparable_set_table",
    "keyword_clusters",
    "language_distribution",
    "playtime_at_review_summary",
    "positive_share",
    "route_question",
    "routing_table",
    "ua_payback",
    "verify_commands_exist",
    "wilson_interval",
    "worst_tier",
]

__version__ = "1.0.0"
