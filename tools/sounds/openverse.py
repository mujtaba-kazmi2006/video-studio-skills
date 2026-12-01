"""Openverse sound finder for videos — real recorded sound instead of generic synth.

Openverse (openverse.org, by WordPress) indexes openly licensed audio: Freesound field recordings and effects,
Jamendo music, Wikimedia audio. No account needed (anonymous rate limits apply; set OPENVERSE_TOKEN to use a token).

Default licences are the ones safe to cut into a brand video: CC0, public domain, CC BY, CC BY-SA.
(NC = no commercial use and ND = no edits are excluded; pass --license to override knowingly.)
Every download is logged with creator + licence + link in shared/sounds/credits.json and CREDITS.md — CC BY / BY-SA need
that credit in the post caption or description.

usage:
  python tools/sounds/openverse.py search "rain on window" [-n 10] [--music|--sfx] [--min 20] [--max 300] [--cc0]
  python tools/sounds/openverse.py get <id> [<id> ...] [--as rain-window] [--dir ambience]
  python tools/sounds/openverse.py fetch "neon sign buzz" [-n 1] [--dir ambience] [...search filters]
  python tools/sounds/openverse.py credits [file ...]      # print caption-ready credits
Files land in shared/sounds/<dir>/<name>.<ext> (or --out <folder>).
"""
import argparse, json, os, re, sys, urllib.error, urllib.parse, urllib.request

API = 'https://api.openverse.org/v1/audio/'
# Downloads go to the PROJECT you run it from, not into this skills repo:
#   VIDEO_SOUNDS_DIR if set, else ./shared/sounds when the folder has shared/ , else ./sounds
ROOT = os.getcwd()
SOUNDS = os.environ.get('VIDEO_SOUNDS_DIR') or (os.path.join(ROOT, 'shared', 'sounds') if os.path.isdir(os.path.join(ROOT, 'shared')) else os.path.join(ROOT, 'sounds'))
SAFE = 'cc0,pdm,by,by-sa'
UA = 'video-studio-skills/1.0 (openverse client)'
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass


def call(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, **({'Authorization': 'Bearer ' + os.environ['OPENVERSE_TOKEN']} if os.environ.get('OPENVERSE_TOKEN') else {})})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f'Openverse said {e.code}: {e.read()[:300].decode("utf-8", "replace")}  (anonymous limits: page_size <= 20, a few hundred requests/day)')


def search(q, n=10, music=False, sfx=False, mn=None, mx=None, cc0=False, license=None):
    p = {'q': q, 'page_size': 20 if not os.environ.get('OPENVERSE_TOKEN') else min(50, max(n * 3, 20)),   # anonymous: max 20 per page
          'license': 'cc0' if cc0 else (license or SAFE)}
    if music: p['category'] = 'music'
    if sfx: p['category'] = 'sound_effect'
    res = call(API + '?' + urllib.parse.urlencode(p)).get('results', [])
    out = []
    for r in res:
        d = (r.get('duration') or 0) / 1000
        if mn and d and d < mn: continue
        if mx and d and d > mx: continue
        out.append(r)
        if len(out) >= n: break
    return out


def show(rows):
    for r in rows:
        d = (r.get('duration') or 0) / 1000
        print(f"{r['id']}  {d:6.1f}s  {('CC ' + r['license'].upper()) if r['license'] not in ('cc0', 'pdm') else r['license'].upper():10} {r.get('provider', ''):10} {r['title'][:52]}  — {r.get('creator') or '?'}")
    if not rows: print('no results (try other words, drop filters, or --license cc0,pdm,by,by-sa,by-nc)')


def slug(s): return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:48] or 'sound'


def log(entry):
    os.makedirs(SOUNDS, exist_ok=True)
    jf = os.path.join(SOUNDS, 'credits.json')
    data = json.load(open(jf, encoding='utf-8')) if os.path.exists(jf) else []
    data = [e for e in data if e['file'] != entry['file']] + [entry]
    json.dump(data, open(jf, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    with open(os.path.join(SOUNDS, 'CREDITS.md'), 'w', encoding='utf-8') as f:
        f.write('# Sound credits (Openverse)\n\nCC BY / BY-SA files need the credit line in the post caption or description. CC0 / PDM need none.\n\n')
        for e in data: f.write(f"- `{e['file']}` — {e['credit']}\n")


def get(ids, name=None, sub='misc', out=None):
    got = []
    for i, id_ in enumerate(ids):
        r = call(API + id_ + '/')
        src = r.get('url')
        ext = os.path.splitext(urllib.parse.urlparse(src).path)[1] or '.mp3'
        nm = (name + (f'-{i + 1}' if len(ids) > 1 else '')) if name else slug(r['title'])
        folder = out or os.path.join(SOUNDS, sub); os.makedirs(folder, exist_ok=True)
        dst = os.path.join(folder, nm + ext)
        req = urllib.request.Request(src, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=120) as resp, open(dst, 'wb') as f: f.write(resp.read())
        lic = r['license']; lv = r.get('license_version') or ''
        credit = (f"\"{r['title']}\" by {r.get('creator') or 'unknown'} ({r.get('provider')}), "
                  f"{'CC0 / public domain' if lic in ('cc0', 'pdm') else 'CC ' + lic.upper() + ' ' + lv} — {r.get('foreign_landing_url') or r.get('detail_url')}")
        rel = os.path.relpath(dst, ROOT).replace('\\', '/')
        log({'file': rel, 'id': r['id'], 'title': r['title'], 'creator': r.get('creator'), 'license': lic, 'license_version': lv,
             'license_url': r.get('license_url'), 'source': r.get('foreign_landing_url'), 'provider': r.get('provider'),
             'duration_s': (r.get('duration') or 0) / 1000, 'credit': credit, 'needs_credit': lic not in ('cc0', 'pdm')})
        print(f'saved {rel}  ({credit})')
        got.append(dst)
    return got


def credits(files):
    jf = os.path.join(SOUNDS, 'credits.json')
    data = json.load(open(jf, encoding='utf-8')) if os.path.exists(jf) else []
    want = {f.replace('\\', '/') for f in files}
    for e in data:
        if (not want or any(e['file'].endswith(w) or w.endswith(e['file']) for w in want)) and e['needs_credit']:
            print('Sound: ' + e['credit'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    for c in ('search', 'fetch'):
        s = sp.add_parser(c); s.add_argument('q'); s.add_argument('-n', type=int, default=10 if c == 'search' else 1)
        s.add_argument('--music', action='store_true'); s.add_argument('--sfx', action='store_true'); s.add_argument('--min', type=float); s.add_argument('--max', type=float)
        s.add_argument('--cc0', action='store_true'); s.add_argument('--license')
        if c == 'fetch': s.add_argument('--as', dest='name'); s.add_argument('--dir', default='misc'); s.add_argument('--out')
    g = sp.add_parser('get'); g.add_argument('ids', nargs='+'); g.add_argument('--as', dest='name'); g.add_argument('--dir', default='misc'); g.add_argument('--out')
    cr = sp.add_parser('credits'); cr.add_argument('files', nargs='*')
    a = ap.parse_args()
    if a.cmd == 'search': show(search(a.q, a.n, a.music, a.sfx, a.min, a.max, a.cc0, a.license))
    elif a.cmd == 'fetch':
        rows = search(a.q, a.n, a.music, a.sfx, a.min, a.max, a.cc0, a.license); show(rows)
        if rows: get([r['id'] for r in rows], a.name, a.dir, a.out)
    elif a.cmd == 'get': get(a.ids, a.name, a.dir, a.out)
    elif a.cmd == 'credits': credits(a.files)
