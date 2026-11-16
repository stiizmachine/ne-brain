#!/usr/bin/env bash
# Installs 4 Claude Code skills into ~/.claude/skills (Mac / Linux).
# Safe to run again: it updates folders that already exist.
set -u
SKILLS="$HOME/.claude/skills"
mkdir -p "$SKILLS"

need() { command -v "$1" >/dev/null 2>&1; }
need git || { echo "Git is missing. Install it (Mac: xcode-select --install) and run this again."; exit 1; }

get() { # repo folder
  if [ -d "$SKILLS/$2/.git" ]; then echo "Updating $2"; git -C "$SKILLS/$2" pull -q --ff-only
  else echo "Installing $2"; git clone -q --depth 1 "https://github.com/$1.git" "$SKILLS/$2"; fi
}
get bangtutorial/bang-motion        bang-motion
get Alisa0808/vox-director          vox-director
get alchaincyf/huashu-art-motion    huashu-art-motion
get cloveric/claude-drawing-skill   claude-drawing

echo; echo "Python packages (Claude Drawing, Vox Director captions)"
if need python3; then python3 -m pip install --user -q -r "$SKILLS/claude-drawing/requirements.txt" || echo "  pip failed - run: python3 -m pip install numpy pillow"
else echo "  Python 3 missing - install from python.org, then: python3 -m pip install numpy pillow"; fi

echo; echo "ffmpeg (video export for Bang Motion, Vox Director, Huashu)"
need ffmpeg && echo "  ok" || echo "  missing - Mac: brew install ffmpeg"

echo; echo "uv + Chromium (Huashu Art Motion renderer)"
if need uv; then uv run --with playwright playwright install chromium
else echo "  uv missing - install: curl -LsSf https://astral.sh/uv/install.sh | sh  then run this script again"; fi

echo; echo "Done. Skills are in $SKILLS"
echo "Vox Director also needs an Atlas Cloud API key: add  export ATLASCLOUD_API_KEY=\"sk-...\"  to ~/.zshrc"
echo "Restart your Claude office / Claude Code so it loads the new skills."
