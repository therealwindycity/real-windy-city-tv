#!/usr/bin/env python3
"""National harvest of meeting captions from the Internet Archive's government-access channels.

Scope: collections under `community_media` with subject "Government Access Television".
Each collection's captions are stored as one compact gzipped JSON-lines file
(`<collection>.captions.jsonl.gz` in release `cc-<collection>`), one line per meeting:
  {"id", "title", "date", "collection", "source", "lines": [[seconds, "text"], ...]}
Rolling duplicate lines in the Archive's machine captions are collapsed, which cuts size ~3x.

  plan --shards N            split all collections into N shards (JSON matrix), skipping finished ones
  harvest SHARD_JSON OUTDIR  harvest one shard's collections, resuming any partial file
Polite by design: IA_THREADS requests at a time per job (default 4), each followed by a pause, backing off on 429/503.
"""
import gzip, json, os, re, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

REPO = os.environ.get('GITHUB_REPOSITORY', 'therealwindycity/real-windy-city-tv')
UA = {'User-Agent': 'civic-captions-harvest/1.0 (public-records research; +https://github.com/' + REPO + ')'}
PAUSE = float(os.environ.get('IA_PAUSE', '0.6'))
THREADS = int(os.environ.get('IA_THREADS', '4'))  # parallel requests per job; 429/503 back off
CHECKPOINT = float(os.environ.get('CHECKPOINT_SEC', '1800'))  # save partial work every 30 minutes
BUDGET = float(os.environ.get('TIME_BUDGET_SEC', str(5.3 * 3600)))
T0 = time.time()


def get(url, tries=4, ok404=False):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404 and ok404: return None
            if e.code in (429, 503): time.sleep(30 * (i + 1)); continue
            if i == tries - 1: raise
            time.sleep(5 * (i + 1))
        except Exception:
            if i == tries - 1: raise
            time.sleep(5 * (i + 1))


def scrape(q, fields):
    out, cursor = [], None
    while True:
        p = {'q': q, 'fields': ','.join(fields), 'count': 10000}
        if cursor: p['cursor'] = cursor
        d = json.loads(get('https://archive.org/services/search/v1/scrape?' + urllib.parse.urlencode(p)))
        out += d.get('items', [])
        cursor = d.get('cursor')
        if not cursor: return out
        time.sleep(PAUSE)


def gh(*a):
    return subprocess.run(['gh', *a], capture_output=True, text=True)


def finished():
    r = gh('api', '--paginate', f'repos/{REPO}/releases?per_page=100', '--jq',
           '.[]|select(.tag_name|startswith("cc-"))|select((.body // "")|contains("complete: true"))|.tag_name')
    return {t[3:] for t in r.stdout.split()}


def plan(n):
    cols = scrape('mediatype:collection AND collection:community_media AND subject:"Government Access Television"',
                  ['identifier', 'title', 'item_count'])
    done = finished()
    todo = sorted([c for c in cols if c['identifier'] not in done], key=lambda c: -int(c.get('item_count') or 0))
    shards = [[] for _ in range(max(1, min(n, len(todo))))]
    load = [0] * len(shards)
    for c in todo:  # greedy balance by item count
        k = load.index(min(load)); shards[k].append(c['identifier']); load[k] += int(c.get('item_count') or 1)
    print(json.dumps({'include': [{'shard': i, 'collections': ' '.join(s)} for i, s in enumerate(shards) if s]}))
    print(f'{len(cols)} government collections, {len(done)} finished, {len(todo)} to do', file=sys.stderr)


def compact(srt):
    lines, last = [], None
    for block in re.split(r'\r?\n\r?\n', srt.decode('utf-8', 'replace')):
        b = block.strip().splitlines()
        if len(b) < 2: continue
        m = re.match(r'(\d+):(\d+):(\d+)[,.](\d+)', b[1] if '-->' in b[1] else b[0])
        if not m: continue
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
        for txt in b[2:] if '-->' in b[1] else b[1:]:
            txt = re.sub(r'<[^>]+>', '', txt).strip()
            if txt and txt != last:
                lines.append([t, txt]); last = txt
    return lines


