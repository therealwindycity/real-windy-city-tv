"""Ordinance storylines: follow one ordinance (and its companions) through every reading and committee stop,
find each reading inside that meeting's captions, and pull the moments that tell the story.
Record checks only: readings come from the archive's reading list; outcomes are only quoted as heard."""
import os, re, json, difflib, collections, functools
from .core import ROOT, path
from . import fetch, captions

STOP = set('''a an and or of the to in on at by for with from as is be are this that these those it its into than then
city cheyenne wyoming laramie county land lands located generally situate situated north south east west northeast northwest
southeast southwest adjacent intersection completely surrounded current limits various tracts tract annexing annexed annex
amending amend amended official zoning map establishing changing classification classifications ordinance ordinances section
sections code unified development udc providing chapter title municipal pursuant plan plans district districts road roads
avenue street boulevard drive highway lane parkway way public services committee finance meeting council item number
reading first second third staff report please okay thank you madam chair members also new use uses
creating create allow allowing certain establish establishing revise revising regulations regulation provide definitions clarify
processes process requirements requirement related relating various within municipal'''.split())
VOTE = re.compile(r'\b(motion (?:carries|passes|fails|failed|passed)|all (?:those )?in favou?r|roll call|any opposed|ayes have it|nays have it|motion and a second|second(?:ed)? (?:the|that) motion|i move|move to (?:approve|adopt|postpone|table|deny))\b')
NEXT = re.compile(r'\b(next item|item (?:number|no\.?) \w+|moving on to|that brings us to|we will now move|next on the agenda|number \w+,? (?:ordinance|resolution)|(?:ordinance|resolution),? (?:first|second|third) reading)\b')
AMEND = re.compile(r'\b(amendment|amend (?:the|this)|motion to amend|postpone|postponed|table (?:this|it)|tabled|refer(?:red)? (?:back|to))\b')

def _ords_file():
    for p in [os.path.join(ROOT, 'data', 'ordinances.json'), os.path.join(ROOT, '..', 'data', 'ordinances.json')]:
        if os.path.exists(p): return p
    raise FileNotFoundError('ordinances.json')

def clean_title(t):
    t = re.sub(r'^\s*ORDINANCE\s*\W*\s*\d?\w*\s*READING\s*\W*\s*', '', t, flags=re.I)
    t = re.sub(r'\s*\((?:PUBLIC SERVICES|FINANCE)[^)]*\)\s*$', '', t)
    return re.sub(r'\s+', ' ', t).strip()

def norm(t): return re.sub(r'[^a-z0-9 ]', '', clean_title(t).lower())[:140]

def terms(title):
    """Distinctive words of an ordinance title (street names, section numbers, subjects)."""
    t = clean_title(title)
    out = []
    for w in re.findall(r"[A-Za-z][A-Za-z'\-]+|\d+(?:\.\d+)+", t):
        lw = w.lower().strip("'-")
        if lw in STOP or len(lw) < 4 and not re.match(r'\d', lw): continue
        if lw not in out: out.append(lw)
    return out[:12]

def junk(title):
    return bool(re.search(r'staff report|okay|thank you|madam chair|^\d+\. announcements', title, re.I)) or len(clean_title(title)) < 30

@functools.lru_cache(maxsize=64)
def _words(key):
    m = fetch.by_key()[key]
    return captions.words(fetch.ensure_srt(m))

def meeting_for(date, body):
    b = body.lower()
    want = 'Public Services Committee' if 'public services' in b else 'Finance Committee' if 'finance' in b else \
           None if ('committee' in b or 'board' in b) else 'City Council'
    import datetime as _d
    near = lambda x: abs((_d.date.fromisoformat(x) - _d.date.fromisoformat(date)).days)
    c = [m for m in fetch.meetings() if m['date'] == date and (want is None or m['body'] == want)] or \
        [m for m in fetch.meetings() if near(m['date']) <= 1 and (want is None or m['body'] == want)]
    if want is None: c = [m for m in c if 'Committee' in m['body']]
    return c[0] if len(c) == 1 else (c[0] if c and want else None)

