"""Batch renderer: parallel workers, resumable, shardable across Colab sessions.
python -m rwcads.factory --out /content/drive/MyDrive/RWC_ads --workers 2 --shard 0 --of 3 [--limit 50] [--only montage,clock]"""
import os, sys, json, csv, time, argparse, traceback
from concurrent.futures import ProcessPoolExecutor, as_completed, ThreadPoolExecutor
from .core import path

def _render(spec, out):
    from .render import Renderer
    t = time.time()
    try:
        f, d = Renderer(spec, out).render()
        return spec['id'], 'ok', round(d, 1), round(time.time() - t, 1), ''
    except Exception as e:
        return spec['id'], 'error', 0, round(time.time() - t, 1), (str(e) + traceback.format_exc())[-800:]

def prefetch(specs, workers=4):
    """Download every meeting video the specs need (parallel)."""
    from . import fetch
    mt = fetch.by_key(); keys = set()
    for s in specs:
        for sc in s['scenes']:
            for c in [sc, sc.get('top'), sc.get('bot')]:
                if c and c.get('media'): keys.add(c['media'])
    print(f'prefetch {len(keys)} meeting videos')
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda k: fetch.ensure_media(mt[k]), sorted(keys)))

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True); ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument('--shard', type=int, default=0); ap.add_argument('--of', type=int, default=1)
    ap.add_argument('--limit', type=int, default=0); ap.add_argument('--only', default='')
    ap.add_argument('--prefetch', action='store_true', help='download whole meeting videos first (otherwise clips are read straight from the release)')
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    specs = [json.loads(l) for l in open(path('specs.jsonl'))]
    specs = [s for i, s in enumerate(specs) if i % a.of == a.shard]
    if a.only: specs = [s for s in specs if s['template'] in a.only.split(',')]
    todo = [s for s in specs if not os.path.exists(os.path.join(a.out, s['id'] + '.mp4'))]
    if a.limit: todo = todo[:a.limit]
    print(f'{len(specs)} specs in shard, {len(todo)} to render, {a.workers} workers')
    if a.prefetch: prefetch(todo)
    man = os.path.join(a.out, 'manifest.csv'); new = not os.path.exists(man)
    with open(man, 'a', newline='') as fh:
        w = csv.writer(fh)
        if new: w.writerow(['id', 'template', 'topic', 'title', 'seconds', 'render_s', 'post_text', 'review'])
        byid = {s['id']: s for s in todo}; done = 0; t0 = time.time()
        with ProcessPoolExecutor(a.workers) as ex:
            futs = [ex.submit(_render, s, a.out) for s in todo]
            for f in as_completed(futs):
                sid, st, d, rs, err = f.result(); done += 1; s = byid[sid]
                if st == 'ok':
                    w.writerow([sid, s['template'], s['topic'], s['title'], d, rs, s['post_text'], ' || '.join(s['review'])]); fh.flush()
                    json.dump(s, open(os.path.join(a.out, sid + '.json'), 'w'))
                else:
                    open(os.path.join(a.out, 'errors.log'), 'a').write(f'{sid}\n{err}\n\n')
                el = time.time() - t0
                print(f'[{done}/{len(todo)}] {st} {sid} {d}s video in {rs}s · eta {el/done*(len(todo)-done)/60:.0f} min', flush=True)

if __name__ == '__main__':
    main()