def caption_for(ident, coll):
    base = ident[len(coll) + 1:] if ident.startswith(coll + '-') else ident
    for name in (f'{base}.en.asr.srt', f'{base}.en.srt'):
        data = get(f'https://archive.org/download/{ident}/' + urllib.parse.quote(name), ok404=True)
        time.sleep(PAUSE)
        if data: return data
    md = json.loads(get(f'https://archive.org/metadata/{ident}/files') or b'{}').get('result', [])
    time.sleep(PAUSE)
    f = next((f for f in md if f['name'].endswith(('.srt', '.vtt')) and '/' not in f['name'] and '.en' in f['name']), None) \
        or next((f for f in md if f['name'].endswith(('.srt', '.vtt')) and '/' not in f['name']), None)
    if not f: return None
    data = get(f'https://archive.org/download/{ident}/' + urllib.parse.quote(f['name']), ok404=True)
    time.sleep(PAUSE)
    return data


def store(coll, tag, path, items, complete):
    """Publish the caption file as it stands; partial saves are marked complete: false."""
    notes = f'Machine captions for Internet Archive collection [{coll}](https://archive.org/details/{coll}).\n\nitems: {len(items)}\ncomplete: {"true" if complete else "false"}'
    if gh('release', 'view', tag).returncode != 0:
        gh('release', 'create', tag, '--title', f'Captions: {coll}', '--notes', notes, '--latest=false')
    else:
        gh('release', 'edit', tag, '--notes', notes)
    r = gh('release', 'upload', tag, path, '--clobber')
    if r.returncode != 0: print(f'  upload failed for {coll}: {r.stderr.strip()[-200:]}', file=sys.stderr)


def harvest_collection(coll, outdir):
    path = f'{outdir}/{coll}.captions.jsonl.gz'
    tag = f'cc-{coll}'
    seen = set()
    if gh('release', 'download', tag, '-p', os.path.basename(path), '-D', outdir, '--clobber').returncode == 0:
        with gzip.open(path, 'rt') as f:
            seen = {json.loads(l)['id'] for l in f}
    items = scrape(f'collection:{coll}', ['identifier', 'title', 'date'])
    todo = [i for i in items if i['identifier'] not in seen]
    complete, done, lock = True, [0], threading.Lock()
    st = {'out': gzip.open(path, 'at'), 'last': time.time()}

    def one(it):
        nonlocal complete
        if time.time() - T0 > BUDGET: complete = False; return
        try:
            data = caption_for(it['identifier'], coll)
        except Exception as e:
            print(f'  skip {it["identifier"]}: {e}', file=sys.stderr); return
        rec = {'id': it['identifier'], 'title': it.get('title'), 'date': (it.get('date') or '')[:10] or None,
               'collection': coll, 'source': f'https://archive.org/details/{it["identifier"]}',
               'lines': compact(data) if data else None}
        with lock:
            st['out'].write(json.dumps(rec, ensure_ascii=False) + '\n'); done[0] += 1
            if done[0] % 200 == 0: print(f'  {coll}: {done[0]}/{len(todo)}', file=sys.stderr)
            if time.time() - st['last'] > CHECKPOINT:  # save progress so a stopped job loses at most this much
                st['out'].close(); store(coll, tag, path, items, False)
                print(f'  {coll}: checkpoint saved ({len(seen) + done[0]} stored)', file=sys.stderr)
                st['out'] = gzip.open(path, 'at'); st['last'] = time.time()

    try:
        with ThreadPoolExecutor(THREADS) as ex:
            list(ex.map(one, todo))
    finally:
        st['out'].close()
        store(coll, tag, path, items, complete)
    print(f'{coll}: {len(items)} items, stored {len(seen) + done[0]}, complete={complete}')
    return complete

if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'plan':
        plan(int(sys.argv[sys.argv.index('--shards') + 1]) if '--shards' in sys.argv else 200)
    elif c == 'harvest':
        os.makedirs(sys.argv[3], exist_ok=True)
        for coll in sys.argv[2].split():
            if time.time() - T0 > BUDGET: break
            harvest_collection(coll, sys.argv[3])
    else:
        sys.exit(__doc__)
