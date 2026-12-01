# Lessons learned (each one cost a re-render once)

## What viewers / owners pushed back on
- "the video is very slow and will not hook people" → fast cuts, energetic music, a hook in 2 s.
- "the voice is very bad and sounds very AI like" → the voice matters most; test 2–3 voices on the hook line and let the
  owner pick by ear.
- "take a pause after something new is explained" → ~0.5 s after every explaining line; hook lines tight.
- "make sure the opening hook is loud and clear" → hook line slower, +3–4 dB, **no music under it**, each word slams in.
- "why is there a watermark at the end" → `data-om-signature="off"`; no tool credits in frame.
- A strong glow on a character was "wayyyy too much … very unreal" → subtle rim light only.
- "the middle of the screen looks empty" → in 9:16 the subject belongs in the middle third, not the top quarter.
- People choose better from options: offer 2–4 choices with a recommendation, don't ask open questions.

## Script and facts
- Don't promise a duration the video breaks ("in sixty seconds" on a 66 s reel → "in about a minute").
- Spoken numbers ("forty thousand") break per-word timing estimates: time those visuals to fractions of the line.
- Myth-busting twists and origin stories hold attention; fear-of-missing-out hooks can clash with a trustworthy brand.
- Source + date small on screen for every real stat.

## Voice (Gemini TTS)
- It reads instructions aloud unless they use the director layout (`# AUDIO PROFILE … #### TRANSCRIPT`) — voiceover.py does.
- Free tier ≈ 10 requests/day/model → `voiceover.py reel` (whole script in one request, split at pauses).
- After `reel`, Whisper-check every line: the split can slip one sentence on long multi-sentence lines.
- Narration runs slower than estimates: budget ~2.6 words/s plus pauses.
- Local words: spell them phonetically in `say`, keep the real spelling in `text`.

## Building
- Look at stills of every scene before exporting; run text checks (overlaps fail).
- Stamps that slam in from 1.9× get cut off at the edges — use 1.3–1.5× and keep x within 140–940 (of 1080).
- Dark figures on dark backgrounds vanish — lighten them or add a rim.
- GSAP `fromTo` in a timeline renders its FROM values at build time — add `tl.set(el, start, 0)` + `immediateRender:false`.
- huashu `OM.clock` state read by a canvas must be driven by its own paused timeline seeked at the top of the draw.
- Canvas pixel buffers: when you blit layers yourself, set alpha (255) too, or untouched areas stay transparent.
- Captions sit in the gap between content and the character; low captions cover faces.
- On Windows, Python can't open `/d/...` paths — use `D:/...`; Git Bash `ln -s` copies — use junctions.

## Sound
- Align a sound effect so its measured peak lands on the cue (measure onset/peak with ffmpeg; you can't listen).
- Ambience under a song: wind/road at about −34 LUFS, hum about −36, the song about −14 overall; check with `ebur128`.
- Whisper invents "Thanks for watching!" over music-only audio unless VAD filtering is on.

## Network
- Large downloads stall on slow links: `curl -L -C - --retry 5` with a size check; never run two downloaders on one file.
- API calls reset mid-response: retry on connection errors (voiceover.py does).
