#!/usr/bin/env bash
# Render a bang-motion project:  bash <repo>/tools/bang/render.sh <project>
#   voice (voice/script.json -> the Gemini voiceover tool -> assets/narration.wav, unless that file exists)
#   -> frames via Chrome (puppeteer-core) -> MP4 -> mux narration (+ optional music) -> -14 LUFS -> <project>/out/<name>.mp4
# video.json: {"engine": "bang-motion", "width": 1080, "height": 1920, "fps": 30, "music": "assets/music.mp3", "music_gain": 0.25}
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DIR="$(cd "$1" && pwd)"; NAME="$(basename "$DIR")"
command -v cygpath >/dev/null && DIR="$(cygpath -m "$DIR")" && ROOT="$(cygpath -m "$ROOT")"
PY="${PYTHON:-python3}"; command -v "$PY" >/dev/null || PY=python
cfg() { [ -f "$DIR/video.json" ] && (cd "$DIR" && "$PY" -c "import json; print(json.load(open('video.json')).get('$1', '$2'))") || echo "$2"; }
W="$(cfg width 1080)"; H="$(cfg height 1920)"; FPS="$(cfg fps 30)"; MUSIC="$(cfg music '')"; MG="$(cfg music_gain 0.25)"
mkdir -p "$DIR/out" "$DIR/assets"

[ -d "$ROOT/tools/bang/node_modules/puppeteer-core" ] || (cd "$ROOT/tools/bang" && PUPPETEER_SKIP_DOWNLOAD=1 npm install --no-audit --no-fund --silent)

if [ -f "$DIR/voice/script.json" ] && [ ! -f "$DIR/assets/narration.wav" ]; then
  "$PY" "$ROOT/skills/voiceover/scripts/voiceover.py" reel --json "$DIR/voice/script.json" --outdir "$DIR/voice"
  (cd "$DIR/voice" && "$PY" -c "
import json; d=json.load(open('script.json')); L=d['lines'] if isinstance(d,dict) else d
open('_list.txt','w').write(''.join(f\"file '{l['id']}.wav'\nfile '_gap.wav'\n\" for l in L))")
  ffmpeg -v error -y -f lavfi -t 0.3 -i anullsrc=r=24000:cl=mono "$DIR/voice/_gap.wav"
  ffmpeg -v error -y -f concat -safe 0 -i "$DIR/voice/_list.txt" -c pcm_s16le "$DIR/assets/narration.wav"
  rm -f "$DIR/voice/_list.txt" "$DIR/voice/_gap.wav"
fi

FR="$DIR/out/frames"; rm -rf "$FR"
node "$ROOT/tools/bang/export.mjs" "$DIR" "$FR" "$W" "$H" "$FPS"
ffmpeg -v error -y -framerate "$FPS" -i "$FR/f%05d.png" -c:v libx264 -pix_fmt yuv420p -crf 17 -preset medium "$DIR/out/video.mp4"
rm -rf "$FR"

IN=(-i "$DIR/out/video.mp4"); MAP=""; N=1; F=""
if [ -f "$DIR/assets/narration.wav" ]; then IN+=(-i "$DIR/assets/narration.wav"); F="[${N}:a]volume=1.0[v]"; MAP="[v]"; N=$((N+1)); fi
if [ -n "$MUSIC" ] && [ -f "$DIR/$MUSIC" ]; then IN+=(-stream_loop -1 -i "$DIR/$MUSIC"); F="${F:+$F;}[${N}:a]volume=${MG}[m]"; MAP="${MAP}[m]"; N=$((N+1)); fi
OUT="$DIR/out/$NAME.mp4"
if [ -n "$MAP" ]; then
  K=$(( N - 1 )); if [ "$K" -gt 1 ]; then F="$F;${MAP}amix=inputs=$K:duration=first:normalize=0[a]"; else F="$F;${MAP}anull[a]"; fi
  ffmpeg -v error -y "${IN[@]}" -filter_complex "$F;[a]loudnorm=I=-14:TP=-1.5:LRA=11[o]" -map 0:v -map "[o]" -c:v copy -c:a aac -b:a 192k -shortest "$OUT"
else
  ffmpeg -v error -y -i "$DIR/out/video.mp4" -f lavfi -i anullsrc=r=48000:cl=stereo -c:v copy -c:a aac -shortest "$OUT"
fi
ffmpeg -v error -y -i "$OUT" -vf "fps=1/3,scale=270:-2,tile=6x3" -frames:v 1 "$DIR/out/$NAME-sheet.jpg" || true
echo "delivered $OUT"