def locate(key, title_terms):
    """Find the agenda item in a meeting's captions. -> dict(anchor, start, end, vote, score) or None."""
    ws = _words(key)
    if not ws or not title_terms: return None
    low = [re.sub(r'[^a-z0-9.]', '', w.lower()) for _, w in ws]
    # fuzzy term hits per word
    hits = collections.defaultdict(set)
    first = collections.defaultdict(list)
    for j, w in enumerate(low):
        if len(w) >= 3: first[w[:2]].append(j)
    for ti, tt in enumerate(title_terms):
        cands = first.get(tt[:2], [])
        for j in cands:
            w = low[j]
            if w == tt or (len(tt) >= 5 and difflib.SequenceMatcher(None, w, tt).ratio() >= 0.82) or (len(tt) >= 6 and (w + low[j + 1] if j + 1 < len(low) else '') == tt):
                hits[j].add(ti)
    if not hits: return None
    idf = {}
    cnt = collections.Counter(ti for s in hits.values() for ti in s)
    for ti in range(len(title_terms)): idf[ti] = 1.0 / (1 + cnt.get(ti, 0)) ** 0.5
    # 75-second windows by distinct-term weight; among strong windows prefer the earliest one where the item
    # is called ("ordinance ... reading", "item number"), since the title is read before discussion starts
    js = sorted(hits); wins = []; i0 = 0
    for i1, jj in enumerate(js):
        while ws[jj][0] - ws[js[i0]][0] > 75: i0 += 1
        found = set().union(*(hits[x] for x in js[i0:i1 + 1]))
        wins.append((sum(idf[t] for t in found) * (len(found) / len(title_terms)) ** 0.5, js[i0], len(found)))
    top = max(w[0] for w in wins)
    need = 1.0 if len(title_terms) >= 3 else 0.6
    if top < need: return None
    def called(j):
        t = ws[j][0]
        return any(re.match(r'(ordinance|reading|item|number)', low[x]) for x in range(max(0, j - 40), min(len(ws), j + 25)) if abs(ws[x][0] - t) < 20)
    strong = [w for w in wins if w[0] >= 0.75 * top and w[2] >= min(2, len(title_terms))]
    if not strong: return None
    pick = [w for w in strong if called(w[1])] or strong
    sc, j, _ = min(pick, key=lambda w: ws[w[1]][0]) if any(called(w[1]) for w in strong) else max(strong)
    A = ws[j][0]
    text = ' '.join(low); pos = []; p = 0
    for w in low: pos.append(p); p += len(w) + 1
    import bisect
    def t_at(ch): return ws[bisect.bisect_right(pos, ch) - 1][0]
    start = A - 8
    vote = None; end = None
    for mm in VOTE.finditer(text):
        t = t_at(mm.start())
        if A + 20 < t < A + 2700: vote = t; break
    for mm in NEXT.finditer(text):
        t = t_at(mm.start())
        if t > A + 45: end = t; break
    if vote and (end is None or vote < end): end = vote + 25
    if end is None or end > A + 2700: end = A + (vote - A + 25 if vote else 600)
    return dict(anchor=round(A, 1), start=round(max(0, start), 1), end=round(end, 1), vote=round(vote, 1) if vote else None, score=round(sc, 2))

def window_clip(key, a, b, hl_rx=None):
    ws = _words(key); a = max(0, a); hl = set()
    if hl_rx:
        for j, (t, w) in enumerate(ws):
            if a <= t <= b and re.search(hl_rx, w.lower()): hl.add(j)
    segs = captions.segments(ws, a, b, hl=hl)
    span = [x for x in ws if a <= x[0] <= b and x[1] != '>>']
    return dict(key=key, start=round(a, 2), end=round(b, 2), segs=segs, quote=captions.plain(span)) if segs and len(span) >= 6 else None

def merged_ordinances():
    """Ordinances with their readings, merging caption-derived duplicates into the agenda-based record."""
    raw = [o for o in json.load(open(_ords_file())) if o.get('readings')]
    base = [o for o in raw if not junk(o['title'])]
    extra = [o for o in raw if junk(o['title'])]
    out = []
    for o in base:
        o = dict(o, readings=list(o['readings']), title=clean_title(o['title']))
        out.append(o)
    # attach junk-titled (caption-derived) committee hearings to the agenda ordinance with the same place/subject words,
    # when the hearing falls within three weeks of one of its readings
    import datetime as _d
    dd = lambda x: _d.date.fromisoformat(x)
    for e in extra:
        et = set(terms(e['title']))
        if len(et) < 2: continue
        best, bo = 0, None
        for o in out:
            ov = len(et & set(terms(o['title'])))
            near = any(abs((dd(r['date']) - dd(x['date'])).days) <= 21 for r in e['readings'] for x in o['readings'])
            if ov >= 2 and near and ov > best: best, bo = ov, o
        if bo: bo['readings'] += e['readings']
    groups = {}
    for o in out:
        k = norm(o['title'])
        if k in groups: groups[k]['readings'] += o['readings']
        else: groups[k] = o
    res = []
    for o in groups.values():
        seen, rd = set(), []
        for r in sorted(o['readings'], key=lambda r: r['date']):
            k = (r['date'], 'council' if 'council' in r['body'].lower() or 'governing' in r['body'].lower() else r['body'])
            if k in seen: continue
            seen.add(k); rd.append(r)
        # the same title can be reused by different ordinances years apart: split into runs (gap > 75 days)
        runs, cur = [], []
        for r in rd:
            restart = (r.get('stage') or '').lower() == 'first' and any((x.get('stage') or '').lower() in ('second', 'third') for x in cur)
            if cur and ((dd(r['date']) - dd(cur[-1]['date'])).days > 75 or restart): runs.append(cur); cur = []
            cur.append(r)
        if cur: runs.append(cur)
        for n, run in enumerate(runs):
            res.append(dict(o, readings=run, slug=o['slug'] + (f'-{n}' if len(runs) > 1 else '')))
    return res

