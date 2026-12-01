#!/usr/bin/env bash
# Install the Video Studio skills for Claude Code (macOS / Linux / Windows Git Bash).
#   bash install.sh                 link every skill into ~/.claude/skills and set VIDEO_STUDIO_SKILLS
#   bash install.sh --project DIR   link them into DIR/.claude/skills instead (one project only)
#   bash install.sh --deps          also install faster-whisper + npm packages (paper-reel, bang exporter) + check node/ffmpeg/python
#   bash install.sh --uninstall     remove the links this script made
# (Plugin route instead: /plugin marketplace add mujtaba-kazmi2006/video-studio-skills ; /plugin install video-studio-skills)
set -euo pipefail
REPO="$(cd "$(dirname "$0")" && pwd -P)"
DEST="$HOME/.claude/skills"; DEPS=0; UNINSTALL=0
while [ $# -gt 0 ]; do
  case "$1" in
    --project) DEST="$(cd "$2" && pwd -P)/.claude/skills"; shift ;;
    --deps) DEPS=1 ;;
    --uninstall) UNINSTALL=1 ;;
    *) sed -n '2,8p' "$0"; exit 1 ;;
  esac; shift
done
WIN=0; case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) WIN=1 ;; esac
winpath() { if [ $WIN = 1 ]; then cygpath -w "$1"; else echo "$1"; fi; }
mkdir -p "$DEST"

link() {   # link <src dir> <dst>: a junction on Windows (git-bash ln -s would copy), a symlink elsewhere
  if [ $WIN = 1 ]; then MSYS_NO_PATHCONV=1 cmd /c mklink /J "$(winpath "$2")" "$(winpath "$1")" >/dev/null; else ln -s "$1" "$2"; fi
}
ours() { [ -e "$1" ] && [ "$(cd "$1" && pwd -P)" = "$(cd "$2" && pwd -P)" ]; }

for s in "$REPO"/skills/*/; do
  s="${s%/}"; n="$(basename "$s")"; d="$DEST/$n"
  if [ $UNINSTALL = 1 ]; then
    if ours "$d" "$s"; then if [ $WIN = 1 ]; then MSYS_NO_PATHCONV=1 cmd /c rmdir "$(winpath "$d")"; else rm "$d"; fi; echo "- removed $n"; fi
    continue
  fi
  if ours "$d" "$s"; then echo "= $n (already linked)"
  elif [ -e "$d" ]; then echo "! $n: $d already exists (another copy) — left alone. Remove it to use this repo's version."
  else link "$s" "$d"; echo "+ $n -> $d"; fi
done
[ $UNINSTALL = 1 ] && exit 0

# VIDEO_STUDIO_SKILLS in ~/.claude/settings.json (the skills find shared/, tools/, vendor/ through it)
PY="$(command -v python3 || command -v python || true)"
if [ -n "$PY" ]; then
  "$PY" - "$(winpath "$HOME/.claude/settings.json")" "$(winpath "$REPO")" <<'PYEOF'
import json, os, sys
p, repo = sys.argv[1], sys.argv[2]
d = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
d.setdefault("env", {})["VIDEO_STUDIO_SKILLS"] = repo.replace("\\", "/")
json.dump(d, open(p, "w", encoding="utf-8"), indent=2)
print(f"set env VIDEO_STUDIO_SKILLS={d['env']['VIDEO_STUDIO_SKILLS']} in {p}")
PYEOF
else
  echo "! no python found: add  \"env\": {\"VIDEO_STUDIO_SKILLS\": \"$REPO\"}  to ~/.claude/settings.json yourself"
fi

[ -f "$REPO/.env" ] || { cp "$REPO/.env.example" "$REPO/.env"; echo "created $REPO/.env — put GEMINI_API_KEY in it for AI voiceovers (free: https://aistudio.google.com/apikey)"; }
[ -d "$REPO/brand" ] || { cp -r "$REPO/brand.example" "$REPO/brand"; echo "created $REPO/brand/ — fill in brand.md (or ask Claude to set it up); it is yours, git pull never touches it"; }

if [ $DEPS = 1 ]; then
  echo "--- checks"
  node -v 2>/dev/null | awk -F. '{v=substr($1,2); print "node " $0 (v>=22?"":"  (need 22+)")}' || echo "! node missing (need 22+)"
  ffmpeg -version 2>/dev/null | head -1 || echo "! ffmpeg missing"
  [ -n "$PY" ] && "$PY" --version || echo "! python missing (need 3.10+)"
  echo "--- npm packages"
  (cd "$REPO/skills/paper-reel" && npm install --no-audit --no-fund --loglevel=error)
  (cd "$REPO/tools/bang" && PUPPETEER_SKIP_DOWNLOAD=1 npm install --no-audit --no-fund --loglevel=error)
  echo "paper-reel needs a browser: 'npx playwright install chromium' in skills/paper-reel, or use the installed Edge via"
  echo "  NODE_OPTIONS='--require \"$REPO/tools/paper-reel-edge.cjs\"'"
  if [ -n "$PY" ]; then
    "$PY" -c "import faster_whisper" 2>/dev/null && echo "faster-whisper: ok" || { echo "--- pip install faster-whisper"; "$PY" -m pip install --quiet faster-whisper && echo "faster-whisper: installed"; }
    "$PY" "$REPO/skills/shorts-editor/scripts/edit.py" check || true
  fi
fi
echo "done. Start a new Claude Code session, then e.g.: \"edit all the shorts in <folder>\" or \"make a 30 s explainer about ...\""
