"""Voiceover tool: Google Gemini TTS (default model gemini-2.5-flash-preview-tts, voice "Zephyr"). Stdlib + ffmpeg on PATH.

  reel  : python voiceover.py reel --json voice/script.json --outdir voice/    (whole script in ONE request, split at pauses)
  lines : python voiceover.py lines --json voice/script.json --outdir voice/   (one request per line)
  say   : python voiceover.py say --text "Hey, welcome back!" --out hi.wav
  check : python voiceover.py check        (key found? model reachable? one tiny request)
  voices: --voice <name> picks another Gemini voice (Zephyr, Puck, Kore, Charon, Fenrir, Leda, Aoede, Orus ...)

script.json: {"lines": [{"id": "hook", "text": "On-screen text", "say": "Spoken text (optional)", "after": 0.5, "style": "warm"}]}
  "style": "warm" (default), "hype" (energetic hook), "shout" (one-word stopper), "warm_ur"/"hype_ur"/"shout_ur" (Urdu).
  VOICEOVER_PROFILE="who is speaking, one line" changes the persona for every style.
API key: GEMINI_API_KEY env var, else a .env with GEMINI_API_KEY=... in the current folder, the repo root, or ~/.video-studio/.env.
"""
import argparse, base64, json, os, re, subprocess, sys, time, urllib.error, urllib.request, wave
from pathlib import Path

MODEL = os.environ.get("VOICEOVER_TTS_MODEL", "gemini-2.5-flash-preview-tts")
VOICE = os.environ.get("VOICEOVER_VOICE", "Zephyr")
PROFILE = os.environ.get("VOICEOVER_PROFILE", "A warm, friendly content creator talking to their audience.")
# Google's director-notes layout: only the part under TRANSCRIPT is spoken.
# (A plain "Say this cheerfully: ..." prefix gets READ ALOUD, and systemInstruction is rejected by the TTS models.)
def _style(notes):
    return "\n".join(["# AUDIO PROFILE: Narrator", PROFILE, "### DIRECTOR'S NOTES", f"Style: {notes}", "#### TRANSCRIPT", ""])
STYLE = _style("warm, bright and friendly, smiling while speaking. Clear and natural, upbeat but never rushed. Not an announcer.")
HYPE = _style("HIGH ENERGY and scroll-stopping, like the hook of a hit reel. Fast, punchy and dramatic, big emphasis on the key "
              "words. Bright and loud, but never harsh.")
SHOUT = _style("ONE sharp, very loud, urgent shout. Sudden, punchy, full chest voice, clipped short. Not screaming, not angry.")
_UR = ("Language: natural, fluent Pakistani Urdu, the way a friendly young person in Lahore or Karachi talks. English words "
       "are said the way Pakistanis say them.\n")
STYLES = {"warm": STYLE, "hype": HYPE, "shout": SHOUT}
for _k in list(STYLES):
    STYLES[_k + "_ur"] = STYLES[_k].replace("#### TRANSCRIPT\n", _UR + "#### TRANSCRIPT\n")
API = "https://generativelanguage.googleapis.com/v1beta"
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SR = 24000


def api_key():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    for env in (Path.cwd() / ".env", REPO / ".env", Path.home() / ".video-studio" / ".env"):
        if k:
            break
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("GEMINI_API_KEY="):
                    k = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not k:
        sys.exit("No GEMINI_API_KEY. Get a free key at https://aistudio.google.com/apikey and put GEMINI_API_KEY=... "
                 "in a .env file (git-ignored) or the environment.")
    return k


def call(path, body):
    req = urllib.request.Request(f"{API}/{path}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": api_key()})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")
            if e.code == 429 and "PerDay" in msg:
                sys.exit("Daily free quota for this model is used up (10 requests/day). It resets at midnight Pacific time; "
                         "or enable billing in AI Studio. Use `reel` (1 request per script) to save requests.")
            if e.code in (429, 500, 503) and attempt < 5:
                w = 20 * (attempt + 1); print(f"  HTTP {e.code}, retry in {w}s", flush=True); time.sleep(w); continue
            sys.exit(f"HTTP {e.code}: {msg[:400]}")
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as e:      # flaky links: reset / DNS
            if attempt < 5:
                w = 10 * (attempt + 1); print(f"  network error ({e}), retry in {w}s", flush=True); time.sleep(w); continue
            raise


