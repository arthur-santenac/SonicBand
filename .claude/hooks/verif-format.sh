#!/usr/bin/env bash
# Hook Stop : avant que Claude rende la main, vérifie que TOUT le projet est bien formaté et linté.
# Code 2 = Claude doit corriger avant de s'arrêter.

INPUT=$(cat)
# Évite une boucle infinie si Claude a déjà été relancé par ce hook.
ACTIVE=$(printf '%s' "$INPUT" | python3 -c 'import sys, json; print(json.load(sys.stdin).get("stop_hook_active", False))' 2>/dev/null)
[ "$ACTIVE" = "True" ] && exit 0

ROOT="${CLAUDE_PROJECT_DIR:-$(pwd)}"
FRONT="$ROOT/frontend"
ERREURS=""

ruff_cmd() {
  if command -v ruff >/dev/null 2>&1; then ruff "$@"
  else python3 -m ruff "$@"; fi
}

if [ -d "$ROOT/backend" ] && ruff_cmd --version >/dev/null 2>&1; then
  OUT=$(ruff_cmd format --check "$ROOT/backend" 2>&1) || ERREURS+=$'\n[Ruff format] fichiers non formatés :\n'"$OUT"
  OUT=$(ruff_cmd check "$ROOT/backend" 2>&1) || ERREURS+=$'\n[Ruff lint]\n'"$OUT"
fi

if [ -d "$FRONT/node_modules" ]; then
  cd "$FRONT" || exit 0
  OUT=$(npx --no-install prettier --check "src/**/*.{vue,js,ts,css}" 2>&1) || ERREURS+=$'\n[Prettier] fichiers non formatés :\n'"$OUT"
  OUT=$(npx --no-install eslint src 2>&1) || ERREURS+=$'\n[ESLint]\n'"$OUT"
fi

if [ -n "$ERREURS" ]; then
  echo "Le projet n'est pas propre, corrige avant de terminer :$ERREURS" >&2
  python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/journal.py" hook "vérification finale en échec, Claude doit corriger le formatage ou le lint"
  exit 2
fi
python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/journal.py" hook "vérification finale réussie (formatage et lint)"
exit 0
