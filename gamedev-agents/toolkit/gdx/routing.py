"""Routing — which role owns a question, and what evidence it can actually bring.

This is the executable half of `cluster-orchestration`. That skill contains a
routing table in prose; here it is data, so the dispatcher, the web UI, and the
tests all read the same source rather than three drifting copies.

Three design decisions worth stating:

1. **Routing returns candidates with scores, not one winner.** A question that
   matches two roles is genuinely ambiguous, and hiding that behind a confident
   single answer is the same failure this cluster exists to avoid. The UI shows
   the runner-up.

2. **`executable` is derived, never declared.** A role is executable if and only
   if `commands` is non-empty, and every command names a real function in this
   toolkit. An earlier draft of this file set the flag by hand and immediately
   drifted: it promised the performance engineer could fetch hardware data that
   `steam.py` has no endpoint for. Derivation makes that class of lie
   structurally impossible.

3. **Capability and gap are separate fields.** Most roles are neither fully
   served nor fully blocked. The liveops analyst can run UA interval arithmetic
   today but cannot touch retention without your telemetry. Collapsing that into
   one boolean would have to round in some direction, and either direction
   misleads. So `commands` says what runs, `gap` says what does not, and the UI
   shows both.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# ── commands the toolkit actually implements ────────────────────────────────
#
# Each entry corresponds to a subcommand of gdx_cli.py and, through it, to a
# function in this package. `verify_commands_exist()` below checks that
# correspondence, and the test suite calls it, so a command named here that is
# not implemented fails the build rather than the user's request.


@dataclass(frozen=True)
class Param:
    key: str
    label: str
    kind: str  # "int" | "text" | "enum" | "bool"
    required: bool = True
    default: Any = None
    choices: tuple[str, ...] = ()
    help: str = ""


@dataclass(frozen=True)
class Command:
    name: str
    label: str
    #: What it returns, in one line, for the UI to show before it is run.
    returns: str
    params: tuple[Param, ...]


APPID = Param("appid", "Steam AppID", "int", help="例：620 = Portal 2")

# The two flags whose Valve defaults are wrong for analysis. They are required
# at the API layer on purpose; the UI must therefore ask, never assume.
PURCHASE_TYPE = Param(
    "purchase_type",
    "购买类型",
    "enum",
    default="all",
    choices=("all", "steam", "non_steam_purchase"),
    help="Valve 默认 steam，会静默排除 key 与零售激活。Portal 2 上这个差异实测为 76,439 条评论。",
)
OFFTOPIC = Param(
    "include_offtopic",
    "包含离题评论（评论轰炸）",
    "bool",
    default=False,
    help="Valve 默认排除。做情感分析时排除，做评论轰炸分析时必须包含。",
)
MAXREV = Param(
    "max_reviews",
    "抓取评论上限",
    "int",
    required=False,
    default=200,
    help="限速 1.5s/请求，每页约 100 条。",
)

COMMANDS: dict[str, Command] = {
    c.name: c
    for c in (
        Command(
            "summary",
            "评论汇总",
            "总评论数、好评数、好评率（Tier A）",
            (APPID, PURCHASE_TYPE, OFFTOPIC),
        ),
        Command(
            "reviews",
            "好评率 + 游玩时长分布",
            "Wilson 置信区间与 playtime_at_review 分位数（Tier A）",
            (APPID, PURCHASE_TYPE, OFFTOPIC, MAXREV),
        ),
        Command(
            "languages",
            "评论语种分布",
            "各语种评论占比，用于本地化排序（Tier A，含循环性警告）",
            (APPID, PURCHASE_TYPE, OFFTOPIC, MAXREV),
        ),
        Command(
            "themes",
            "主题关键词分诊",
            "按去重作者计数的主题命中（Tier A 语料，关键词匹配非语义聚类）",
            (APPID, PURCHASE_TYPE, OFFTOPIC, MAXREV),
        ),
        Command(
            "details",
            "商店元数据",
            "价格、发行日、类型、平台、手柄支持（Tier A）",
            (APPID,),
        ),
        Command(
            "compare",
            "可比集对照表",
            "多个 appid 的元数据并排（Tier A，选样偏差不可由表内验证）",
            (
                Param("appids", "AppID 列表", "text", help="逗号分隔，例：620,400,220"),
            ),
        ),
        Command(
            "ua",
            "买量回本区间",
            "revenue/install 与回本倍数，输出区间而非点估计（Tier 取决于输入）",
            (
                Param("cpi", "CPI", "text", help="点值或区间，例：1.2 或 0.9-1.6"),
                Param("conversion_rate", "付费转化率", "text", help="例：0.02 或 0.015-0.03"),
                Param("arppu", "ARPPU", "text", help="例：18 或 12-25"),
            ),
        ),
    )
}


# ── the routing table ───────────────────────────────────────────────────────
#
# `patterns` are matched case-insensitively against the question. They are
# intentionally bilingual: the cluster is used in Chinese and the source data is
# English, so a router that only understands one of them is broken half the time.


@dataclass(frozen=True)
class Route:
    role_id: str
    name: str
    domain: str
    owns: str
    patterns: tuple[str, ...]
    #: Evidence tiers this role can normally bring to a question.
    tiers: tuple[str, ...]
    #: Toolkit commands that serve this role. Empty means nothing runs today.
    commands: tuple[str, ...] = ()
    #: What the toolkit CANNOT supply for this role. Required when `commands`
    #: is empty; strongly encouraged otherwise. Shown verbatim in the UI.
    gap: str = ""
    skills: tuple[str, ...] = ()

    @property
    def executable(self) -> bool:
        """Derived, never declared. See module docstring, decision 2."""
        return bool(self.commands)


ROUTES: tuple[Route, ...] = (
    Route(
        role_id="gamedev-market-analyst",
        name="市场分析",
        domain="市场",
        owns="市场规模、可比集构建、品类趋势",
        patterns=(
            r"市场|规模|品类|赛道|趋势|可比|对标|销量|营收|定价|price|market|genre|sizing|revenue|comparable",
        ),
        tiers=("A", "C"),
        commands=("summary", "reviews", "details", "compare", "ua"),
        gap=(
            "评论数不是销量。评论转销量的比值随品类、价格、地区变化超过一个数量级，"
            "工具包不会替你乘那个系数——任何规模推算都是 Tier C，必须标注假设。"
        ),
        skills=("market-research", "steam-data-analysis", "using-the-toolkit"),
    ),
    Route(
        role_id="gamedev-competitive-analyst",
        name="竞品情报",
        domain="市场",
        owns="竞品拆解、公开信号追踪",
        patterns=(r"竞品|对手|竞争|拆解|抄|借鉴|competitor|rival|teardown|versus|vs\b",),
        tiers=("A",),
        commands=("summary", "reviews", "details", "compare", "themes"),
        gap=(
            "只能看到竞品的公开信号。留存、买量成本、内部路线图不在公开数据里，"
            "对这些的任何陈述都是推测，不得以 Tier A 呈现。"
        ),
        skills=("competitive-intelligence", "steam-data-analysis", "using-the-toolkit"),
    ),
    Route(
        role_id="gamedev-store-marketer",
        name="商店页与发行",
        domain="市场",
        owns="商店页转化、愿望单机制、发行节奏",
        patterns=(
            r"商店页|愿望单|心愿单|折扣|打折|发行|上线|首发|预告|截图|胶囊|标签|wishlist|store page|discount|launch|capsule|tag",
        ),
        tiers=("A",),
        commands=("details", "compare", "summary"),
        gap=(
            "愿望单数量、转化漏斗、曝光量只存在于 Steamworks 合作伙伴后台，需要你的账号权限，"
            "公开 API 取不到。工具包能做的是竞品商店页的公开元数据对照。"
        ),
        skills=("store-page-conversion", "using-the-toolkit"),
    ),
    Route(
        role_id="gamedev-community-manager",
        name="社区运营",
        domain="运营",
        owns="社区信号、评论轰炸、危机沟通",
        patterns=(
            r"社区|玩家反馈|差评|好评|舆情|轰炸|口碑|公告|补丁说明|review bomb|community|sentiment|feedback|backlash",
        ),
        tiers=("A", "D"),
        commands=("summary", "themes", "reviews"),
        gap=(
            "主题分诊是关键词匹配，不是语义聚类，只能用来找候选主题再人工核验，"
            "不能单独作为结论上报。论坛与社媒语料尚未接入。"
        ),
        skills=("community-management", "steam-data-analysis", "using-the-toolkit"),
    ),
    Route(
        role_id="gamedev-localization-manager",
        name="本地化",
        domain="工程",
        owns="语种优先级、i18n 审查、本地化 QA",
        patterns=(
            r"本地化|多语言|语种|翻译|汉化|localization|localisation|language|i18n|translat",
        ),
        tiers=("A",),
        commands=("languages", "summary", "details"),
        gap=(
            "语种分布存在循环性：已支持的语种更容易吸引该语种玩家来评论，"
            "所以它衡量的是现有覆盖，不是未开发市场的潜力。不要用它论证"
            "「这个语种没人玩」。"
        ),
        skills=("localization-strategy", "steam-data-analysis", "using-the-toolkit"),
    ),
    Route(
        role_id="gamedev-liveops-analyst",
        name="运营分析",
        domain="运营",
        owns="留存、流失、事件归因、买量经济",
        patterns=(
            r"留存|流失|回流|churn|retention|dau|mau|ltv|arpu|arppu|cpi|买量|投放|付费率|漏斗|归因|cohort",
        ),
        tiers=("A", "B"),
        commands=("ua",),
        gap=(
            "留存、流失、归因需要项目自有遥测（Tier A）或已授权的基准面板，"
            "工具包只能取 Steam 公开数据，无法替代你的埋点。"
            "`ua` 能跑，但它是区间算术——输入是你给的假设，输出的可信度不会高于输入。"
            "可执行的替代动作：用评论语料为流失假设提供定性佐证，再由你方遥测验证。"
        ),
        skills=("liveops-analytics", "using-the-toolkit"),
    ),
    Route(
        role_id="gamedev-game-designer",
        name="策划",
        domain="策划",
        owns="核心循环、经济系统、进程与难度、内容量化",
        patterns=(
            r"策划|玩法|核心循环|数值|经济|系统设计|关卡|难度|进程|好玩|机制|design|loop|economy|balance|progression|mechanic",
        ),
        tiers=("A",),
        commands=(),
        gap=(
            "设计问题多数没有数据集可答——「这个机制好不好玩」由玩测回答，不由基准回答。"
            "本角色采用三层论证（证据 / 先例 / 判断）并逐条标注，"
            "但不会把判断包装成数据结论。可借道市场分析取竞品的时长分布作为先例参考。"
        ),
        skills=("game-design",),
    ),
    Route(
        role_id="gamedev-art-director",
        name="美术方向",
        domain="画风",
        owns="画风分析、色彩与明度结构、参考集",
        patterns=(r"画风|美术|风格|配色|色彩|视觉|概念图|art|style|palette|visual|aesthetic",),
        tiers=("A",),
        commands=(),
        gap=(
            "画风分析中可测量的部分——CIELAB 色域提取、明度结构、CLIP/DINO 邻域——"
            "需要图像输入（截图或概念图），当前 Web 界面尚未接入图像上传通道。"
            "不接图像就只能给主观描述，那不是这个集群该输出的东西。"
        ),
        skills=("art-direction-analysis",),
    ),
    Route(
        role_id="gamedev-compliance-officer",
        name="平台合规",
        domain="工程",
        owns="认证准备、Deck 兼容、年龄分级",
        patterns=(
            r"合规|认证|过审|分级|上架要求|主机|索尼|任天堂|微软|trc|lotcheck|cert|compliance|rating|iarc|esrb|pegi|deck",
        ),
        tiers=("A",),
        commands=("details",),
        gap=(
            "`details` 只能取到发行商自报的平台与手柄支持，可用于 Deck 预检的第一轮筛查。"
            "真正的认证判定（TRC / Lotcheck / Deck Verified，含 30fps@800p 判据）"
            "需要真机测试与平台后台，公开 API 一律取不到。IARC 分级问卷同理。"
        ),
        skills=("platform-compliance", "using-the-toolkit"),
    ),
    Route(
        role_id="gamedev-performance-engineer",
        name="性能预算",
        domain="工程",
        owns="目标配置、帧预算、回归追踪",
        patterns=(
            r"性能|帧率|帧数|卡顿|优化|配置要求|显存|fps|frame|performance|optimi[sz]|vram|hardware|spec",
        ),
        tiers=("A",),
        commands=(),
        gap=(
            "工具包尚未接入 Steam 硬件调查抓取，因此无法给出目标配置的分布依据。"
            "帧预算本身必须在你自己的构建上实测——任何来自外部数据的帧率数字"
            "都不是你项目的帧率。"
        ),
        skills=("performance-budgeting", "platform-compliance"),
    ),
    Route(
        role_id="gamedev-qa-lead",
        name="QA 与自动化",
        domain="工程",
        owns="测试策略、复现流程、崩溃分诊",
        patterns=(r"测试|qa|bug|缺陷|崩溃|复现|自动化|回归|crash|test|repro|triage|flaky",),
        tiers=("A",),
        commands=(),
        gap=(
            "缺陷分诊需要项目自有崩溃遥测与构建产物。"
            "可借道社区运营用 `themes` 从公开评论中提取玩家描述的崩溃线索，"
            "作为遥测的交叉验证，但那是玩家转述，不能替代堆栈。"
        ),
        skills=("qa-automation", "performance-budgeting"),
    ),
)

ROUTE_BY_ID = {r.role_id: r for r in ROUTES}


def verify_commands_exist() -> list[str]:
    """Every command named by a route must be a real, implemented command.

    Returns the list of problems, empty when sound. The test suite asserts it
    is empty; this is what makes `executable` trustworthy rather than decorative.
    """
    problems = []
    for r in ROUTES:
        for c in r.commands:
            if c not in COMMANDS:
                problems.append(f"{r.role_id} names unknown command {c!r}")
    return problems


@dataclass
class Candidate:
    route: Route
    score: int
    matched: list[str] = field(default_factory=list)


def route_question(question: str, limit: int = 3) -> list[Candidate]:
    """Score every role against the question; return the best few.

    Deliberately returns a list. A question matching two roles is ambiguous,
    and the honest presentation of ambiguity is showing both.
    """
    q = (question or "").strip()
    out: list[Candidate] = []
    if not q:
        return out

    for route in ROUTES:
        hits: list[str] = []
        seen = set()
        for pat in route.patterns:
            for m in re.finditer(pat, q, re.I):
                token = m.group(0).strip()
                if token and token.lower() not in seen:
                    seen.add(token.lower())
                    hits.append(token)
        if hits:
            out.append(Candidate(route=route, score=len(hits), matched=hits))

    out.sort(key=lambda c: (-c.score, c.route.role_id))
    return out[:limit]


def command_spec(name: str) -> dict[str, Any]:
    c = COMMANDS[name]
    return {
        "name": c.name,
        "label": c.label,
        "returns": c.returns,
        "params": [
            {
                "key": p.key,
                "label": p.label,
                "kind": p.kind,
                "required": p.required,
                "default": p.default,
                "choices": list(p.choices),
                "help": p.help,
            }
            for p in c.params
        ],
    }


def route_dict(r: Route) -> dict[str, Any]:
    return {
        "role_id": r.role_id,
        "name": r.name,
        "domain": r.domain,
        "owns": r.owns,
        "tiers": list(r.tiers),
        "executable": r.executable,
        "gap": r.gap,
        "skills": list(r.skills),
        "commands": [command_spec(c) for c in r.commands],
    }


def routing_table() -> list[dict[str, Any]]:
    """The full table, for the UI to render as reference."""
    return [route_dict(r) for r in ROUTES]
