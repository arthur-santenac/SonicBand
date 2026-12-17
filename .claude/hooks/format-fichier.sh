#!/usr/bin/env bash
# Hook PostToolUse : formate et lint le fichier que Claude vient de modifier.
# Code 2 = erreurs renvoyées à Claude pour qu'il les corrige.

ROOT="${CLAUDE_PROJECT_DIR:-$(pwd)}"
FRONT="$ROOT/frontend"

FILE=$(python3 -c 'import sys, json; print(json.load(sys.stdin).get("tool_input", {}).get("file_path", ""))' 2>/dev/null)
if [ -z "$FILE" ] || [ ! -f "$FILE" ]; then
  exit 0
fi

ruff_cmd() {
  if command -v ruff >/dev/null 2>&1; then ruff "$@"
  else python3 -m ruff "$@"; fi
}

case "$FILE" in
  *.py)
    ruff_cmd format --quiet "$FILE" 2>/dev/null || { echo "Ruff introuvable : pipx install ruff" >&2; exit 0; }
    if ! OUT=$(ruff_cmd check --fix "$FILE" 2>&1); then
      echo "Erreurs Ruff dans $FILE, corrige-les :" >&2
      echo "$OUT" >&2
      python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/journal.py" hook "blocage, erreurs Ruff dans ${FILE#"$ROOT"/}"
      exit 2
    fi
    ;;
  "$FRONT"/*.vue|"$FRONT"/*.js|"$FRONT"/*.ts|"$FRONT"/*.css|"$FRONT"/*.json|"$FRONT"/*.html)
    cd "$FRONT" || exit 0
    [ -d node_modules ] || exit 0
    npx --no-install prettier --write --log-level warn "$FILE" >/dev/null 2>&1
    case "$FILE" in
      *.vue|*.js|*.ts)
        if ! OUT=$(npx --no-install eslint --fix "$FILE" 2>&1); then
          echo "Erreurs ESLint dans $FILE, corrige-les :" >&2
          echo "$OUT" >&2
          python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/journal.py" hook "blocage, erreurs ESLint dans ${FILE#"$ROOT"/}"
          exit 2
        fi
        ;;
    esac
    ;;
esac
exit 0