def stage_label(r, i):
    s = (r.get('stage') or '').lower()
    return {'first': '1st reading', 'second': '2nd reading', 'third': '3rd reading'}.get(s, f'stop {i+1}')

def body_short(r):
    b = r['body'].lower()
    return 'Public Services Committee' if 'public services' in b else 'Finance Committee' if 'finance' in b else \
           'Committee' if 'committee' in b or 'board' in b else 'City Council'

def build(min_located=2):
    """-> list of storylines written to work/stories.jsonl"""
    from . import mine
    pat = {k: re.compile(v[0]) for k, v in mine.PATTERNS.items()}
    stories = []
    for o in merged_ordinances():
        if not any(r['date'].startswith('2026') for r in o['readings']): continue
        tt = terms(o['title'])
        if len(tt) < 2: continue
        chapters = []
        for i, r in enumerate(o['readings']):
            m = meeting_for(r['date'], r['body'])
            ch = dict(date=r['date'], body=body_short(r), stage=stage_label(r, i), item=r.get('itemNo'), key=m['key'] if m else None)
            if m:
                try: loc = locate(m['key'], tuple(tt))
                except Exception: loc = None
                if loc:
                    ch.update(loc)
                    ws = _words(m['key'])
                    span = [x for x in ws if loc['start'] <= x[0] <= loc['end']]
                    txt = ' '.join(w.lower() for _, w in span)
                    ch['minutes'] = round((loc['end'] - loc['start']) / 60, 1)
                    ch['counts'] = {k: len(rx.findall(txt)) for k, rx in pat.items() if rx.findall(txt)}
                    ch['amend'] = len(AMEND.findall(txt))
                    ch['speaker_changes'] = sum(1 for _, w in span if w == '>>')
                    clips = []
                    c = window_clip(m['key'], loc['anchor'] - 3, loc['anchor'] + 12, r'^(' + '|'.join(re.escape(x[:5]) for x in tt) + ')')
                    if c: clips.append(dict(c, role='title'))
                    if loc['vote']:
                        c = window_clip(m['key'], loc['vote'] - 9, loc['vote'] + 7, r'^(motion|carries|passes|fails|favor|favour|opposed|aye|ayes|nay)')
                        if c: clips.append(dict(c, role='vote'))
                    ch['clips'] = clips
            chapters.append(ch)
        chapters.sort(key=lambda c: c['date'])
        located = [c for c in chapters if c.get('anchor') is not None]
        if len(located) < min_located: continue
        stories.append(dict(slug=o['slug'], title=o['title'], kind=o.get('kind', 'Ordinance'), terms=tt, chapters=chapters,
                            first=o['readings'][0]['date'], last=o['readings'][-1]['date']))
    # drop near-duplicate storylines (caption-derived copies of the same ordinance)
    keep = []
    for st in sorted(stories, key=lambda s: -sum(1 for c in s['chapters'] if c.get('anchor') is not None)):
        dates = {c['date'] for c in st['chapters'] if c.get('anchor') is not None}
        if any(len(set(st['terms'][:4]) & set(k['terms'][:4])) >= 3 and dates <= {c['date'] for c in k['chapters']} for k in keep): continue
        anc = [(c['key'], c['anchor']) for c in st['chapters'] if c.get('anchor') is not None]
        if any(all(any(a[0] == b[0] and abs(a[1] - b[1]) < 6 for b in [(c['key'], c['anchor']) for c in k['chapters'] if c.get('anchor') is not None]) for a in anc) for k in keep): continue
        keep.append(st)
    stories = sorted(keep, key=lambda s: s['first'])
    with open(path('stories.jsonl'), 'w') as f:
        for s in stories: f.write(json.dumps(s) + '\n')
    print(f'{len(stories)} ordinance storylines')
    return stories

if __name__ == '__main__':
    build()