def synth(text, out_wav, model=MODEL, voice=None, style=STYLE):
    voice = voice or VOICE
    """One request -> raw 24 kHz mono WAV (no trimming). Returns seconds."""
    body = {"contents": [{"parts": [{"text": style + text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    for attempt in range(3):                       # the API sometimes answers with an empty candidate (no audio): retry
        r = call(f"models/{model}:generateContent", body)
        cand = (r.get("candidates") or [{}])[0]
        parts = (cand.get("content") or {}).get("parts") or []
        if parts and "inlineData" in parts[0]:
            break
        print(f"  empty answer (finishReason={cand.get('finishReason')}); retry {attempt + 1}/3", flush=True)
        time.sleep(4)
    else:
        sys.exit(f"Gemini returned no audio 3 times (finishReason={cand.get('finishReason')}). Try a smaller --chunk.")
    part = parts[0]["inlineData"]
    pcm = base64.b64decode(part["data"])
    rate = int(re.search(r"rate=(\d+)", part.get("mimeType", "rate=24000")).group(1))
    Path(out_wav).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
    return len(pcm) / 2 / rate


TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
        "silenceremove=start_periods=1:start_threshold=-45dB,areverse")


def ff(*args):
    subprocess.run(["ffmpeg", "-nostats", "-loglevel", "error", "-y", *args], check=True)


def finish(src, dst, start=None, end=None):
    """Cut [start, end] of src, trim edge silence, write 24 kHz mono WAV."""
    a = []
    if start is not None:
        a += ["-ss", f"{start:.3f}"]
    if end is not None:
        a += ["-to", f"{end:.3f}"]
    ff(*a, "-i", str(src), "-af", TRIM, "-ar", str(SR), "-ac", "1", str(dst))


def silences(wav, noise="-38dB", d=0.16):
    p = subprocess.run(["ffmpeg", "-nostats", "-i", str(wav), "-af", f"silencedetect=noise={noise}:d={d}", "-f", "null", "-"],
                       capture_output=True, text=True)
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", p.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", p.stderr)]
    return list(zip(st, en))


def duration(wav):
    with wave.open(str(wav)) as w:
        return w.getnframes() / w.getframerate()


def pick_cuts(gaps, expected, total):
    """Choose one pause per boundary, in order: near the expected time (by text length), prefer long pauses. DP."""
    n, g = len(expected), len(gaps)
    if g < n:
        return None
    INF = float("inf")
    cost = lambda j, k: abs((gaps[j][0] + gaps[j][1]) / 2 - expected[k]) / total * 10 - min(gaps[j][1] - gaps[j][0], 1.0)
    dp = [[INF] * g for _ in range(n)]; prev = [[-1] * g for _ in range(n)]
    for j in range(g):
        dp[0][j] = cost(j, 0)
    for k in range(1, n):
        best, bj = INF, -1
        for j in range(g):
            if j > 0 and dp[k - 1][j - 1] < best:
                best, bj = dp[k - 1][j - 1], j - 1
            if bj >= 0:
                dp[k][j] = best + cost(j, k); prev[k][j] = bj
    j = min(range(g), key=lambda x: dp[n - 1][x])
    if dp[n - 1][j] == INF:
        return None
    out = []
    for k in range(n - 1, -1, -1):
        out.append(gaps[j]); j = prev[k][j]
    return out[::-1]


def load_script(path):
    data = json.load(open(path, encoding="utf-8"))
    return data, (data["lines"] if isinstance(data, dict) else data)


def save_script(path, data, lines, outdir):
    for L in lines:
        L["file"] = f"{L['id']}.wav"
    if Path(path).resolve().parent == Path(outdir).resolve():
        json.dump(data, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def spoken(L):
    return L.get("say") or L["text"]


def cmd_reel(a):
    data, lines = load_script(a.json)
    outdir = Path(a.outdir); outdir.mkdir(parents=True, exist_ok=True)
    chunks = []                                   # runs of lines with the same style, at most --chunk per request
    for L in lines:
        st = L.get("style", "warm")
        if st not in STYLES:
            sys.exit(f"line {L['id']}: unknown style {st!r} (have: {', '.join(STYLES)})")
        if chunks and chunks[-1][0] == st and len(chunks[-1][1]) < a.chunk:
            chunks[-1][1].append(L)
        else:
            chunks.append((st, [L]))
    print(f"{len(lines)} lines -> {len(chunks)} request(s) [{MODEL} / {VOICE}]")
    for ci, (st, chunk) in enumerate(chunks):
        raw = outdir / f"_take{ci}.wav"
        dur = synth("\n\n".join(spoken(L) for L in chunk), raw, style=STYLES[st])
        print(f"  take {ci} [{st}]: {dur:.1f}s for {len(chunk)} lines", flush=True)
        if len(chunk) == 1:
            finish(raw, outdir / f"{chunk[0]['id']}.wav"); raw.unlink(); continue
        chars = [len(spoken(L)) for L in chunk]; tot = sum(chars)
        lead = silences(raw)
        head = lead[0][1] if lead and lead[0][0] < 0.05 else 0.0           # leading silence
        tail_g = [g for g in lead if g[1] >= dur - 0.05]
        speech_end = tail_g[0][0] if tail_g else dur
        inner = [g for g in lead if g[0] > head + 0.2 and g[1] < speech_end - 0.2]
        span = speech_end - head
        expected = [head + span * sum(chars[:k + 1]) / tot for k in range(len(chunk) - 1)]
        cuts = None
        for noise, d in (("-38dB", 0.16), ("-34dB", 0.12), ("-30dB", 0.09)):
            if cuts is None:
                inner = [g for g in silences(raw, noise, d) if g[0] > head + 0.2 and g[1] < speech_end - 0.2]
                cuts = pick_cuts(inner, expected, span)
        if cuts is None:
            sys.exit(f"Could not find {len(chunk) - 1} pauses to split take {ci} (kept {raw}). Try `lines`, or a smaller --chunk.")
        bounds = [head] + [(s + e) / 2 for s, e in cuts] + [speech_end]
        for k, L in enumerate(chunk):
            finish(raw, outdir / f"{L['id']}.wav", max(0, bounds[k] - 0.04), bounds[k + 1] + 0.04)
            print(f"    {L['id']:12s} {bounds[k]:6.2f}-{bounds[k + 1]:6.2f}s", flush=True)
        if not a.keep:
            raw.unlink()
    save_script(a.json, data, lines, outdir)
    print("done. Check the split by ear or with Whisper (see SKILL.md) before building the video.")


def cmd_lines(a):
    data, lines = load_script(a.json)
    outdir = Path(a.outdir); outdir.mkdir(parents=True, exist_ok=True)
    for L in lines:
        raw = outdir / f"_{L['id']}.raw.wav"
        d = synth(spoken(L), raw, style=STYLES[L.get("style", "warm")]); finish(raw, outdir / f"{L['id']}.wav"); raw.unlink()
        print(f"  {L['id']:12s} {d:.2f}s", flush=True)
    save_script(a.json, data, lines, outdir)


def cmd_say(a):
    raw = Path(a.out).with_suffix(".raw.wav")
    d = synth(a.text, raw); finish(raw, a.out); raw.unlink()
    print(f"{a.out}: {d:.2f}s")


def cmd_check(a):
    api_key(); print("key: found")
    out = Path(os.environ.get("TEMP", "/tmp")) / "voiceover_check.wav"
    d = synth("Hi, this is a voice check.", out); out.unlink()
    print(f"{MODEL} / {VOICE}: OK ({d:.1f}s) — this used 1 of today's free requests")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["reel", "lines", "say", "check"])
    ap.add_argument("--json"); ap.add_argument("--outdir", default="voice")
    ap.add_argument("--text"); ap.add_argument("--out", default="out.wav")
    ap.add_argument("--chunk", type=int, default=10, help="lines per request in reel mode")
    ap.add_argument("--keep", action="store_true", help="keep the unsplit take(s)")
    ap.add_argument("--voice", help="Gemini voice name (default Zephyr or $VOICEOVER_VOICE)")
    a = ap.parse_args()
    if a.voice:
        global VOICE
        VOICE = a.voice
    {"reel": cmd_reel, "lines": cmd_lines, "say": cmd_say, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    main()
