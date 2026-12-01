---
name: openverse-sounds
description: Find and download real, openly licensed sound for videos — field recordings, ambience, sound effects (Freesound) and music (Jamendo, Wikimedia) through the Openverse API, with licences filtered and credits logged automatically. Use when a video needs ambience, foley, a sound effect or a music bed that shouldn't sound generic or synthetic.
---

# Openverse sounds

Tool: `python "<repo>/tools/sounds/openverse.py"` (stdlib; no key needed, optional `OPENVERSE_TOKEN` for higher limits).
`<repo>` = `$VIDEO_STUDIO_SKILLS`, `${CLAUDE_PLUGIN_ROOT}`, or two folders above this skill.

```
python openverse.py search "rain on car roof" --min 20          # list matches (id, title, licence, length)
python openverse.py get <id> --as rain --dir ambience           # download into the project
python openverse.py fetch "ocean waves" --as ocean --dir ambience   # search + take the best match
python openverse.py credits sounds/ambience/rain.mp3            # caption-ready credit lines
```
- Files land in the **current project**: `$VIDEO_SOUNDS_DIR`, else `./shared/sounds/` if the folder has `shared/`, else `./sounds/`. Every download is logged in `credits.json` + `CREDITS.md` next to them.
- Licences allowed by default: CC0, PDM, CC BY, CC BY-SA. NC (non-commercial) and ND (no derivatives — cutting a sound into
  a video is a derivative) are excluded. **CC BY / BY-SA need the credit line in the post caption.**
- The `category=sound_effect` filter is sparse in Openverse data; search by words instead.
- Prefer real recordings over numpy/synth ambience (videos shouldn't sound generic). Mix them under the
  voice (duck −12 to −18 dB) and check the final loudness (−14 LUFS).
