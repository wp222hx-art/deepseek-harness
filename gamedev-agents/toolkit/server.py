"""gdx server — dispatch console for the game-development agent cluster.

Stdlib only, matching the toolkit's no-dependency rule. There is no build step
and no framework: the whole point of this layer is that it can be read and
audited in an afternoon, and a 1 GB sandbox can run it.

What it exposes:

    GET  /                  the console (static)
    GET  /api/roles         the full routing table
    GET  /api/health        liveness + toolkit self-check
    POST /api/route         {question} -> ranked candidates
    POST /api/run           {command, params} -> Evidence, serialised whole

The one rule this file enforces above all others: **/api/run never returns a
bare value.** Every success carries the full Evidence envelope — tier, source,
method, retrieved_at, and the complete limits list. The frontend cannot render
a number without its provenance because the API never sends one.

Errors are returned verbatim rather than smoothed into a friendly message. When
Steam throttles, the right thing to show the analyst is that Steam throttled.

Run:  python3 gamedev-agents/toolkit/server.py --port 8080
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from gdx import (  # noqa: E402
    Range,
    SteamClient,
    SteamError,
    comparable_set_table,
    keyword_clusters,
    language_distribution,
    playtime_at_review_summary,
    positive_share,
    route_question,
    routing_table,
    ua_payback,
    verify_commands_exist,
)
from gdx.routing import COMMANDS  # noqa: E402

STATIC = HERE / "web"

# One client for the process so the 1.5 s rate limiter is actually shared.
# A per-request client would silently defeat it and hammer Valve.
CLIENT = SteamClient()


class BadRequest(ValueError):
    """Caller error. Distinguished from upstream failure so the UI can say which."""


# ── parameter coercion ──────────────────────────────────────────────────────


def need(params: dict[str, Any], key: str) -> Any:
    if key not in params or params[key] in (None, ""):
        raise BadRequest(f"缺少必填参数：{key}")
    return params[key]


def as_int(params: dict[str, Any], key: str, default: int | None = None) -> int:
    raw = params.get(key)
    if raw in (None, ""):
        if default is None:
            raise BadRequest(f"缺少必填参数：{key}")
        return default
    try:
        return int(str(raw).strip())
    except ValueError:
        raise BadRequest(f"{key} 必须是整数，收到 {raw!r}") from None


def as_bool(params: dict[str, Any], key: str) -> bool:
    raw = params.get(key)
    if isinstance(raw, bool):
        return raw
    if raw in (None, ""):
        raise BadRequest(f"缺少必填参数：{key}（该参数没有安全默认值，必须显式选择）")
    return str(raw).strip().lower() in ("1", "true", "yes", "on")


def as_purchase_type(params: dict[str, Any]) -> str:
    v = str(need(params, "purchase_type")).strip()
    if v not in ("all", "steam", "non_steam_purchase"):
        raise BadRequest(f"purchase_type 非法：{v!r}")
    return v


def as_range(params: dict[str, Any], key: str) -> Range | float:
    """Accept '1.2' or '0.9-1.6'. A range input stays a range all the way
    through the arithmetic; that is the whole reason ua_payback exists."""
    raw = str(need(params, key)).strip()
    if "-" in raw[1:]:  # skip a leading minus sign
        idx = raw.index("-", 1)
        lo, hi = raw[:idx], raw[idx + 1 :]
        try:
            return Range(float(lo), float(hi))
        except ValueError:
            raise BadRequest(f"{key} 区间格式应为 low-high，收到 {raw!r}") from None
    try:
        return float(raw)
    except ValueError:
        raise BadRequest(f"{key} 必须是数字或 low-high 区间，收到 {raw!r}") from None


def corpus(params: dict[str, Any], *, default_max: int = 200):
    return CLIENT.collect_reviews(
        as_int(params, "appid"),
        purchase_type=as_purchase_type(params),
        include_offtopic=as_bool(params, "include_offtopic"),
        max_reviews=as_int(params, "max_reviews", default_max),
    )


# ── commands ────────────────────────────────────────────────────────────────
#
# Each returns either an Evidence or a plain dict. Evidence is serialised with
# its full envelope; a dict is passed through only for `ua`, which returns
# interval strings that are already self-describing.


def cmd_summary(p: dict[str, Any]):
    return CLIENT.review_summary(
        as_int(p, "appid"),
        purchase_type=as_purchase_type(p),
        include_offtopic=as_bool(p, "include_offtopic"),
    )


def cmd_reviews(p: dict[str, Any]):
    c = corpus(p)
    return {
        "positive_share": positive_share(c).to_dict(),
        "playtime": playtime_at_review_summary(c).to_dict(),
    }


def cmd_languages(p: dict[str, Any]):
    return language_distribution(corpus(p))


def cmd_themes(p: dict[str, Any]):
    themes = p.get("themes") or {
        "性能/崩溃": ["crash", "lag", "stutter", "fps", "performance", "崩溃", "卡顿", "掉帧"],
        "价格": ["price", "expensive", "worth", "refund", "价格", "贵", "退款"],
        "内容量": ["short", "content", "hours", "repetitive", "内容", "重复", "时长"],
        "难度": ["difficult", "hard", "easy", "balance", "难度", "太难", "平衡"],
        "本地化": ["translation", "chinese", "language", "翻译", "中文", "汉化"],
        "BUG": ["bug", "broken", "glitch", "unplayable", "闪退", "卡住"],
    }
    if not isinstance(themes, dict) or not themes:
        raise BadRequest("themes 必须是非空的 {主题: [关键词]} 映射")
    return keyword_clusters(corpus(p), themes)


def cmd_details(p: dict[str, Any]):
    return CLIENT.app_details(as_int(p, "appid"))


def cmd_compare(p: dict[str, Any]):
    raw = str(need(p, "appids"))
    ids = [s.strip() for s in raw.replace("，", ",").split(",") if s.strip()]
    if len(ids) < 2:
        raise BadRequest("可比集至少需要 2 个 appid")
    if len(ids) > 8:
        raise BadRequest("一次最多 8 个 appid（每个请求限速 1.5 秒）")
    try:
        nums = [int(i) for i in ids]
    except ValueError:
        raise BadRequest(f"appid 列表含非整数：{raw!r}") from None
    return comparable_set_table([CLIENT.app_details(n) for n in nums])


def cmd_ua(p: dict[str, Any]):
    return ua_payback(
        as_range(p, "cpi"), as_range(p, "conversion_rate"), as_range(p, "arppu")
    )


HANDLERS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "summary": cmd_summary,
    "reviews": cmd_reviews,
    "languages": cmd_languages,
    "themes": cmd_themes,
    "details": cmd_details,
    "compare": cmd_compare,
    "ua": cmd_ua,
}


def serialise(result: Any) -> Any:
    """Evidence -> full envelope. Never unwrap to a bare value."""
    if hasattr(result, "to_dict"):
        return result.to_dict()
    if isinstance(result, dict):
        return {k: serialise(v) for k, v in result.items()}
    return result


# ── HTTP ────────────────────────────────────────────────────────────────────


@dataclass
class Reply:
    status: int
    body: Any


class Handler(BaseHTTPRequestHandler):
    server_version = "gdx/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write(f"{self.log_date_time_string()} {fmt % args}\n")
        sys.stderr.flush()

    # -- helpers --

    def send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path) -> None:
        types = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".svg": "image/svg+xml",
        }
        try:
            data = path.read_bytes()
        except OSError:
            self.send_json(404, {"error": "not found"})
            return
        self.send_response(200)
        self.send_header("Content-Type", types.get(path.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def read_json(self) -> dict[str, Any]:
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise BadRequest("Content-Length 非法") from None
        if n <= 0:
            return {}
        if n > 1_000_000:
            raise BadRequest("请求体过大")
        try:
            return json.loads(self.rfile.read(n).decode("utf-8")) or {}
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            raise BadRequest(f"JSON 解析失败：{e}") from None

    # -- routes --

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/api/roles":
            self.send_json(200, {"roles": routing_table()})
            return
        if path == "/api/health":
            problems = verify_commands_exist()
            self.send_json(
                200 if not problems else 500,
                {
                    "ok": not problems,
                    "roles": len(routing_table()),
                    "commands": sorted(COMMANDS),
                    "problems": problems,
                },
            )
            return

        rel = "index.html" if path == "/" else path.lstrip("/")
        target = (STATIC / rel).resolve()
        if not str(target).startswith(str(STATIC.resolve())):
            self.send_json(403, {"error": "forbidden"})
            return
        if not target.is_file():
            self.send_json(404, {"error": f"not found: {path}"})
            return
        self.send_file(target)

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        try:
            payload = self.read_json()

            if path == "/api/route":
                q = str(payload.get("question") or "")
                cands = route_question(q, limit=int(payload.get("limit") or 3))
                from gdx.routing import route_dict

                self.send_json(
                    200,
                    {
                        "question": q,
                        "candidates": [
                            {
                                "score": c.score,
                                "matched": c.matched,
                                "route": route_dict(c.route),
                            }
                            for c in cands
                        ],
                    },
                )
                return

            if path == "/api/run":
                name = str(payload.get("command") or "")
                if name not in HANDLERS:
                    raise BadRequest(f"未知命令：{name!r}")
                params = payload.get("params") or {}
                if not isinstance(params, dict):
                    raise BadRequest("params 必须是对象")
                result = HANDLERS[name](params)
                self.send_json(
                    200,
                    {
                        "ok": True,
                        "command": name,
                        "result": serialise(result),
                    },
                )
                return

            self.send_json(404, {"error": f"not found: {path}"})

        except BadRequest as e:
            self.send_json(400, {"ok": False, "kind": "bad_request", "error": str(e)})
        except SteamError as e:
            # Upstream failure, reported as upstream failure. Pretending this
            # is a client error would send the analyst looking in the wrong place.
            self.send_json(
                502, {"ok": False, "kind": "upstream", "error": f"Steam 接口失败：{e}"}
            )
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            self.send_json(
                500,
                {
                    "ok": False,
                    "kind": "internal",
                    "error": f"{type(e).__name__}: {e}",
                },
            )


def main() -> int:
    ap = argparse.ArgumentParser(description="gdx dispatch console")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--host", default="0.0.0.0")
    args = ap.parse_args()

    problems = verify_commands_exist()
    if problems:
        print("REFUSING TO START — routing table names commands that do not exist:")
        for p in problems:
            print(f"  - {p}")
        return 1

    if not (STATIC / "index.html").is_file():
        print(f"REFUSING TO START — missing {STATIC / 'index.html'}")
        return 1

    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"gdx console on http://{args.host}:{args.port}")
    print(f"  {len(routing_table())} roles, {len(COMMANDS)} commands")
    sys.stdout.flush()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
