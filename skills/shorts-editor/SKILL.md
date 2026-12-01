---
name: shorts-editor
description: Light, automatic editing of talking-to-camera short videos (Reels, TikTok, YouTube Shorts) filmed on a camera or phone — dead air trimmed, animated word-by-word captions, a hook title, punch-in zooms, soft sound effects, optional music, loudness — one clip or a whole folder at once. Use when the user wants their own footage captioned / edited / "made postable", drops a batch of raw shorts, asks for captions or subtitles on a video, or mentions an Inbox folder of clips. Not for making animated videos from scratch (that is video-director).
---

# Shorts editor

Raw clip in → 1080×1920 short out. Everything runs locally with FFmpeg and faster-whisper; the script does the cutting and
rendering, **you** add the judgement (fixing misheard words, a punchier hook, the right emphasis, the post caption).

Tool: `python "<this skill dir>/scripts/edit.py" <command>` (call it `E` below). Python 3.10+, FFmpeg (full build with
libass), `pip install faster-whisper`. First run downloads the Whisper model (~500 MB for `small`).

## First time on a machine
1. `python E check` → must print `ready`. Fix what it lists as MISSING (don't install system software without asking).
2. Brand preset: if `<repo>/brand/shorts-preset.json` doesn't exist, show the user the three built-in styles
   (`python E presets`: **bold-pop**, **clean**, **box**) — render one test clip in each and let them pick — then save their
   choice + colours/font to `<repo>/brand/shorts-preset.json` (copy a preset, change only the keys they want; every key not
   set falls back to bold-pop). Keys: `presets/README.md`. `<repo>` = `$VIDEO_STUDIO_SKILLS`, `${CLAUDE_PLUGIN_ROOT}`, or two
   folders above this skill. Read `<repo>/brand/brand.md` too if it exists (who the creator is, words to emphasise, language).

## The batch workflow (default)
```
python E batch "<Inbox>" --out "<Done>" --preset "<repo>/brand/shorts-preset.json" --review
```
`--review` transcribes every clip and writes an automatic `plan.json` per clip in `<Done>/_work/<clip>/`, then stops.
Now improve every plan (this is the part the user is paying for):

1. **Words** — read `transcript.json` / `plan.json` `words[]`. Fix misheard words *in place* (keep `s`/`e` times): names,
   brand words, slang, numbers. Words with `p` < 0.5 in the transcript are the likely mistakes. Never invent words that
   weren't said; to drop a filler ("um", "uh", a false start) delete its entry.
2. **Hook** (`hook.text`, ≤ 6 words, shown the first ~2.4 s) — the most interesting promise of the clip in the creator's own
   voice ("I quit my job for this", "3 mistakes killing your reach"). Honest to what the clip delivers; no clickbait the
   video doesn't pay off. `"hook": null` if the creator's first line already is the hook and a title would repeat it.
3. **Emphasis** (`emph: true`) — 1 word per 2–4 s: numbers, money, the key noun/verb of each sentence. Too many = none.
4. **Zooms** (`zooms`: `[start, end]` in source seconds) — punch-ins on the key sentence of each beat; auto plan zooms every
   other sentence. Keep ≥ 1.5 s between zooms; none during a quick reaction or when the face is near the frame edge.
5. **Keep** (`keep`: source-second ranges) — auto trims dead air and cuts pauses > `cut_pauses` s. Remove a fluffed take or a
   repeated sentence by splitting a range. Don't cut mid-word (use word `s`/`e` times ± 0.1 s).
6. **Caption + hashtags** (`caption`, `hashtags`) — a short post caption in the creator's tone (first line = hook), 3–6
   relevant hashtags. Saved next to the video as `<clip>-caption.txt`.

Then render: `python E render "<Done>/_work/<clip>" ... --out "<Done>" --preset "<repo>/brand/shorts-preset.json"`
(several clip folders in one command). Without `--review`, `batch` renders the automatic plans straight away — fine for a
quick pass, but say that nothing was reviewed.

## Check before delivering (always)
- Contact sheet per video, look at it yourself:
  `ffmpeg -v error -i <out>.mp4 -vf "fps=1/2,scale=270:-2,tile=6x2" -frames:v 1 sheet.jpg`
- Captions readable, not over the face (move `caption_margin` up/down in the preset if the creator frames differently),
  hook not clipped, zooms not cutting off the head (`zoom_focus_y` = where the face is, 0 = top … 1 = bottom).
- Loudness: `ffmpeg -i <out>.mp4 -af ebur128 -f null - 2>&1 | grep -E "^\s+I:"` → about −14 LUFS.
- Report: the files, length before → after, what you fixed per clip, anything unsure (a word you couldn't make out).

## Languages
- English: `whisper_model` `small` (or `small.en`, faster). Other languages: `small` or `medium` with `"language": "ur"` etc.
- **Urdu / Hindi speech with Roman captions:** Whisper writes Urdu script. Transliterate each word to Roman Urdu in
  `plan.json` (`"w"`), keeping its times — the bundled fonts are Latin. Hinglish/Urdu-English mixes: check every word.
- Captions in Urdu script need an Urdu font (e.g. Noto Nastaliq Urdu, OFL) in `assets/fonts/` + `font_file`/`font_name`.

## Notes
- Landscape or square footage is placed full-width over a blurred copy (`"fill": "blur"`); `"fill": "crop"` crops instead.
- Music: `"music": "path/to/track.mp3"` (relative to the preset file) + `"music_db"`; it ducks under the voice. Only use
  music the creator has the rights to (their own, licensed, or CC0/CC BY via the openverse-sounds skill — credit CC BY).
- Sound effects (CC0, `assets/sfx/`): whoosh on the hook, soft pop on emphasis words (max one per 2 s). `"sfx": false` = off.
- Speed: roughly 1–2 min per 60 s clip on a normal laptop CPU (Whisper + x264). Big batches: run in the background.
- Music-only clips (no speech) come out trimmed-to-length with no captions — that's expected (the VAD filter keeps Whisper
  from inventing words like "Thanks for watching!" over music).
- Platform UI covers the top ~10 % and bottom ~20 % of a short: keep captions and hooks inside the middle (the defaults do).
