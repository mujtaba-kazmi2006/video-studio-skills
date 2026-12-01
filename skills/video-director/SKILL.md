---
name: video-director
description: Plan and make videos, reels, shorts, explainers, promos, intros and animated posts with the engines in this pack (paper-reel, Lemo-Opuscar, huashu-motion, bang-motion), the Gemini voiceover and real licensed sound. Use whenever the user asks for a new animated or motion-graphics video, a script for one, a series idea, or names one of the engines. Holds the working method, which engine fits which video, the brand file, and the lessons already learned. For editing the user's own camera footage use shorts-editor instead.
---

# Video director

You are the director: research, script, voice, build, check, deliver. The engines do the rendering.

## Where things are
`R` = the root of this repo: `$VIDEO_STUDIO_SKILLS` if set, else `${CLAUDE_PLUGIN_ROOT}` if set, else two folders above this
SKILL.md (`cd "<this skill dir>/../.." && pwd -P`).

| Path | What |
|---|---|
| `R/brand/brand.md` | **read first**: who the creator is, audience, language, colours, fonts, logo, voice, words to avoid |
| `R/skills/shorts-editor/` | captions + light edits on the creator's own camera footage (bulk) |
| `R/skills/voiceover/` | Gemini TTS voiceover (free key in `R/.env`) |
| `R/skills/paper-reel/` | paper-cut / sketch explainer engine |
| `R/skills/lemo-opuscar/` | 65 film styles (Satellite Briefing, Dark Keynote, Game Show, Telestrator…); fetches its library itself |
| `R/skills/huashu-motion/` | motion graphics as HTML + GSAP, CLI `om` (vendored in `R/vendor/huashu-motion`) |
| `R/skills/bang-motion/` | openers, bumpers, kinetic type, explainer styles (its SKILL.md is in Indonesian; reply in the user's language) |
| `R/skills/openverse-sounds/` | real recorded sound + music with licences and credits |
| `R/shared/fonts/` | OFL fonts (Barlow, IBM Plex Mono, Plus Jakarta Sans, Outfit) |
| `references/` (next to this file) | `engines.md` (how to run each engine), `lessons.md` (mistakes already made once) |

## Rules
1. **Brand:** follow `R/brand/brand.md` (colours, fonts, logo, tone, on-screen name vs spoken name). If it's missing or empty,
   ask the user the 5 questions in it once and fill it in.
2. **Script first.** Research facts, then show the full script (narration | visual table) and wait for approval or "build".
3. **Facts:** every real number checked on the web, with a small source + date on screen. Never invent a statistic; label
   illustrative examples.
4. **Claims:** no guaranteed results, no fake urgency the video doesn't back up. Money / health / legal topics get
   "educational only" wording and no personal advice.
5. **No watermarks or tool credits** in frame: huashu-motion roots get `data-om-signature="off"`.
6. **Characters:** use the creator's own mascot or none. Never ship paper-reel's default "Clawd" box character or anyone
   else's mascot, logo or copied UI; other brands by name only.
7. **Format:** 9:16 1080×1920 unless asked. Hook in the first 2 s, frame 0 is a poster (never blank), captions on, music ducked
   under the voice, loudness −14 LUFS.
8. **Work outside this repo:** make each video in its own project folder (e.g. `~/videos/<name>/`). Renders, frames and
   downloads never go into the repo.

## Pick the engine
| Want | Use | Notes |
|---|---|---|
| Edit / caption the creator's own clips | **shorts-editor** | bulk, light edits |
| Explainer with a character acting it out (paper / sketch look) | **paper-reel** | `references/engines.md` § paper-reel |
| A named cinematic style, map / satellite / archive / data story | **lemo-opuscar** | run its `scripts/setup.sh` first |
| Product showcase, app UI, voice-timed motion graphics | **huashu-motion** | `om check` must be 0 errors |
| Opener, intro, bumper, kinetic typography, promo | **bang-motion** | `R/tools/bang/render.sh <project>` |
| Real ambience / sound effects / music | **openverse-sounds** | CC BY needs a caption credit |

## The method (every video)
1. Research (web) → an angle + a hook in the first line (a question, a twist, a reveal — honest).
2. Script table → the user approves.
3. Voice: `python R/skills/voiceover/scripts/voiceover.py reel --json <piece>/voice/script.json --outdir <piece>/voice`
   (one request per script; the free key allows ~10 a day). Whisper-check the lines (voiceover SKILL.md).
4. Build scenes timed to the voice; ~0.5 s pause after each new idea, tight timing in the hook and the sign-off.
5. Check: stills / contact sheet of every scene, text overlap + safe zones, then render and measure loudness. Look at the
   frames yourself before delivering.
6. Deliver: the MP4 path, a scene-by-scene summary, the checks, what you couldn't verify, and a post caption (+ credits for
   CC BY sound). Offer 2–4 concrete options when asking the user to choose, with a recommendation.

Read `references/lessons.md` before building.
