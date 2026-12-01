# Video Studio skills for Claude Code

A skills pack that turns Claude Code into a video editor and motion-graphics studio:

| Skill | What it does |
|---|---|
| **shorts-editor** | Drop a folder of raw shorts → captioned, lightly edited 1080×1920 videos: dead air trimmed, animated word-by-word captions, hook title, punch-in zooms, soft sound effects, optional music, −14 LUFS. Claude reviews every clip (misheard words, hook, emphasis, post caption) before rendering |
| **video-director** | Start here for new animated videos: the working method, which engine fits which video, your brand file, lessons learned |
| **voiceover** | AI voiceover with Google Gemini TTS (free key), English + Urdu, warm / hype / shout styles |
| **paper-reel** | Paper-cut / sketch explainer engine |
| **lemo-opuscar** | 65 code-rendered film styles (Game Show, Satellite Briefing, Dark Keynote, Telestrator, …) |
| **huashu-motion** | Motion graphics / product showcases as HTML + GSAP (`om` CLI included) |
| **bang-motion** | Openers, intros, bumpers, kinetic typography |
| **openverse-sounds** | Real, openly licensed sound effects / ambience / music with automatic credits |

## Install (Windows, macOS or Linux)

**Needs:** [Claude Code](https://claude.com/claude-code), Git (on Windows: Git for Windows, which includes Git Bash),
Python 3.10+, Node 22+, FFmpeg (full build), Chrome or Edge.
Windows quick install: `winget install Git.Git Python.Python.3.12 OpenJS.NodeJS.LTS Gyan.FFmpeg`

```bash
git clone https://github.com/mujtaba-kazmi2006/video-studio-skills ~/video-studio-skills
cd ~/video-studio-skills
bash install.sh --deps        # links the skills into ~/.claude/skills, installs packages, checks your tools
```
Then:
1. Put your free Gemini key in `.env` (only needed for AI voiceovers): https://aistudio.google.com/apikey
2. Fill in `brand/brand.md` (or just ask Claude: *"set up my brand file"*).
3. **Start a new Claude Code session.**

Plugin route instead of install.sh (Claude Code):
```
/plugin marketplace add mujtaba-kazmi2006/video-studio-skills
/plugin install video-studio-skills@video-studio-skills
```

**Updates:** `cd ~/video-studio-skills && git pull` — your `brand/` folder and `.env` are never touched by updates.

## Use

**Edit a batch of your shorts**
> Edit all the shorts in `D:\Shorts\Inbox` and put them in `D:\Shorts\Done`.

Claude transcribes every clip, fixes misheard words, writes a hook and picks the emphasis, renders, checks every video and
gives you a post caption for each. First time, it shows you the three caption styles (bold-pop, clean, box) and saves your
pick to `brand/shorts-preset.json`.

**Make an animated video**
> Make a 30-second explainer about why most diets fail — research it and show me the script first.

## Folder layout
```
brand/            YOUR brand file + caption preset (created by install.sh, never overwritten by git pull)
skills/           the skills (shorts-editor, video-director, voiceover, engines)
tools/            renderers / helpers used by the skills
vendor/           huashu-motion CLI
shared/fonts/     free (OFL) fonts
```

## Licences
This pack © Mujtaba Kazmi — all rights reserved. You may use it to make your own videos; do not redistribute or resell it.
Third-party engines keep their own MIT licences (`THIRD_PARTY.md`); fonts are SIL OFL; bundled sound effects are CC0.
