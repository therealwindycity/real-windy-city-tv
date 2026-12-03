"""Mine every meeting's captions for quotable moments and phrase statistics.
Output (work dir): moments.jsonl (one per clip candidate) and stats.json (per-meeting counts)."""
import re, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from .core import path
from . import fetch, captions

# name: (regex on lowercase text, topic, kind)  kind: 'cut' = window ends just after the hit (cut-offs), 'mid' = centred
PATTERNS = {
 'time_up':        (r"\b(?:out of time|your time is up|time is up|time has expired|times up|time's up|three minutes are up)\b", 'clock', 'cut'),
 'point_of_order': (r'\bpoints? of order\b', 'order', 'mid'),
 'out_of_order':   (r'\bout of order\b', 'order', 'mid'),
 'data_center':    (r'\bdata cent(?:er|re)s?\b', 'data_centers', 'mid'),
 'water':          (r'\b(?:aquifers?|well water|gallons|acre[- ]feet|water rights|groundwater)\b', 'water', 'mid'),
 'annex':          (r'\bannex\w*\b', 'annexation', 'mid'),
 'rates_taxes':    (r'\b(?:property tax(?:es)?|rate (?:increase|hike)s?|raise (?:the )?rates|taxpayers?|utility rates)\b', 'money', 'mid'),
 'budget':         (r'\b(?:million dollars|budget shortfall|reserves|deficit)\b', 'money', 'mid'),
 'transparency':   (r'\b(?:transparen\w+|open meetings? (?:law|act)|public records?|behind closed doors|executive session)\b', 'transparency', 'mid'),
 'legal':          (r'\b(?:lawsuit|litigation|unconstitutional|state statute|attorney general|due process)\b', 'legal', 'mid'),
 'housing':        (r'\b(?:afford(?:able)? housing|afford to live|rent(?:s|ers)?|homeless\w*)\b', 'housing', 'mid'),
 'roads':          (r'\b(?:potholes?|road repairs?|traffic|street maintenance)\b', 'roads', 'mid'),
 'safety':         (r'\b(?:public safety|police|crime|fire department|first responders)\b', 'safety', 'mid'),
 'growth':         (r'\b(?:growth|development|developers?|subdivision)\b', 'growth', 'mid'),
}
CX = {k: re.compile(v[0]) for k, v in PATTERNS.items()}

def bounds(ws, i):
    """Indices of natural breaks (speaker change '>>', pauses > 0.8 s, sentence ends) around word i."""
    def brk(j):
        if j <= 0 or j >= len(ws): return True
        return ws[j][1] == '>>' or ws[j][0] - ws[j - 1][0] > 0.8 or ws[j - 1][1][-1:] in '.?!'
    return brk

def mine_meeting(m):
    srt = fetch.ensure_srt(m)
    ws = captions.words(srt)
    if len(ws) < 200: return [], None
    # flat text with char->word index map
    text, idx = [], []
    for j, (_, w) in enumerate(ws):
        text.append(w.lower()); idx.append(j)
    s = ' '.join(text); starts = []; pos = 0
    for w in text: starts.append(pos); pos += len(w) + 1
    import bisect
    stat = dict(key=m['key'], body=m['body'], date=m['date'], hours=round(ws[-1][0] / 3600, 2), counts={})
    moments = []
    brk = bounds(ws, 0)
    for name, rx in CX.items():
        hits = list(rx.finditer(s)); stat['counts'][name] = len(hits)
        last_end = -1e9
        for h in hits:
            i0 = idx[bisect.bisect_right(starts, h.start()) - 1]; i1 = idx[bisect.bisect_right(starts, h.end() - 1) - 1]
            t = ws[i0][0]
            if t < last_end: continue
            kind = PATTERNS[name][2]
            if kind == 'cut':
                a_lim, b_lim = t - 16, ws[i1][0] + 5
                j = i0
                while j > 0 and ws[j][0] > t - 9: j -= 1
                while j > 0 and ws[j][0] > a_lim and not brk(j): j -= 1
                k = i1 + 1
                while k < len(ws) - 1 and ws[k][0] < b_lim and not (ws[k][1] == '>>' and ws[k][0] > ws[i1][0] + 1.8): k += 1
            else:
                j = i0
                while j > 0 and ws[j][0] > t - 4: j -= 1
                while j > 0 and ws[j][0] > t - 12 and not brk(j): j -= 1
                k = i1 + 1
                while k < len(ws) - 1 and ws[k][0] < t + 7: k += 1
                while k < len(ws) - 1 and ws[k][0] < t + 16 and not brk(k): k += 1
            a = max(0.0, ws[j][0] - 0.15); b = ws[min(k, len(ws) - 1)][0] + 0.35
            if b - a < 5 or b - a > 26: continue
            span = [w for w in ws[j:k] if w[1] != '>>']
            if len(span) < 10: continue
            fill = sum(1 for _, w in span if w.lower().strip(',.') in captions.FILLERS) / len(span)
            segs = captions.segments(ws, a, b, hl=set(range(i0, i1 + 1)))
            if not segs: continue
            # score: speech density, few fillers, sentence-like, close to ideal length
            dens = len(span) / (b - a)
            score = round(min(dens, 3.2) - 4 * fill + (0.6 if any(w[1][-1:] in '.?!' for w in span) else 0) - abs((b - a) - 13) / 12, 3)
            moments.append(dict(id=f'{m["key"]}@{a:.1f}', key=m['key'], body=m['body'], date=m['date'], pattern=name,
                                topic=PATTERNS[name][1], start=round(a, 2), end=round(b, 2), hit=round(t, 2), score=score,
                                quote=captions.plain(span), segs=segs))
            last_end = b
    return moments, stat

def run(workers=8, bodies=None):
    ms = [m for m in fetch.meetings() if not bodies or m['body'] in bodies]
    allm, stats = [], []
    with ThreadPoolExecutor(workers) as ex:
        for mo, st in ex.map(lambda m: _safe(m), ms):
            allm += mo
            if st: stats.append(st)
    with open(path('moments.jsonl'), 'w') as f:
        for x in allm: f.write(json.dumps(x) + '\n')
    json.dump(stats, open(path('stats.json'), 'w'), indent=0)
    print(f'mined {len(stats)} meetings, {len(allm)} moments')
    return allm, stats

def _safe(m):
    try: return mine_meeting(m)
    except Exception as e:
        print('skip', m['key'], str(e)[:120], file=sys.stderr); return [], None

def load():
    ms = [json.loads(l) for l in open(path('moments.jsonl'))]
    return ms, json.load(open(path('stats.json')))

if __name__ == '__main__':
    run()
