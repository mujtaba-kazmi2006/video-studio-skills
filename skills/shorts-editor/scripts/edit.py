#!/usr/bin/env python3
"""shorts-editor: light, automatic editing for talking-to-camera shorts.

Raw clip in -> 1080x1920 short out: dead air trimmed, animated word-by-word captions, a hook title, punch-in zooms,
soft sound effects, optional music under the voice, loudness for Reels/TikTok/Shorts (-14 LUFS).

  python edit.py check                                   # are ffmpeg / faster-whisper / fonts ready?
  python edit.py batch  <inbox> --out <done> [--preset bold-pop] [--review]
  python edit.py transcribe <video...> --work <work>     # step 1: word-timed transcript per clip
  python edit.py plan   <work>/<clip> [--preset P]       # step 2: auto edit plan (plan.json) Claude can improve
  python edit.py render <work>/<clip> --out <done> [--preset P]   # step 3: the finished short (+ caption .txt)
  python edit.py presets                                 # list caption styles

--review stops after the plans so Claude (or a person) can fix misheard words, the hook and the emphasis before rendering.
Brand settings live in a preset JSON (presets/*.json or a path). Keys are documented in presets/README.md.
"""
import argparse, json, math, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
FONTS = os.path.join(SKILL, 'assets', 'fonts')
SFX = os.path.join(SKILL, 'assets', 'sfx')
PRESETS = os.path.join(SKILL, 'presets')
VIDEO_EXT = ('.mp4', '.mov', '.m4v', '.mkv', '.webm', '.avi')
W, H = 1080, 1920

STOP = set('''a an the and or but so to of in on at for with from by is are was were be been am i you he she it we they me my
your our their this that these those do does did have has had not no yes just like really very can will would could should
there here what when where who how why if then than also about into out up down over its it's i'm you're don't can't
gonna wanna okay ok um uh yeah'''.split())


# ---------------------------------------------------------------- helpers
def die(msg):
    print(f'error: {msg}', file=sys.stderr); sys.exit(1)


