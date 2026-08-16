#!/usr/bin/env python3
"""Structural validation for the generated game-development agent presets.

This checks the properties that fail late and expensively if they are wrong:

  1. Both YAML files parse. A composition that does not parse fails at mount.
  2. `!!js` expressions are recognised, not silently swallowed. The host
     evaluates them; here they are captured as opaque nodes so the surrounding
     structure can still be validated.
  3. Every service-publishing row sits inside a group carrying an `isolate`
     realm. This is the rule `dsh-agent-presets` rejects at mount: without a
     realm the row publishes process-globally and the second session mounting
     the preset collides with the first.
  4. Row ids are unique within a composition and every row names a plugin.
  5. The preset directory name matches the id regex `[a-z0-9][a-z0-9-]*`.
  6. `preset.yml` carries name/description/order, and orders are unique across
     the cluster so the roster ordering is deterministic.
  7. Every skill the composition claims to carry is actually present in the
     preset's own `skills/` directory with a parseable SKILL.md whose
     frontmatter has a kebab-case `name` matching its directory, and a
     `description`.

Run:  python3 gamedev-agents/scripts/validate-presets.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PRESETS = ROOT / "presets"

PRESET_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

# Rows that publish a service and therefore require an enclosing isolate realm.
# Taken from the shipped `code` preset, which places exactly these inside
# realms and leaves every other row at top level.
SERVICE_ROWS = {
    "@deepseek-ai/dsh-plan-mode": "planMode",
    "@deepseek-ai/dsh-compaction-basic": "compaction",
    "@deepseek-ai/dsh-compaction-tool-result-pruner": "toolResultPruner",
    "@deepseek-ai/dsh-workflow-worker-thread": "workflowEngine",
}


class JsExpr:
    """Opaque stand-in for a `!!js` node so surrounding structure still parses."""

    def __init__(self, source: str) -> None:
        self.source = source

    def __repr__(self) -> str:  # pragma: no cover - diagnostics only
        return f"JsExpr({self.source!r})"


class PresetLoader(yaml.SafeLoader):
    pass


def _construct_js(loader: yaml.Loader, node: yaml.Node) -> JsExpr:
    return JsExpr(str(node.value))


PresetLoader.add_constructor("tag:yaml.org,2002:js", _construct_js)
PresetLoader.add_constructor("!js", _construct_js)


def walk_rows(rows, realms: frozenset[str], path: str, errors: list[str], seen_ids: set[str]):
    if not isinstance(rows, list):
        errors.append(f"{path}: expected a list of rows, got {type(rows).__name__}")
        return

    for i, row in enumerate(rows):
        here = f"{path}[{i}]"
        if not isinstance(row, dict):
            errors.append(f"{here}: row is not a mapping")
            continue

        rid = row.get("id")
        name = row.get("name")
        if not rid:
            errors.append(f"{here}: row has no `id`")
        if not name:
            errors.append(f"{here}: row has no `name`")
            continue

        if rid:
            key = f"{path}/{rid}"
            if key in seen_ids:
                errors.append(f"{here}: duplicate row id `{rid}` at this level")
            seen_ids.add(key)

        if row.get("group"):
            iso = row.get("isolate") or {}
            if not isinstance(iso, dict):
                errors.append(f"{here}: `isolate` must be a mapping")
                iso = {}
            child_realms = realms | frozenset(iso.keys())
            walk_rows(row.get("config") or [], child_realms, f"{here}({rid})", errors, set())
            continue

        needed = SERVICE_ROWS.get(name)
        if needed and needed not in realms:
            errors.append(
                f"{here}: `{name}` publishes the `{needed}` service but sits outside any "
                f"group carrying an `isolate: {{{needed}: ...}}` realm — this is rejected at mount"
            )


def validate_preset(d: Path) -> list[str]:
    errors: list[str] = []
    pid = d.name

    if not PRESET_ID_RE.match(pid):
        errors.append(f"{pid}: directory name does not match {PRESET_ID_RE.pattern}")

    comp_path = d / "agent.cordis.yml"
    meta_path = d / "preset.yml"

    if not comp_path.is_file():
        return errors + [f"{pid}: missing agent.cordis.yml"]
    if not meta_path.is_file():
        errors.append(f"{pid}: missing preset.yml")

    try:
        rows = yaml.load(comp_path.read_text(encoding="utf-8"), Loader=PresetLoader)
    except yaml.YAMLError as exc:
        return errors + [f"{pid}/agent.cordis.yml: YAML parse failure: {exc}"]

    walk_rows(rows, frozenset(), pid, errors, set())

    # The composition must actually point skill discovery at its own skills dir.
    sk_rows = [r for r in rows if isinstance(r, dict) and r.get("id") == "skill-filesystem"]
    if not sk_rows:
        errors.append(f"{pid}: no `skill-filesystem` row — the preset's skills would never be discovered")
    else:
        cfg = sk_rows[0].get("config") or {}
        dirs = cfg.get("customSkillDirs") or []
        if not any(isinstance(x, JsExpr) and "skills/" in x.source for x in dirs):
            errors.append(f"{pid}: `skill-filesystem.customSkillDirs` does not resolve the preset's own skills/")
    if not any(isinstance(r, dict) and r.get("id") == "tool-skill" for r in rows):
        errors.append(f"{pid}: no `tool-skill` row — discovered skills would have no loader")

    # preset.yml
    if meta_path.is_file():
        try:
            meta = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            meta = {}
            errors.append(f"{pid}/preset.yml: YAML parse failure: {exc}")
        for field in ("name", "description", "order"):
            if field not in meta:
                errors.append(f"{pid}/preset.yml: missing `{field}`")
        if "id" in meta:
            errors.append(f"{pid}/preset.yml: must not carry `id` — it comes from the directory name")

    # Skills declared in the header comment must exist and be well formed.
    declared = re.findall(r"^#   - (\S+)$", comp_path.read_text(encoding="utf-8"), re.M)
    skills_dir = d / "skills"
    for s in declared:
        sk = skills_dir / s / "SKILL.md"
        if not sk.is_file():
            errors.append(f"{pid}: declares skill `{s}` but {sk.relative_to(ROOT)} is missing")
            continue
        text = sk.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if not m:
            errors.append(f"{pid}/skills/{s}: SKILL.md has no YAML frontmatter")
            continue
        try:
            fm = yaml.safe_load(m.group(1)) or {}
        except yaml.YAMLError as exc:
            errors.append(f"{pid}/skills/{s}: frontmatter parse failure: {exc}")
            continue
        nm = fm.get("name")
        if not nm:
            errors.append(f"{pid}/skills/{s}: frontmatter has no `name`")
        else:
            if not KEBAB_RE.match(str(nm)):
                errors.append(f"{pid}/skills/{s}: frontmatter name `{nm}` is not kebab-case")
            if str(nm) != s:
                errors.append(f"{pid}/skills/{s}: frontmatter name `{nm}` does not match its directory")
        if not fm.get("description"):
            errors.append(f"{pid}/skills/{s}: frontmatter has no `description`")

    return errors


def check_readme(dirs: list[Path]) -> list[str]:
    """Cross-check the README's skill->role table against what the presets actually carry.

    The table is hand-written prose about a generated artifact, which is exactly
    the kind of documentation that silently goes stale. Deriving the truth from
    the presets on disk and diffing costs nothing and makes the README a
    checked claim rather than a hopeful one.
    """
    readme = ROOT / "README.md"
    if not readme.is_file():
        return ["README.md is missing"]

    actual: dict[str, set[str]] = {}
    for d in dirs:
        comp = (d / "agent.cordis.yml").read_text(encoding="utf-8")
        for s in re.findall(r"^#   - (\S+)$", comp, re.M):
            actual.setdefault(s, set()).add(d.name.removeprefix("gamedev-"))

    errors: list[str] = []
    text = readme.read_text(encoding="utf-8")

    # Scope to the skill table only. The roles table above it has the same row
    # shape, and matching both makes every role id look like an unknown skill.
    section = text.split("## Roles → skills → data sources", 1)
    if len(section) != 2:
        return ["README: cannot find the `Roles → skills → data sources` section"]
    body = section[1].split("\n---", 1)[0]
    rows = re.findall(r"^\| `([a-z0-9-]+)` \| ([^|]+?) \|", body, re.M)
    documented = {name for name, _ in rows}

    for skill, roles in actual.items():
        if skill not in documented:
            errors.append(f"README: skill `{skill}` is carried by a preset but has no table row")

    total = len(dirs)
    for name, claim in rows:
        if name not in actual:
            errors.append(f"README: table row `{name}` names a skill no preset carries")
            continue
        claim = claim.strip().replace("**", "")
        if claim.lower() == f"all {total}":
            if len(actual[name]) != total:
                errors.append(
                    f"README: `{name}` is documented as all {total} but is carried by "
                    f"{len(actual[name])} ({', '.join(sorted(actual[name]))})"
                )
            continue
        claimed = {c.strip() for c in claim.split(",") if c.strip()}
        # The table abbreviates role ids; match on prefix against the real ids.
        resolved = set()
        for c in claimed:
            hits = {r for r in actual[name] if r == c or r.startswith(c + "-")}
            if not hits:
                errors.append(f"README: `{name}` claims role `{c}`, which does not carry it")
            resolved |= hits
        for missing in sorted(actual[name] - resolved):
            errors.append(f"README: `{name}` is carried by `{missing}` but the table omits it")

    return errors


def main() -> int:
    if not PRESETS.is_dir():
        print("no presets/ directory — run generate-presets.mjs first", file=sys.stderr)
        return 1

    dirs = sorted(p for p in PRESETS.iterdir() if p.is_dir())
    if not dirs:
        print("presets/ is empty", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    orders: dict[int, str] = {}

    for d in dirs:
        errs = validate_preset(d)
        all_errors.extend(errs)
        meta_path = d / "preset.yml"
        if meta_path.is_file():
            try:
                meta = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
            except yaml.YAMLError:
                meta = {}
            o = meta.get("order")
            if isinstance(o, int):
                if o in orders:
                    all_errors.append(f"duplicate order {o}: {orders[o]} and {d.name}")
                orders[o] = d.name
        status = "FAIL" if errs else "ok"
        print(f"  {d.name:<30} {status}")

    all_errors.extend(check_readme(dirs))

    if all_errors:
        print("\nvalidate-presets: FAILED", file=sys.stderr)
        for e in all_errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(f"\nvalidate-presets: {len(dirs)} presets OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
