#!/usr/bin/env python3
"""Statewide index of Wyoming government meeting video held on the Internet Archive.

The Archive's Community Media project keeps per-government collections (parent `community_media`,
subject `Wyoming`). This script indexes every item in them and stores the English captions as
GitHub Release assets (one release per collection and year). Full video stays on the Archive;
`.github/workflows/clip.yml` cuts any excerpt on demand.

  collections            print the Wyoming collections as JSON (identifier, title, items)
  captions COLL OUTDIR   download captions for every item in COLL not yet stored; write items.json
  index OUT              merge every collection's items.json asset into one index file
"""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request

REPO = os.environ.get('GITHUB_REPOSITORY', 'therealwindycity/real-windy-city-tv')
UA = {'User-Agent': 'real-windy-city-wyoming-index/1.0 (+https://github.com/' + REPO + ')'}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ia_mirror import date_of  # noqa: E402


def get(url, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception:
            if i == tries - 1: raise
            time.sleep(8 * (i + 1))


def search(q, fields, rows=10000):
    qs = urllib.parse.urlencode([('q', q), *[('fl[]', f) for f in fields], ('rows', rows), ('output', 'json')])
    return json.loads(get('https://archive.org/advancedsearch.php?' + qs))['response']['docs']


def collections():
    docs = search('mediatype:collection AND collection:community_media AND subject:Wyoming', ['identifier', 'title'])
    out = []
    for d in docs:
        n = len(search(f'collection:{d["identifier"]}', ['identifier']))
        out.append({'collection': d['identifier'], 'title': d.get('title') or d['identifier'], 'items': n})
    print(json.dumps(sorted(out, key=lambda x: -x['items'])))


def gh(*args):
    return subprocess.run(['gh', *args], capture_output=True, text=True)


def stored_assets(coll):
    r = gh('api', '--paginate', f'repos/{REPO}/releases?per_page=100', '--jq',
           f'.[]|select(.tag_name|startswith("captions-{coll}-"))|.assets[].name')
    return set(r.stdout.split())


def captions(coll, outdir):
    os.makedirs(outdir, exist_ok=True)
    meta = json.loads(get(f'https://archive.org/metadata/{coll}/metadata'))['result']
    jurisdiction = meta.get('title', coll)
    have = stored_assets(coll)
    items = []
    for d in search(f'collection:{coll}', ['identifier', 'title', 'date']):
        ident = d['identifier']
        year = (date_of(ident) or (d.get('date') or '')[:10] or '0000')[:4]
        md = json.loads(get(f'https://archive.org/metadata/{ident}'))
        files = md.get('files', [])
        vids = [f for f in files if f['name'].lower().endswith(('.mp4', '.mpeg4', '.m4v', '.mov', '.webm', '.ogv')) and '/' not in f['name']]
        vid = min(vids, key=lambda f: int(f.get('size') or 0)) if vids else None
        srt = next((f for f in files if f['name'].endswith('.en.asr.srt') or (f['name'].endswith('.srt') and '/' not in f['name'])), None)
        asset = None
        if srt:
            asset = re.sub(r'[^A-Za-z0-9._-]', '_', ident) + '.srt'
            if asset not in have:
                url = f'https://archive.org/download/{ident}/' + urllib.parse.quote(srt['name'])
                body = get(url)
                if body.strip():  # the Archive has some empty caption files; GitHub refuses 0-byte uploads
                    os.makedirs(f'{outdir}/{year}', exist_ok=True)
                    open(f'{outdir}/{year}/{asset}', 'wb').write(body)
                else:
                    asset = None
        items.append({
            'collection': coll, 'jurisdiction': jurisdiction, 'identifier': ident,
            'title': d.get('title') or ident, 'date': date_of(ident) or (d.get('date') or '')[:10] or None,
            'year': year, 'source': f'https://archive.org/details/{ident}',
            'video': (f'https://archive.org/download/{ident}/' + urllib.parse.quote(vid['name'])) if vid else None,
            'length_sec': float(vid['length']) if vid and re.fullmatch(r'[\d.]+', str(vid.get('length', ''))) else None,
            'captions_release': f'captions-{coll}-{year}' if asset else None, 'captions_asset': asset,
        })
        time.sleep(0.2)  # be gentle with the Archive
    json.dump({'collection': coll, 'jurisdiction': jurisdiction, 'items': items}, open(f'{outdir}/items.json', 'w'), indent=1)
    print(f'{coll}: {len(items)} items, {sum(1 for i in items if i["captions_asset"])} with captions')


def index(out):
    r = gh('api', '--paginate', f'repos/{REPO}/releases?per_page=100', '--jq',
           '.[]|select(.tag_name|startswith("captions-index-"))|.assets[]|select(.name=="items.json")|.browser_download_url')
    rows, juris = [], {}
    for url in r.stdout.split():
        d = json.loads(get(url))
        juris[d['collection']] = {'jurisdiction': d['jurisdiction'], 'items': len(d['items'])}
        for it in d['items']:
            if it.get('captions_asset'):
                it['captions'] = f'https://github.com/{REPO}/releases/download/{it["captions_release"]}/{it["captions_asset"]}'
            rows.append(it)
    rows.sort(key=lambda x: (x.get('date') or '', x['identifier']), reverse=True)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    json.dump({'scope': 'Wyoming government meeting video on the Internet Archive (Community Media)',
               'collections': juris, 'count': len(rows), 'items': rows}, open(out, 'w'), indent=1)
    print(f'indexed {len(rows)} items from {len(juris)} collections -> {out}')


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'collections': collections()
    elif c == 'captions': captions(sys.argv[2], sys.argv[3])
    elif c == 'index': index(sys.argv[2])
    else: sys.exit(__doc__)
