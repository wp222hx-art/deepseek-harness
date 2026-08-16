#!/usr/bin/env node
// Generates one mountable agent preset per role in `roles.mjs`.
//
// Why a generator rather than twelve hand-written files: the twelve compositions
// are structurally identical and differ only in persona, skills, and a few
// capability flags. Hand-maintaining them guarantees drift, and the rule that
// most easily drifts is also the one that fails hardest — a service row outside
// an `isolate` realm publishes process-globally and the second session mounting
// the preset collides with the first. Encoding the realm structure once means it
// is either right everywhere or wrong everywhere, and wrong everywhere is caught
// by the first mount.
//
//   node gamedev-agents/scripts/generate-presets.mjs
//
// Output: gamedev-agents/presets/<role-id>/{agent.cordis.yml,preset.yml,skills/}

import { cp, mkdir, readdir, rm, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { ROLES, UNIVERSAL_SKILLS } from './roles.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const rootDir = join(here, '..');
const skillsDir = join(rootDir, 'skills');
const presetsDir = join(rootDir, 'presets');

const PRESET_ID_RE = /^[a-z0-9][a-z0-9-]*$/;

/** Indent a block of text by `n` spaces, leaving blank lines empty. */
function indent(text, n) {
  const pad = ' '.repeat(n);
  return text
    .split('\n')
    .map((line) => (line.length === 0 ? '' : pad + line))
    .join('\n');
}

/** Resolve a role's full skill list: domain skills first, universals appended, deduped. */
function skillsFor(role) {
  return [...new Set([...role.skills, ...UNIVERSAL_SKILLS])];
}

function composition(role) {
  const skills = skillsFor(role);

  const head = `# Agent preset: ${role.id} — ${role.name}
#
# ${role.summary}
#
# This is an AGENT-PLANE composition: it is mounted under one agent's scope, so
# every tool and prompt section below belongs to that session alone. The host
# composition keeps what a preset must not own — the registries themselves, the
# sandbox and approval stack, persistence, and the model route.
#
# A service row here MUST sit inside a group carrying an \`isolate\` realm.
# Without one it publishes into the root realm, where it is process-global
# rather than per-session, and the second session mounting this preset collides
# with the first; \`dsh-agent-presets\` rejects that at mount.
#
# GENERATED FILE — edit gamedev-agents/scripts/roles.mjs and re-run
# \`node gamedev-agents/scripts/generate-presets.mjs\`. Hand edits are overwritten.

# ── identity ────────────────────────────────────────────────────────────────

- id: persona
  name: '@deepseek-ai/dsh-persona'
  config:
    text: |-
${indent(role.persona, 6)}

- id: agent-instructions
  name: '@deepseek-ai/dsh-agent-instructions'
  config:
    maxBytes: 65536

# ── shell ───────────────────────────────────────────────────────────────────

# Both shell tools consume the host registry; their executors are host-plane.
- id: tool-bash
  name: '@deepseek-ai/dsh-tool-bash'
  disabled: !!js process.platform === 'win32'

- id: tool-pwsh
  name: '@deepseek-ai/dsh-tool-pwsh'
  disabled: !!js process.platform !== 'win32'

# ── filesystem ──────────────────────────────────────────────────────────────

# These register into the host \`tools\` registry and provide nothing, so they
# need no realm. The \`fs\` service and its policy stay in the host.
- id: tool-fs
  name: '@deepseek-ai/dsh-tool-fs'

- id: tool-fs-search
  name: '@deepseek-ai/dsh-tool-fs-search'

- id: tool-jobs
  name: '@deepseek-ai/dsh-tool-jobs'

# ── skills ──────────────────────────────────────────────────────────────────

# The skill registry lives in the host composition and is layered per scope, so
# these rows register into THIS preset's layer and need no realm.
#
# \`customSkillDirs\` points at the \`skills/\` directory beside this file. A
# relative path in a preset resolves from the preset's own directory, which is
# what lets a role's skills travel with it: copy the preset directory anywhere
# and its evidence rules come along. \`includeDefaultRoots\` stays true so a
# project's own \`.dsh/skills\` and the user's roots still merge in.
#
# Skills carried by this role:
${skills.map((s) => `#   - ${s}`).join('\n')}
- id: skill-filesystem
  name: '@deepseek-ai/dsh-skill-filesystem'
  config:
    customSkillDirs:
      - !!js "process.getBuiltinModule('node:url').fileURLToPath(new URL('skills/', baseUrl))"

- id: tool-skill
  name: '@deepseek-ai/dsh-tool-skill'

- id: tool-goal
  name: '@deepseek-ai/dsh-tool-goal'
`;

  const planning = role.planning
    ? `
# ── plan mode ───────────────────────────────────────────────────────────────

# Plan state is per-agent by nature, so an entry-local realm is the correct
# lifetime here rather than a workaround. Roles that produce multi-step
# recommendations get plan mode so the plan is reviewed before it is executed.
- id: planning
  name: cordis:group
  group: true
  isolate:
    planMode: true
  config:
    - id: plan-mode
      name: '@deepseek-ai/dsh-plan-mode'
`
    : '';

  const compaction = `
# ── compaction ──────────────────────────────────────────────────────────────

# \`compaction-basic\` resolves \`toolResultPrune\` through \`ctx.get\`, so the pruner
# shares this realm rather than sitting outside it. \`tokenMeter\` is deliberately
# not here: it stays host-plane and these rows resolve that one instance.
#
# The prune threshold is raised above the shipped default because this cluster's
# tool results are large evidence payloads — review corpora, hardware tables,
# comparable-set dumps — and pruning the middle out of one silently removes the
# provenance fields that the evidence rules require.
- id: compaction
  name: cordis:group
  group: true
  isolate:
    compaction: true
    toolResultPruner: true
  config:
    - id: compaction-basic
      name: '@deepseek-ai/dsh-compaction-basic'

    - id: command-compact
      name: '@deepseek-ai/dsh-command-compact'

    - id: tool-result-pruner
      name: '@deepseek-ai/dsh-compaction-tool-result-pruner'
      config:
        thresholdChars: 24576
        headChars: 12288
        tailChars: 4096
`;

  const delegation = role.delegation
    ? `
# ── delegation ──────────────────────────────────────────────────────────────

# The \`subagents\` registry and its spawn/fork backends are host-plane singletons;
# this preset contributes only the delegation TOOLS, which resolve that registry.
# \`workflows\` is different — nothing outside an agent reads it — so every row
# reaching it shares one entry-local realm here.
#
# Only the orchestrator carries these. A specialist role that could spawn
# subagents would route around the orchestrator, and the evidence handoff
# contract is enforced at the orchestrator; bypassing it is exactly the failure
# the contract exists to prevent.
- id: delegation
  name: cordis:group
  group: true
  isolate:
    workflowEngine: true
  config:
    - id: tool-subagent-control
      name: '@deepseek-ai/dsh-tool-subagent-control'

    - id: tool-subagent-list-agents
      name: '@deepseek-ai/dsh-tool-subagent-control/list-agents'

    - id: tool-subagent
      name: '@deepseek-ai/dsh-tool-subagent'
      config:
        provider: spawn
        toolName: subagent
        backgroundMode: continuable

    - id: workflow-worker-thread
      name: '@deepseek-ai/dsh-workflow-worker-thread'
      config:
        provider: spawn

    - id: tool-workflow
      name: '@deepseek-ai/dsh-tool-workflow'
`
    : '';

  // Every role searches. `fetch` is enabled for roles whose evidence lives at a
  // specific URL that must be re-read rather than recalled — a Steamworks doc,
  // an XR list, a hardware survey. Roles working from data already in the
  // workspace do not get it, because a fetch they cannot cite is a liability.
  const tail = `
# ── remaining model-facing rows ─────────────────────────────────────────────

- id: tool-ask-user
  name: '@deepseek-ai/dsh-tool-ask-user'

- id: tool-todo
  name: '@deepseek-ai/dsh-tool-todo'
  config:
    allowParallelInProgress: true

# The \`web\` service and its search provider stay host-plane; only the
# model-facing tool is per-session. \`searchTimeoutMs\` is raised because source
# verification in this cluster is a real research step, not a lookup.
- id: tool-web
  name: '@deepseek-ai/dsh-tool-web'
  config:
    search: true
    fetch: ${role.webFetch ? 'true' : 'false'}
    searchTimeoutMs: 60000
`;

  return head + planning + compaction + delegation + tail;
}

function presetYaml(role) {
  return `name: ${role.name}\ndescription: ${role.description}\norder: ${role.order}\n`;
}

async function main() {
  const available = new Set(
    (await readdir(skillsDir, { withFileTypes: true }))
      .filter((e) => e.isDirectory())
      .map((e) => e.name),
  );

  const errors = [];
  const seen = new Set();

  for (const role of ROLES) {
    if (!PRESET_ID_RE.test(role.id)) {
      errors.push(`preset id "${role.id}" does not match ${PRESET_ID_RE}`);
    }
    if (seen.has(role.id)) errors.push(`duplicate preset id "${role.id}"`);
    seen.add(role.id);
    for (const skill of skillsFor(role)) {
      if (!available.has(skill)) {
        errors.push(`role "${role.id}" names missing skill "${skill}"`);
      }
    }
  }

  const orders = ROLES.map((r) => r.order);
  if (new Set(orders).size !== orders.length) errors.push('duplicate `order` values across roles');

  if (errors.length > 0) {
    console.error('generate-presets: refusing to write\n' + errors.map((e) => `  - ${e}`).join('\n'));
    process.exitCode = 1;
    return;
  }

  await rm(presetsDir, { recursive: true, force: true });

  for (const role of ROLES) {
    const dir = join(presetsDir, role.id);
    await mkdir(join(dir, 'skills'), { recursive: true });
    await writeFile(join(dir, 'agent.cordis.yml'), composition(role), 'utf8');
    await writeFile(join(dir, 'preset.yml'), presetYaml(role), 'utf8');
    for (const skill of skillsFor(role)) {
      await cp(join(skillsDir, skill), join(dir, 'skills', skill), { recursive: true });
    }
    console.log(`  ${role.id.padEnd(30)} ${skillsFor(role).length} skills`);
  }

  const unused = [...available].filter((s) => !ROLES.some((r) => skillsFor(r).includes(s)));
  if (unused.length > 0) console.warn(`\nwarning: skills carried by no role: ${unused.join(', ')}`);

  console.log(`\ngenerate-presets: wrote ${ROLES.length} presets to gamedev-agents/presets/`);
}

await main();
