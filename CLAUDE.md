# Video Studio skills — instructions for Claude

This repo is a skills pack for making and editing videos.

1. Editing the user's own camera clips (captions, light edits, a folder of shorts) → `skills/shorts-editor/SKILL.md`.
2. New animated videos, scripts, series → `skills/video-director/SKILL.md` first (method, engine picker, lessons), then
   the engine skill (`skills/paper-reel`, `skills/lemo-opuscar`, `skills/huashu-motion`, `skills/bang-motion`).
3. The user's brand lives in `brand/brand.md` + `brand/shorts-preset.json` — read them before any video. If `brand/` is
   missing, copy `brand.example/` to `brand/`.
4. Voiceovers: `skills/voiceover` (Gemini key in `.env`). Sound: `skills/openverse-sounds`.
5. Make videos in a separate project folder, not inside this repo — renders, frames and downloads must not be committed.

Editing this repo: keep third-party LICENSE files; never commit `.env`, `brand/`, renders or `node_modules`.
