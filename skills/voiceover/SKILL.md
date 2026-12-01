---
name: voiceover
description: AI voiceover for videos with Google Gemini TTS (default gemini-2.5-flash-preview-tts, voice Zephyr) — turns a script.json into one WAV per line with a single API request, in English or Urdu, warm / hype / shout styles. Use for any "make the voice / voiceover / narration" request, re-voicing a script, trying other voices, or checking pronunciation.
---

# Voiceover (Gemini TTS)

Tool: `python "<this skill dir>/scripts/voiceover.py"` (Python 3 stdlib + FFmpeg on PATH; no pip installs).

## Key
`GEMINI_API_KEY` in the environment, or `GEMINI_API_KEY=...` in a `.env` in the current folder, the repo root, or
`~/.video-studio/.env`. Free key: https://aistudio.google.com/apikey. **Never print, log or commit the key**; `.env` is
git-ignored. No key → ask the user to add one; don't switch to another voice engine without saying so.

## Use
```
python voiceover.py reel  --json <piece>/voice/script.json --outdir <piece>/voice   # 1 request per script (default)
python voiceover.py lines --json <piece>/voice/script.json --outdir <piece>/voice   # 1 request per line
python voiceover.py say   --text "Hey, welcome back!" --out hi.wav [--voice Puck]
python voiceover.py check                                                          # uses 1 request
```
- `script.json`: `{"lines": [{"id": "hook", "text": "On-screen text", "say": "Spoken text (optional)", "after": 0.5}]}`.
  WAVs: `<outdir>/<id>.wav`, 24 kHz mono, edge silence trimmed; `"file"` is written back (paper-reel compatible).
- **Voice:** default `Zephyr`; try others with `--voice` (Puck, Kore, Charon, Fenrir, Leda, Aoede, Orus…) or set
  `VOICEOVER_VOICE`. Persona: `VOICEOVER_PROFILE="A calm fitness coach talking to beginners."`. Record the creator's choice
  in `R/brand/brand.md`.
- **Styles** per line (`"style"`): `warm` (default), `hype` (scroll-stopping hook; +3 dB in the mix, no music under it),
  `shout` (one-word stopper like "STOP!"; +5 dB), and `warm_ur` / `hype_ur` / `shout_ur` for Urdu.
- **Free tier ≈ 10 requests per day per model.** `reel` voices up to `--chunk` (10) lines per request and splits the take at
  the pauses; each style run in a script is one request.
- Pauses between lines in the final video come from the video's timing (e.g. paper-reel `after`), not from the take.

## Urdu / Roman Urdu
Put Urdu SCRIPT in `say` (what Gemini reads) and Roman Urdu in `text` (captions). Urdu verbs are gendered: match the voice
or write gender-neutral lines. Urdu runs ~8 % longer than English.

## After `reel`: verify the split
The pause-based split can slip one sentence on long lines. Transcribe each WAV and compare with the script:
```
python -c "from faster_whisper import WhisperModel as W; m=W('base.en',compute_type='int8'); import sys
[print(f, ' '.join(s.text for s in m.transcribe(f, language='en')[0])) for f in sys.argv[1:]]" voice/*.wav
```
To fix without new API calls: cut the drifted clip at the middle of the pause before the next line's first word,
concatenate, trim edges. Keep `--keep` takes when lines are long.

## Writing for TTS
Numbers as they should be said ("twenty twenty five"), digits in `text`; one idea per line, ≤ 25 words; phonetic spelling in
`say` for names. Louder hook: `ffmpeg -i hook.wav -af "volume=4dB,alimiter=limit=0.95" hook2.wav`.
