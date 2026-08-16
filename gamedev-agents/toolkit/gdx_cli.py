#!/usr/bin/env python3
"""gdx — command-line data plane for the game-development agent cluster.

Every subcommand hits a verified source and prints a result carrying its
provenance. `--json` emits the full envelope for an agent to consume; the
default human output puts the limits directly under the number, because a
caveat printed somewhere else is a caveat nobody reads.

    python3 gdx_cli.py reviews 620 --max 200
    python3 gdx_cli.py languages 620 --max 400
    python3 gdx_cli.py themes 620 --theme "tutorial:tutorial,intro" --negative-only
    python3 gdx_cli.py compare 620 400 --json
    python3 gdx_cli.py ua --cpi 0.4-0.8 --conversion 0.01-0.05 --arppu 10-30

Two flags are REQUIRED on every command touching reviews:
    --purchase-type {all,steam,non_steam_purchase}
    --offtopic {include,exclude}
Valve's defaults for both are silently wrong for half of real analyses, so
this tool makes the caller decide rather than inherit them.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gdx import (  # noqa: E402
    Evidence,
    Range,
    SteamClient,
    SteamError,
    comparable_set_table,
    keyword_clusters,
    language_distribution,
    playtime_at_review_summary,
    positive_share,
    ua_payback,
)


def emit(ev: Evidence, as_json: bool) -> None:
    if as_json:
        print(ev.to_json(indent=2))
        return
    v = ev.value
    print(json.dumps(v, ensure_ascii=False, indent=2) if isinstance(v, (dict, list)) else v)
    print()
    print(f"  [Tier {ev.tier}] {ev.source}" + (f"  n={ev.n:,}" if ev.n is not None else ""))
    print(f"  retrieved: {ev.retrieved_at}")
    print(f"  method:    {ev.method}")
    print("  limits:")
    for lim in ev.limits:
        print(f"    - {lim}")


def parse_range(s: str) -> Range:
    """Accept `0.4-0.8` or a bare `0.5`. A bare value becomes a zero-width range."""
    s = s.strip()
    if "-" in s[1:]:
        i = s.index("-", 1)
        return Range(float(s[:i]), float(s[i + 1 :]))
    return Range(float(s), float(s))


def add_review_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--purchase-type",
        required=True,
        choices=["all", "steam", "non_steam_purchase"],
        help="REQUIRED. Valve defaults to `steam`, silently excluding keys and retail.",
    )
    p.add_argument(
        "--offtopic",
        required=True,
        choices=["include", "exclude"],
        help="REQUIRED. Whether review-bomb activity is counted. `exclude` for "
        "sentiment work, `include` for review-bomb analysis.",
    )
    p.add_argument("--max", type=int, default=200, help="cap on reviews fetched (default 200)")
    p.add_argument("--language", default="all")
    p.add_argument("--json", action="store_true")


def main() -> int:
    ap = argparse.ArgumentParser(prog="gdx", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("summary", help="aggregate review counts for an app")
    p.add_argument("appid", type=int)
    add_review_flags(p)

    p = sub.add_parser("reviews", help="positive share + playtime distribution")
    p.add_argument("appid", type=int)
    add_review_flags(p)

    p = sub.add_parser("languages", help="review-language distribution (localization input)")
    p.add_argument("appid", type=int)
    add_review_flags(p)
    p.add_argument("--min-count", type=int, default=2)

    p = sub.add_parser("themes", help="keyword theme triage over a review corpus")
    p.add_argument("appid", type=int)
    add_review_flags(p)
    p.add_argument(
        "--theme",
        action="append",
        required=True,
        metavar="NAME:w1,w2",
        help="repeatable, e.g. --theme 'perf:fps,stutter,lag'",
    )
    p.add_argument("--negative-only", action="store_true")
    p.add_argument("--max-hours", type=float, default=None, help="only reviews at or below this playtime_at_review")

    p = sub.add_parser("details", help="store metadata for an app")
    p.add_argument("appid", type=int)
    p.add_argument("--country", default="us")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("compare", help="comparable-set table from several appids")
    p.add_argument("appids", type=int, nargs="+")
    p.add_argument("--country", default="us")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("ua", help="UA payback as an interval (no point estimates)")
    p.add_argument("--cpi", required=True, help="e.g. 0.4-0.8")
    p.add_argument("--conversion", required=True, help="e.g. 0.01-0.05")
    p.add_argument("--arppu", required=True, help="e.g. 10-30")
    p.add_argument("--json", action="store_true")

    args = ap.parse_args()

    if args.cmd == "ua":
        out = ua_payback(parse_range(args.cpi), parse_range(args.conversion), parse_range(args.arppu))
        print(json.dumps(out, ensure_ascii=False, indent=2))
        if "STRADDLES" in out["verdict"]:
            print("\n  The inputs do not determine the decision. Narrow them before committing spend.")
        return 0

    client = SteamClient()

    try:
        if args.cmd == "details":
            emit(client.app_details(args.appid, country=args.country), args.json)
            return 0

        if args.cmd == "compare":
            details = [client.app_details(a, country=args.country) for a in args.appids]
            emit(comparable_set_table(details), args.json)
            return 0

        include_offtopic = args.offtopic == "include"

        if args.cmd == "summary":
            emit(
                client.review_summary(
                    args.appid,
                    purchase_type=args.purchase_type,
                    include_offtopic=include_offtopic,
                    language=args.language,
                ),
                args.json,
            )
            return 0

        corpus = client.collect_reviews(
            args.appid,
            purchase_type=args.purchase_type,
            include_offtopic=include_offtopic,
            language=args.language,
            max_reviews=args.max,
        )

        if args.cmd == "reviews":
            emit(positive_share(corpus), args.json)
            print()
            emit(playtime_at_review_summary(corpus), args.json)
        elif args.cmd == "languages":
            emit(language_distribution(corpus, min_count=args.min_count), args.json)
        elif args.cmd == "themes":
            themes = {}
            for spec in args.theme:
                if ":" not in spec:
                    ap.error(f"--theme must be NAME:word1,word2 — got {spec!r}")
                name, words = spec.split(":", 1)
                themes[name] = [w.strip() for w in words.split(",") if w.strip()]
            emit(
                keyword_clusters(
                    corpus,
                    themes,
                    voted_up=False if args.negative_only else None,
                    max_playtime_hours=args.max_hours,
                ),
                args.json,
            )
        return 0

    except SteamError as exc:
        print(f"steam request failed: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"analysis refused: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