def run(cmd, cwd=None, quiet=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        tail = '\n'.join((r.stderr or '').strip().splitlines()[-25:])
        die(f'command failed: {" ".join(str(c) for c in cmd[:6])} ...\n{tail}')
    return r.stdout


def load_preset(name):
    path = name if os.path.isfile(name) else os.path.join(PRESETS, f'{name}.json')
    if not os.path.isfile(path):
        die(f'preset not found: {name} (see `python edit.py presets`)')
    with open(os.path.join(PRESETS, 'bold-pop.json'), encoding='utf-8') as f:
        base = json.load(f)                                   # every key has a default from bold-pop
    with open(path, encoding='utf-8') as f:
        base.update(json.load(f))
    base['_path'] = os.path.abspath(path)
    return base


def probe(path):
    out = json.loads(run(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_streams', '-show_format', path]))
    v = next((s for s in out['streams'] if s['codec_type'] == 'video'), None)
    a = next((s for s in out['streams'] if s['codec_type'] == 'audio'), None)
    if not v:
        die(f'no video stream in {path}')
    w, h = int(v['width']), int(v['height'])
    rot = 0
    for sd in v.get('side_data_list', []) or []:
        if 'rotation' in sd:
            rot = int(float(sd['rotation']))
    rot = int(v.get('tags', {}).get('rotate', rot) or rot)
    if abs(rot) % 180 == 90:
        w, h = h, w                                           # ffmpeg auto-rotates on decode
    num, den = (v.get('avg_frame_rate') or '30/1').split('/')
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    fps = 30.0 if not (10 < fps < 121) else fps
    return {'width': w, 'height': h, 'fps': round(fps, 3), 'duration': float(out['format'].get('duration', 0)),
            'has_audio': a is not None}


def clean(word, preset):
    w = word.strip()
    if preset.get('strip_punctuation', True):
        w = re.sub(r'^[\"“”‘’(\[]+|[\"“”‘’)\],.;:...]+$', '', w)
    if preset.get('uppercase', True):
        w = w.upper()
    return w


def ass_color(hexstr, alpha=0):
    h = hexstr.lstrip('#')
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f'&H{alpha:02X}{b}{g}{r}'.upper()


def ass_time(t):
    t = max(0.0, t)
    hh = int(t // 3600); mm = int(t % 3600 // 60); ss = t % 60
    return f'{hh}:{mm:02d}:{ss:05.2f}'


def ass_escape(s):
    return s.replace('\\', '\\\\').replace('{', '(').replace('}', ')')


# ---------------------------------------------------------------- 1. transcribe
_MODEL = {}


def transcribe(video, work, model='small', language=None):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        die('faster-whisper is not installed: pip install faster-whisper')
    info = probe(video)
    if not info['has_audio']:
        die(f'{video} has no audio track')
    stem = re.sub(r'[^A-Za-z0-9_-]+', '-', os.path.splitext(os.path.basename(video))[0]).strip('-')[:60] or 'clip'
    d = os.path.join(work, stem)
    os.makedirs(d, exist_ok=True)
    if model not in _MODEL:
        print(f'loading whisper model "{model}" (first time downloads it)...', flush=True)
        _MODEL[model] = WhisperModel(model, device='auto', compute_type='int8')
    print(f'transcribing {os.path.basename(video)} ({info["duration"]:.1f}s)...', flush=True)
    # decode with ffmpeg ourselves (16 kHz mono float): avoids PyAV version clashes inside faster-whisper
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
                         capture_output=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    if audio.size == 0:
        die(f'could not decode audio from {video}')
    segs, tinfo = _MODEL[model].transcribe(audio, language=language, word_timestamps=True, vad_filter=True,
                                           beam_size=5, condition_on_previous_text=False)
    words = []
    for s in segs:
        for wd in s.words or []:
            t = wd.word.strip()
            if t:
                words.append({'w': t, 's': round(wd.start, 3), 'e': round(wd.end, 3), 'p': round(wd.probability, 2)})
    data = {'source': os.path.abspath(video), 'language': tinfo.language, **info, 'words': words}
    with open(os.path.join(d, 'transcript.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    low = [w['w'] for w in words if w['p'] < 0.5]
    print(f'  {len(words)} words, language {tinfo.language}' + (f', {len(low)} unsure: {" ".join(low[:12])}' if low else ''))
    return d


# ---------------------------------------------------------------- 2. plan
def sentences(words):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        gap = words[i + 1]['s'] - w['e'] if i + 1 < len(words) else 9
        if re.search(r'[.!?]["”]?$', w['w']) or gap > 0.6:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def auto_plan(clip_dir, preset):
    with open(os.path.join(clip_dir, 'transcript.json'), encoding='utf-8') as f:
        tr = json.load(f)
    words, dur = tr['words'], tr['duration']
    if not words:
        return {'keep': [[0, dur]], 'words': [], 'hook': None, 'zooms': [], 'caption': '', 'hashtags': []}
    # keep: trim dead air at both ends; optionally cut long pauses in the middle
    pad_in, pad_out = 0.12, 0.35
    cut = preset.get('cut_pauses')
    keep = [[max(0.0, words[0]['s'] - pad_in), None]]
    for a, b in zip(words, words[1:]):
        if cut and b['s'] - a['e'] > cut:
            keep[-1][1] = a['e'] + 0.15
            keep.append([b['s'] - 0.12, None])
    keep[-1][1] = min(dur, words[-1]['e'] + pad_out)
    keep = [[round(a, 3), round(b, 3)] for a, b in keep if b - a > 0.2]
    # emphasis: numbers, money, %, and strong long words — at most one per ~2.5 s
    ws, last = [], -9
    kw = {k.lower() for k in preset.get('keywords', [])}
    for w in words:
        bare = re.sub(r'[^\w%$€£₹.-]', '', w['w']).lower()
        strong = (bool(re.search(r'\d|[%$€£₹]', bare)) or bare in kw or (len(bare) >= 7 and bare not in STOP))
        emph = strong and w['s'] - last > 2.5
        if emph:
            last = w['s']
        ws.append({'w': w['w'], 's': w['s'], 'e': w['e'], 'emph': emph})
    # zooms: punch in on every other sentence (classic talking-head rhythm)
    zooms = []
    if preset.get('zoom', True):
        for k, sent in enumerate(sentences(words)):
            if k % 2 == 1:
                zooms.append([words[sent[0]]['s'], words[sent[-1]]['e']])
    # hook: the first sentence, shortened (Claude should rewrite it punchier)
    first = sentences(words)[0]
    hook_words = [re.sub(r'[,.;:]$', '', words[i]['w']) for i in first][:7]
    hook = {'text': ' '.join(hook_words), 'dur': 2.4} if preset.get('hook', True) else None
    text = ' '.join(w['w'] for w in words)
    return {'keep': keep, 'words': ws, 'hook': hook, 'zooms': zooms,
            'caption': text[:180] + ('...' if len(text) > 180 else ''), 'hashtags': []}


def plan(clip_dir, preset, force=False):
    p = os.path.join(clip_dir, 'plan.json')
    if os.path.exists(p) and not force:
        print(f'  plan exists: {p} (kept; --force to redo)')
        return p
    pl = auto_plan(clip_dir, preset)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(pl, f, ensure_ascii=False, indent=1)
    print(f'  plan: {len(pl["keep"])} kept part(s), {sum(w["emph"] for w in pl["words"])} emphasis words, '
          f'{len(pl["zooms"])} zooms, hook "{(pl["hook"] or {}).get("text", "")}"')
    return p


# ---------------------------------------------------------------- 3. render
def timeline(keep):
    """source time -> output time, for the parts we keep"""
    acc, segs = 0.0, []
    for a, b in keep:
        segs.append((a, b, acc)); acc += b - a
    def f(t):
        for a, b, o in segs:
            if a - 1e-3 <= t <= b + 1e-3:
                return o + min(max(t, a), b) - a
        return None
    return f, acc


def chunk_words(words, preset):
    maxw, maxc = preset.get('words_per_chunk', 3), preset.get('max_chars', 18)
    chunks, cur = [], []
    for i, w in enumerate(words):
        txt = ' '.join(x['t'] for x in cur + [w])
        if cur and (len(cur) >= maxw or len(txt) > maxc or w['s'] - cur[-1]['e'] > 0.45):
            chunks.append(cur); cur = []
        cur.append(w)
        if re.search(r'[.!?,]["”]?$', w['raw']):
            chunks.append(cur); cur = []
    if cur:
        chunks.append(cur)
    return chunks


def build_ass(path, words, hook, total, preset):
    P = preset
    font = P['font_name']; size = P['font_size']
    out_w = P.get('outline', 6); shadow = P.get('shadow', 2)
    box = P.get('style') == 'box'
    lines = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 2',
             'ScaledBorderAndShadow: yes', '', '[V4+ Styles]',
             'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, '
             'Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
             f'Style: Cap,{font},{size},{ass_color(P["text_color"])},{ass_color(P["text_color"])},'
             f'{ass_color(P["box_color"] if box else P["outline_color"], 0x30 if box else 0)},{ass_color("#000000", 0x80)},'
             f'-1,0,0,0,100,100,{P.get("letter_spacing", 0)},0,{3 if box else 1},{18 if box else out_w},{0 if box else shadow},2,60,60,{P["caption_margin"]},1',
             f'Style: CapT,{font},{size},{ass_color(P["text_color"])},{ass_color(P["text_color"])},{ass_color("#000000")},{ass_color("#000000", 0x80)},'
             f'-1,0,0,0,100,100,{P.get("letter_spacing", 0)},0,1,0,0,2,60,60,{P["caption_margin"]},1',
             f'Style: Hook,{P.get("hook_font_name", font)},{P.get("hook_size", 84)},{ass_color(P["hook_text_color"])},{ass_color(P["hook_text_color"])},'
             f'{ass_color(P["hook_box_color"])},{ass_color("#000000", 0xA0)},-1,0,0,0,100,100,0,0,3,26,0,8,70,70,{P.get("hook_margin", 250)},1',
             '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    hi, em, tx = ass_color(P['highlight_color']), ass_color(P['emphasis_color']), ass_color(P['text_color'])
    pop = P.get('pop', 112)
    chunks = chunk_words(words, P)
    for ci, chunk in enumerate(chunks):
        c0 = chunk[0]['s']
        nxt = chunks[ci + 1][0]['s'] if ci + 1 < len(chunks) else total      # a line never overlaps the next one
        for k, w in enumerate(chunk):
            st = w['s'] if k else c0
            en = chunk[k + 1]['s'] if k + 1 < len(chunk) else min(w['e'] + P.get('linger', 0.12), nxt)
            intro = k == 0 and P.get('chunk_pop', True)
            parts = []
            for j, x in enumerate(chunk):              # every word carries its full tags (no reset), so the line animates as one
                t = ass_escape(x['t'])
                if j == k:
                    col, sc = (em if x['emph'] else hi), pop + (8 if x['emph'] else 0)
                    anim = (rf'\fscx70\fscy70\t(0,110,\fscx{sc}\fscy{sc})' if intro else
                            rf'\fscx{sc}\fscy{sc}\t(0,90,\fscx{sc - 6}\fscy{sc - 6})')
                else:
                    col = em if (x['emph'] and P.get('emphasis_always', True)) else tx
                    anim = r'\fscx70\fscy70\t(0,110,\fscx100\fscy100)' if intro else r'\fscx100\fscy100'
                parts.append('{' + rf'\c{col}{anim}' + '}' + t)
            text = ' '.join(parts)
            t0, t1 = ass_time(st), ass_time(min(en, total))
            if box:   # box on its own layer under the words, so a popping word never covers its neighbours
                lines.append(f'Dialogue: 0,{t0},{t1},Cap,,0,0,0,,' + text.replace(r'{\c', r'{\1a&HFF&\c'))
                lines.append(f'Dialogue: 1,{t0},{t1},CapT,,0,0,0,,{text}')
            else:
                lines.append(f'Dialogue: 0,{t0},{t1},Cap,,0,0,0,,{text}')
    if hook and hook.get('text'):
        txt = ass_escape(hook['text'].upper() if P.get('uppercase', True) else hook['text'])
        d = hook.get('dur', 2.4)
        lines.append(f'Dialogue: 1,{ass_time(hook.get("start", 0.0))},{ass_time(hook.get("start", 0.0) + d)},Hook,,0,0,0,,'
                     f'{{\\fad(120,220)\\fscx60\\fscy60\\t(0,160,\\fscx106\\fscy106)\\t(160,260,\\fscx100\\fscy100)}}{txt}')
    with open(path, 'w', encoding='utf-8-sig') as f:
        f.write('\n'.join(lines) + '\n')


def zoom_expr(zooms, level):
    """zoompan z(): punch in fast (0.1 s), hold, ease out (0.2 s). `it` = input time in seconds."""
    if not zooms:
        return '1'
    terms = []
    for a, b in zooms:
        terms.append(f'clip((it-{a:.3f})/0.1,0,1)*clip(({b:.3f}+0.2-it)/0.2,0,1)')
    env = terms[0]
    for t in terms[1:]:
        env = f'max({env},{t})'
    return f'1+{level - 1:.3f}*{env}'


def render(clip_dir, out_dir, preset):
    with open(os.path.join(clip_dir, 'transcript.json'), encoding='utf-8') as f:
        tr = json.load(f)
    pp = os.path.join(clip_dir, 'plan.json')
    if not os.path.exists(pp):
        plan(clip_dir, preset)
    with open(pp, encoding='utf-8') as f:
        pl = json.load(f)
    src, fps = tr['source'], tr['fps']
    keep = pl['keep'] or [[0, tr['duration']]]
    f_out, total = timeline(keep)
    # words on the output timeline
    words = []
    for w in pl['words']:
        s, e = f_out(w['s']), f_out(w['e'])
        if s is None or e is None or e <= s:
            continue
        t = clean(w['w'], preset)
        if t:
            words.append({'t': t, 'raw': w['w'], 's': s, 'e': e, 'emph': bool(w.get('emph'))})
    fonts = os.path.join(clip_dir, 'fonts')
    os.makedirs(fonts, exist_ok=True)
    for ff in {preset['font_file'], preset.get('hook_font_file', preset['font_file'])}:
        fp = ff if os.path.isabs(ff) else os.path.join(FONTS, ff)
        if not os.path.exists(fp):
            fp = os.path.join(os.path.dirname(preset['_path']), ff)
        shutil.copy(fp, fonts)
    hook = pl.get('hook') if preset.get('hook', True) else None
    build_ass(os.path.join(clip_dir, 'captions.ass'), words, hook, total, preset)
    zooms = []
    for a, b in pl.get('zooms', []):
        za, zb = f_out(a), f_out(b)
        if za is not None and zb is not None:
            zooms.append((za, zb))

    # ---- filter graph
    n = len(keep)
    g = [f'[0:v]split={n}' + ''.join(f'[vs{i}]' for i in range(n)) if n > 1 else '[0:v]null[vs0]',
         f'[0:a]asplit={n}' + ''.join(f'[as{i}]' for i in range(n)) if n > 1 else '[0:a]anull[as0]']
    for i, (a, b) in enumerate(keep):
        g.append(f'[vs{i}]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{i}]')
        g.append(f'[as{i}]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS[a{i}]')
    g.append(''.join(f'[v{i}][a{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=1[vc][ac]')
    ar = tr['width'] / tr['height']
    if abs(ar - W / H) < 0.02 or preset.get('fill', 'blur') == 'crop':
        g.append(f'[vc]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[vf]')
    else:                                                     # landscape / square: blurred fill behind the full frame
        g.append(f'[vc]split[bg0][fg0];[bg0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=28:2,eq=brightness=-0.08[bg];'
                 f'[fg0]scale={W}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[vf]')
    last = 'vf'
    if zooms and preset.get('zoom', True):
        z = zoom_expr(zooms, preset.get('zoom_level', 1.12))
        fy = preset.get('zoom_focus_y', 0.4)
        g.append(f"[vf]zoompan=z='{z}':d=1:x='(iw-iw/zoom)/2':y='(ih-ih/zoom)*{fy}':s={W}x{H}:fps={fps}[vz]")
        last = 'vz'
    g.append(f"[{last}]subtitles=captions.ass:fontsdir=fonts[vs]")
    last = 'vs'
    if preset.get('progress_bar'):
        g.append(f"[vs]drawbox=x=0:y=ih-14:w='iw*t/{total:.3f}':h=14:color={preset['progress_color']}@0.9:t=fill[vp]")
        last = 'vp'
    g.append(f'[{last}]format=yuv420p[vout]')

    # ---- audio: voice clean-up, effects, optional music, loudness
    voice = ['highpass=f=80']
    if preset.get('denoise', True):
        voice.append('afftdn=nf=-28')
    voice.append('acompressor=threshold=-20dB:ratio=3:attack=10:release=180:makeup=4')
    g.append(f'[ac]{",".join(voice)},aresample=48000[voice]')
    inputs = ['-i', src]
    mix = ['[voice]']
    cues = []
    if preset.get('sfx', True):
        if hook and hook.get('text'):
            cues.append(('whoosh', hook.get('start', 0.0), preset.get('whoosh_db', -14)))
        lastpop = -9
        for w in words:
            if w['emph'] and w['s'] - lastpop > 2.0:
                cues.append(('pop', max(0, w['s'] - 0.03), preset.get('pop_db', -20))); lastpop = w['s']
    for k, (name, t, db) in enumerate(cues):
        inputs += ['-i', os.path.join(SFX, f'{name}.mp3')]
        idx = len(inputs) // 2 - 1
        g.append(f'[{idx}:a]aresample=48000,volume={db}dB,adelay={int(t * 1000)}:all=1[fx{k}]')
        mix.append(f'[fx{k}]')
    music = preset.get('music')
    if music:
        mp = music if os.path.isabs(music) else os.path.join(os.path.dirname(preset['_path']), music)
        if os.path.exists(mp):
            inputs += ['-stream_loop', '-1', '-i', mp]
            idx = sum(1 for x in inputs if x == '-i') - 1
            g.append('[voice]asplit[voicem][vkey]')
            mix[0] = '[voicem]'
            g.append(f'[{idx}:a]aresample=48000,volume={preset.get("music_db", -20)}dB,atrim=0:{total:.3f}[mus0];'
                     f'[mus0][vkey]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[mus]')
            mix.append('[mus]')
        else:
            print(f'  ! music file not found: {mp} (skipped)')
    g.append(f'{"".join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,'
             f'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,atrim=0:{total:.3f}[aout]')

    os.makedirs(out_dir, exist_ok=True)
    name = os.path.basename(clip_dir)
    out = os.path.abspath(os.path.join(out_dir, f'{name}-edited.mp4'))
    with open(os.path.join(clip_dir, 'graph.txt'), 'w', encoding='utf-8') as f:
        f.write(';\n'.join(g))
    cmd = ['ffmpeg', '-v', 'error', '-y', *inputs, '-/filter_complex', 'graph.txt', '-map', '[vout]', '-map', '[aout]',
           '-c:v', 'libx264', '-preset', preset.get('x264_preset', 'medium'), '-crf', str(preset.get('crf', 18)),
           '-r', str(fps), '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out]
    if not _new_ffmpeg():
        cmd[cmd.index('-/filter_complex')] = '-filter_complex_script'
    print(f'rendering {name} ({total:.1f}s, {len(words)} caption words, {len(zooms)} zooms, {len(cues)} effects)...', flush=True)
    run(cmd, cwd=clip_dir)
    tags = ' '.join(h if h.startswith('#') else f'#{h}' for h in pl.get('hashtags', []))
    with open(os.path.join(out_dir, f'{name}-caption.txt'), 'w', encoding='utf-8') as f:
        f.write((pl.get('caption') or '').strip() + ('\n\n' + tags if tags else '') + '\n')
    print(f'  -> {out}')
    return out


_NEWFF = None


def _new_ffmpeg():
    global _NEWFF
    if _NEWFF is None:
        r = subprocess.run(['ffmpeg', '-hide_banner', '-h', 'full'], capture_output=True, text=True, errors='replace')
        _NEWFF = 'filter_complex_script' not in (r.stdout or '')
    return _NEWFF


# ---------------------------------------------------------------- commands
def videos_in(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            out += sorted(os.path.join(p, f) for f in os.listdir(p) if f.lower().endswith(VIDEO_EXT))
        elif os.path.isfile(p):
            out.append(p)
        else:
            die(f'not found: {p}')
    return out


def cmd_check(_):
    ok = True
    for tool in ('ffmpeg', 'ffprobe'):
        if shutil.which(tool):
            print(f'ok   {tool}')
        else:
            ok = False; print(f'MISSING {tool}  (Windows: winget install Gyan.FFmpeg · macOS: brew install ffmpeg)')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True, text=True, errors='replace') if shutil.which('ffmpeg') else None
    if r and ' subtitles ' not in r.stdout:
        ok = False; print('MISSING ffmpeg with libass (subtitles filter) — install a "full" ffmpeg build')
    try:
        import faster_whisper  # noqa
        print('ok   faster-whisper')
    except ImportError:
        ok = False; print('MISSING faster-whisper  (pip install faster-whisper)')
    fonts = [f for f in os.listdir(FONTS) if f.lower().endswith(('.ttf', '.otf'))]
    print(f'ok   {len(fonts)} fonts in assets/fonts') if fonts else print('MISSING fonts')
    print('ready' if ok else 'fix the MISSING items, then run check again')


def cmd_presets(_):
    for f in sorted(os.listdir(PRESETS)):
        if f.endswith('.json'):
            with open(os.path.join(PRESETS, f), encoding='utf-8') as fh:
                d = json.load(fh)
            print(f'{f[:-5]:<12} {d.get("about", "")}')


def cmd_transcribe(a):
    for v in videos_in(a.videos):
        transcribe(v, a.work, a.model, a.language)


def cmd_plan(a):
    pr = load_preset(a.preset)
    for d in a.clips:
        plan(d, pr, a.force)


def cmd_render(a):
    pr = load_preset(a.preset)
    for d in a.clips:
        render(d, a.out, pr)


def cmd_batch(a):
    pr = load_preset(a.preset)
    work = a.work or os.path.join(a.out, '_work')
    vids = videos_in([a.inbox])
    if not vids:
        die(f'no videos in {a.inbox}')
    print(f'{len(vids)} clip(s), preset {pr.get("name", a.preset)}')
    dirs = []
    for v in vids:
        d = os.path.join(work, re.sub(r'[^A-Za-z0-9_-]+', '-', os.path.splitext(os.path.basename(v))[0]).strip('-')[:60] or 'clip')
        if os.path.exists(os.path.join(d, 'transcript.json')) and not a.force:
            print(f'transcript exists for {os.path.basename(v)} (kept)')
        else:
            d = transcribe(v, work, a.model or pr.get('whisper_model', 'small'), a.language or pr.get('language'))
        plan(d, pr, a.force)
        dirs.append(d)
    if a.review:
        print('\nreview step: edit the plan.json files (words / hook / emphasis / zooms / caption), then run:')
        print(f'  python "{os.path.abspath(__file__)}" render {" ".join(dirs)} --out "{a.out}" --preset {a.preset}')
        return
    for d in dirs:
        render(d, a.out, pr)
    print(f'\ndone: {len(dirs)} short(s) in {os.path.abspath(a.out)}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('check').set_defaults(fn=cmd_check)
    sp.add_parser('presets').set_defaults(fn=cmd_presets)
    t = sp.add_parser('transcribe'); t.add_argument('videos', nargs='+'); t.add_argument('--work', default='_work')
    t.add_argument('--model', default='small'); t.add_argument('--language'); t.set_defaults(fn=cmd_transcribe)
    p = sp.add_parser('plan'); p.add_argument('clips', nargs='+'); p.add_argument('--preset', default='bold-pop')
    p.add_argument('--force', action='store_true'); p.set_defaults(fn=cmd_plan)
    r = sp.add_parser('render'); r.add_argument('clips', nargs='+'); r.add_argument('--out', required=True)
    r.add_argument('--preset', default='bold-pop'); r.set_defaults(fn=cmd_render)
    b = sp.add_parser('batch'); b.add_argument('inbox'); b.add_argument('--out', required=True)
    b.add_argument('--preset', default='bold-pop'); b.add_argument('--work'); b.add_argument('--model')
    b.add_argument('--language'); b.add_argument('--review', action='store_true'); b.add_argument('--force', action='store_true')
    b.set_defaults(fn=cmd_batch)
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
