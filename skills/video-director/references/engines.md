# Engines: how to run each one

Paths use `R` = repo root (see SKILL.md). Windows works through Git Bash; Python 3.10+, Node 22+, FFmpeg on PATH.

## paper-reel (paper-cut / sketch explainers)
Skill: `R/skills/paper-reel/SKILL.md` (vendored from haiderfarooq3/paper-reel, MIT). Canvas + Playwright + FFmpeg.
1. **Re-skin it first.** Its default style and box mascot are the original project's; make a project style with the
   creator's colours, font and character (`<project>/styles/paper-reel/kit.js` copied from
   `R/skills/paper-reel/styles/paper-reel/kit.js`, then edit). Never publish the default "Clawd" character.
2. New piece: `bash R/skills/paper-reel/bin/reel new <project>/pieces/<name>`; write `voice/script.json`
   (`lead`, `tail`, `lines[] {id, text, say?, after}`); `after` = the pause after a line (0.5 after each explained idea).
3. Voice: `python R/skills/voiceover/scripts/voiceover.py reel --json <piece>/voice/script.json --outdir <piece>/voice`
   then `node R/skills/paper-reel/tools/voice.mjs <piece>` to assemble `voice.json` (word times are estimated per line).
4. Scenes in `src/scenes.js` (one scene per line id, `VW(id, word)` for word cues, `SFX_CUES()`), `src/score.js` (music).
   ```
   T=R/skills/paper-reel/tools
   node $T/build.mjs <piece>; node $T/still.mjs <piece> 2.1,5.3 out.png --scale 0.4
   node $T/textcheck.mjs <piece>            # must be PASS (0 overlaps); brief safe-zone WARNs are OK
   node $T/export.mjs <piece> --workers 6 --no-captions   # renders, -14 LUFS -> <piece>/renders/final.mp4
   ```
5. No Chromium download (Windows / slow network)? Use the installed Edge:
   `NODE_OPTIONS='--require "R/tools/paper-reel-edge.cjs"'` before every node tool.
Kit API notes: `pp(pathFn, fill, opts)` takes a path **function** (`pR/pE/pG/pA`), not a Path2D; `prStar(x,y,r,color)` takes a
colour; there is no `back()` easing — define your own; text drawn inside a flipped character needs un-mirroring.

## lemo-opuscar (65 styles)
Skill: `R/skills/lemo-opuscar/SKILL.md`. Run `sh R/skills/lemo-opuscar/scripts/setup.sh` (clones the library to
`~/lemo-opuscar` or `$LEMO_OPUSCAR_HOME`) and `setup.sh deps` early. Then follow `$LIB/AGENTS.md`.
Good all-rounders: game-show, telestrator (chart / play breakdowns), halftone-dossier (case files), data-physical (stats as
objects), chalkboard, microgame, hologram-hud, iso-infographic, whiteboard, transit-map, caption-news, dark keynote.
To use the Gemini voice instead of its built-in narration: write the lines, run voiceover.py, drop the WAVs where the
style's voice step expects them.

## huashu-motion (product showcases, UI, HTML + GSAP)
Skill: `R/skills/huashu-motion/SKILL.md`; CLI: `sh R/skills/huashu-motion/bin/om <cmd>` (or `node R/vendor/huashu-motion/cli/om.js`).
`om check <dir>` = 0 errors; `om still <dir> --at 1,3,5`; **always `om sound .` before `om render`** or the MP4 is silent
(or mux your own audio afterwards); `om render --blur` is slow (run in the background). Root element: `data-om-signature="off"`.
Traps: transformed containers need an explicit size; set initial `opacity:0` with `gsap.set` (fromTo with
immediateRender:false shows the end state early); wrap code in an IIFE so names don't clash with globals.
Pure canvas films (pixel art, generative) work too: draw every frame from `t` inside `OM.clock(tl, fn, L)` — deterministic.

## bang-motion (openers, kinetic type, explainer styles)
Skill: `R/skills/bang-motion/SKILL.md` (Indonesian). Project: `index.html` exposing `window.OPENER = { tl, DURATION, ready, seek }`
(starters in `assets/starter-*.html` do), `video.json` `{"engine":"bang-motion","width":1080,"height":1920,"fps":30}`,
optional `voice/script.json`. Render: `bash R/tools/bang/render.sh <project>` (voice → frames in Chrome → MP4 → −14 LUFS →
`<project>/out/<name>.mp4`). Needs Chrome/Edge installed (puppeteer-core uses the system browser).

## openverse-sounds
`python R/tools/sounds/openverse.py search "rain on car roof" --min 20` → `get <id> --as rain --dir ambience`.
Files land in the project's `sounds/`, credits in `credits.json` + `CREDITS.md`; CC BY / BY-SA need the credit line in the
caption (`credits <files>`). NC/ND are excluded by default. Prefer real recordings over synth beds.

## Mixing your own soundtrack (any engine)
Song from a timestamp + quiet ambience, e.g. song from 2:48 at −14 LUFS with wind at about −34 and a car hum at about −36:
write the filter graph to a file and run `ffmpeg … -/filter_complex mix.filter` (FFmpeg 7+; older builds use
`-filter_complex_script`). Song stems: `atrim`, `afade` in/out; ambience: `highpass`/`lowpass`, `volume`; finish with `alimiter`
and check `ebur128`. Only use songs the creator has the rights to post.
