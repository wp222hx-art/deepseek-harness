#!/usr/bin/env bash
# Full check for the game-development agent cluster.
#
#   ./gamedev-agents/scripts/check.sh          # offline checks only (fast)
#   ./gamedev-agents/scripts/check.sh --live   # also hit the real Steam API (slow)
#
# The live tests are opt-in because they are rate-limited by design (1.5s
# between requests) and because a check suite that silently depends on someone
# else's uptime is a check suite that fails for the wrong reasons.

set -uo pipefail
cd "$(dirname "$0")/.."

fail=0
step() { printf '\n\033[1m== %s\033[0m\n' "$1"; }
check() { if "$@"; then :; else fail=1; printf '\033[31mFAILED: %s\033[0m\n' "$*"; fi; }

step "Regenerating presets from the role manifest"
check node scripts/generate-presets.mjs

step "Validating preset structure (isolate realms, ids, skill frontmatter, README)"
check python3 scripts/validate-presets.py

step "Toolkit unit tests (evidence guardrails)"
check python3 toolkit/tests/test_evidence.py

step "Routing tests (dispatch table, derived executability)"
check python3 toolkit/tests/test_routing.py

step "Console starts and self-checks"
check python3 scripts/check-server.py

if [ "${1:-}" = "--live" ]; then
  step "Live Steam integration tests (network, rate-limited)"
  check python3 toolkit/tests/test_live_steam.py
else
  printf '\n(skipping live Steam tests — pass --live to include them)\n'
fi

step "Confirming the working tree matches the generator"
if git diff --quiet -- presets/; then
  echo "presets/ is in sync with scripts/roles.mjs"
else
  echo "presets/ differs from generator output — commit the regenerated files"
  git diff --stat -- presets/ | tail -3
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  printf '\n\033[32mAll checks passed.\033[0m\n'
else
  printf '\n\033[31mChecks failed.\033[0m\n'
fi
exit "$fail"
