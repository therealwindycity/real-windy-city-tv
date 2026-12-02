#!/usr/bin/env python3
"""Mirror the City of Cheyenne meeting-video collection (Internet Archive `cochwy`) into GitHub Releases.

Subcommands
  plan   --limit N           print a JSON matrix of items not yet mirrored (newest civic meetings first)
  fetch  ID OUTDIR           download the best video + captions + thumbnail for one item, write meta.json
  index  OUT                 rebuild data/video_archive.json from the repository's ia-* releases

Each item becomes one release tagged `ia-<identifier>` holding a 480p H.264 copy, the original
English captions (.srt/.vtt) and a thumbnail. Release assets do not enter git history.
"""
import json, os, re, subprocess, sys, time, urllib.request, urllib.parse

COLLECTION = os.environ.get('IA_COLLECTION', 'cochwy')
REPO = os.environ.get('GITHUB_REPOSITORY', 'therealwindycity/real-windy-city-tv')
UA = {'User-Agent': 'real-windy-city-video-mirror/1.0 (+https://github.com/' + REPO + ')'}
CIVIC = re.compile(r'City_Council|Committee|Council|Commission|Work_Session|Planning|Board|Hearing|Special', re.I)


def get(url, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception as e:  # network hiccups and IA rate limits
            if i == tries - 1: raise
            time.sleep(10 * (i + 1))


def tag_for(ident):
    return 'ia-' + re.sub(r'[^A-Za-z0-9._-]', '_', ident)[:180]


def date_of(ident):
    m = re.search(r'(\d{1,2})-(\d{1,2})-(\d{2})(?!\d)', ident)
    if m: return f'20{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}'
    m = re.search(r'(Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sept?|Oct|Nov|Dec)[a-z]*\.?_(\d{1,2})_(\d{4})', ident)
    if m:
        mo = ['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'].index(m.group(1)[:3].lower()) + 1
        return f'{m.group(3)}-{mo:02d}-{int(m.group(2)):02d}'
    return None


def existing_tags():
    """Tags whose release is complete: it holds the 480p video, or the item has no video at all."""
    q = '.[]|select((.assets|map(.name|(endswith(".480p.mp4") or endswith(".web.mp4")))|any) or ((.body // "")|contains("\\"no_video\\": true")))|.tag_name'
    out = subprocess.run(['gh', 'api', '--paginate', f'repos/{REPO}/releases?per_page=100', '--jq', q],
                         capture_output=True, text=True)
    return set(out.stdout.split())


def plan(limit):
    q = urllib.parse.urlencode({'q': f'collection:{COLLECTION}', 'fl[]': 'identifier', 'rows': 5000, 'output': 'json'})
    docs = json.loads(get('https://archive.org/advancedsearch.php?' + q))['response']['docs']
    have = existing_tags()
    items = [d['identifier'] for d in docs if tag_for(d['identifier']) not in have]
    # civic meetings first, newest first; then everything else
    civic = sorted([i for i in items if CIVIC.search(i)], key=lambda i: date_of(i) or '', reverse=True)
    rest = [i for i in items if not CIVIC.search(i)]
    pri = []
    if os.path.exists('video-mirror.priority'):
        pats = [l.strip() for l in open('video-mirror.priority') if l.strip() and not l.startswith('#')]
        pri = [i for p in pats for i in items if p in i]
    seen = set(); ordered = [i for i in pri + civic + rest if not (i in seen or seen.add(i))]
    todo = ordered[:limit]
    print(json.dumps({'include': [{'id': i} for i in todo]}))
    print(f'{len(items)} remaining of {len(docs)}; this run: {len(todo)}', file=sys.stderr)


def fetch(ident, outdir):
    os.makedirs(outdir, exist_ok=True)
    md = json.loads(get(f'https://archive.org/metadata/{ident}'))
    files = md.get('files', [])
    def pick(pred):
        c = [f for f in files if pred(f)]
        return min(c, key=lambda f: int(f.get('size', 0) or 0)) if c else None
    VIDEO_EXT = ('.mp4', '.mpeg4', '.m4v', '.mov', '.mkv', '.webm', '.ogv', '.avi', '.mpg', '.mpeg')
    video = pick(lambda f: f['name'].endswith('.mp4') and 'h.264' in f.get('format', '').lower() and 'HD' not in f.get('format', '')) \
        or pick(lambda f: f['name'].lower().endswith(VIDEO_EXT) and '/' not in f['name'] and f.get('source') != 'metadata')
    wanted = [video] if video else []
    for suf in ('.en.asr.srt', '.en.vtt', '.png'):
        f = pick(lambda f, s=suf: f['name'].endswith(s) and '/' not in f['name'])
        if f: wanted.append(f)
    for f in wanted:
        url = f'https://archive.org/download/{ident}/' + urllib.parse.quote(f['name'])
        dest = os.path.join(outdir, os.path.basename(f['name']))
        subprocess.run(['curl', '-fsSL', '--retry', '5', '--retry-delay', '15', '-A', UA['User-Agent'], '-o', dest, url], check=True)
    meta = md.get('metadata', {})
    info = {
        'identifier': ident, 'tag': tag_for(ident), 'title': meta.get('title') or ident,
        'date': date_of(ident) or (meta.get('date') or '')[:10] or None,
        'source': f'https://archive.org/details/{ident}',
        'original_video': video['name'] if video else None,
        'original_size': int(video.get('size', 0)) if video else None,
        'length_sec': float(video['length']) if video and str(video.get('length', '')).replace('.', '', 1).isdigit() else None,
        'no_video': video is None,
        'youtube_id': ident.rsplit('-', 1)[-1] if re.search(r'-[A-Za-z0-9_-]{11}$', ident) else None,
    }
    json.dump(info, open(os.path.join(outdir, 'meta.json'), 'w'), indent=1)
    print(json.dumps(info))


def index(out):
    out = subprocess.run(['gh', 'api', '--paginate', f'repos/{REPO}/releases?per_page=100', '--jq', '.[]|@json'],
                         capture_output=True, text=True, check=True).stdout
    rel = [json.loads(l) for l in out.splitlines() if l.strip()]
    rows = []
    for r in rel:
        if not r['tag_name'].startswith('ia-'): continue
        meta = {}
        m = re.search(r'```json\n(.*?)\n```', r.get('body') or '', re.S)
        if m:
            try: meta = json.loads(m.group(1))
            except Exception: pass
        assets = {a['name']: a['browser_download_url'] for a in r['assets']}
        video = next((u for n, u in assets.items() if n.endswith(('.480p.mp4', '.web.mp4'))), None)
        rows.append({**meta, 'tag': r['tag_name'], 'release': r['html_url'], 'video': video,
                     'captions_srt': next((u for n, u in assets.items() if n.endswith('.srt')), None),
                     'captions_vtt': next((u for n, u in assets.items() if n.endswith('.vtt')), None),
                     'thumbnail': next((u for n, u in assets.items() if n.endswith('.png')), None)})
    rows.sort(key=lambda x: (x.get('date') or '', x['tag']), reverse=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump({'collection': COLLECTION, 'count': len(rows), 'items': rows}, open(out, 'w'), indent=1)
    print(f'indexed {len(rows)} items -> {out}')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'plan': plan(int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 100)
    elif cmd == 'fetch': fetch(sys.argv[2], sys.argv[3])
    elif cmd == 'index': index(sys.argv[2])
    else: sys.exit(__doc__)
