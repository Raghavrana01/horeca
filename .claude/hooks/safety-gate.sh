#!/bin/bash
# Blocks genuinely destructive commands before Claude Code runs them.
# Exit 2 = blocked (Claude sees the reason). Exit 0 = allowed.

COMMAND=$(jq -r '.tool_input.command // empty')

if [ -z "$COMMAND" ]; then
  exit 0
fi

# Patterns worth a hard stop rather than a "please ask first" instruction.
# Add to this list as you hit new cases — don't try to be exhaustive on day one.
PATTERNS=(
  'rm -rf'
  'rm -r -f'
  'git push .*--force'
  'git push .*-f( |$)'
  'DROP TABLE'
  'DROP DATABASE'
  'DROP SCHEMA'
  'TRUNCATE'
  'supabase db reset'
  'DELETE FROM'
)

for pattern in "${PATTERNS[@]}"; do
  if echo "$COMMAND" | grep -qiE "$pattern"; then
    jq -n --arg reason "Blocked by safety-gate hook: command matches destructive pattern '$pattern'. Re-run manually yourself if this is intentional." \
      '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $reason}}'
    exit 2
  fi
done

exit 0
