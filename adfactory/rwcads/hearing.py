"""Hearing anatomy for every ordinance reading: how long staff, the public and the governing body each had the floor,
and whether the chair's two standard calls ("anybody in the audience?" / "anybody from the governing body?")
were answered or met with "hearing none". Record measurements from captions, not findings."""
import re, json, bisect, collections
from .core import path
from . import ordinances as O, captions

AUD = re.compile(r"(anybody|anyone|somebody|someone|who)\b[^.?]{0,50}?\b(audience|public|here tonight|in the room)\b|"
                 r"\b(audience|public)\b[^.?]{0,40}?\b(want|wants|wish|wishes|like|care) to (speak|comment|address|testify)|public hearing is (now )?open|open the public hearing")
GOV = re.compile(r"(anybody|anyone|any|comments?|questions?|discussion)\b[^.?]{0,40}?\b(governing body|from council|from the council|council members?)\b|"
                 r"\bgoverning body\b[^.?]{0,30}?(comment|question|discussion|anybody|anyone)")
NONE = re.compile(r"\b(hearing|seeing) none\b|\bno one\b|\bnobody\b")
VOTE = O.VOTE
TIMEUP = re.compile(r"\b(your time is up|time is up|times up|time's up|out of time|three minutes are up)\b")
CALL = re.compile(r"\bnumber \w+[,.]? (?:an? )?(?:ordinance|resolution)\b|\b(?:ordinance|resolution)[,.]? (?:first|second|third) reading\b")
RESULT = re.compile(r"\b(?:is|are|was|been) (?:approved|adopted|passed|denied|defeated|postponed|referred)\b[^.>]{0,80}|\b(?:motion|ordinance) (?:carries|passes|fails)\b[^.>]{0,60}")
MONEY = re.compile(r'\$\s?[\d,.]+\s*(?:million|billion)?|\b\d[\d,.]*\s*(?:million|billion) dollars\b|\bdollars?\b', re.I)

def _flat(ws):
    low = [w.lower() for _, w in ws]; pos = []; p = 0
    for w in low: pos.append(p); p += len(w) + 1
    return ' '.join(low), pos

def anatomy(key, loc):
    ws = O._words(key); text, pos = _flat(ws)
    t_at = lambda ch: ws[bisect.bisect_right(pos, ch) - 1][0]
    a, b = loc['start'], loc['end']
    ev = []
    for rx, name in [(AUD, 'aud'), (GOV, 'gov'), (NONE, 'none'), (VOTE, 'vote'), (TIMEUP, 'timeup')]:
        for m in rx.finditer(text):
            t = t_at(m.start())
            if a - 5 <= t <= b: ev.append((t, name))
    ev.sort()
    first = lambda n, after=-1, before=1e9: next((t for t, x in ev if x == n and after < t < before), None)
    t_aud = first('aud'); t_gov = first('gov', after=(t_aud or a - 1)); t_vote = loc.get('vote') or first('vote')
    aud_none = bool(t_aud and first('none', t_aud, t_aud + 25) and (not t_gov or first('none', t_aud, t_aud + 25) < t_gov))
    gov_none = bool(t_gov and first('none', t_gov, t_gov + 25))
    end = t_vote or b
    staff = ((t_aud or t_gov or end) - a) / 60
    public = ((t_gov or end) - t_aud) / 60 if t_aud else 0
    council = (end - (t_gov or t_aud or end)) / 60 if (t_gov or t_aud) else 0
    # exact boundaries: when the clerk calls the item, and when the result is announced
    calls = [t_at(m.start()) for m in CALL.finditer(text)]
    t_call = max([t for t in calls if loc['anchor'] - 75 <= t <= loc['anchor'] + 5], default=None)
    t_res, res_txt = None, None
    for m in RESULT.finditer(text):
        t = t_at(m.start())
        if (t_vote or loc['anchor']) - 2 <= t <= (t_vote or loc['anchor']) + 240:
            t_res, res_txt = t, m.group(0); break
    span = [w for t, w in ws if a <= t <= end]
    turns = sum(1 for w in span if w == '>>')
    return dict(t_aud=t_aud, t_gov=t_gov, t_vote=t_vote, aud_none=aud_none, gov_none=gov_none,
                staff_min=round(max(staff, 0), 1), public_min=round(max(public, 0), 1), council_min=round(max(council, 0), 1),
                total_min=round((end - a) / 60, 1), words=len(span), turns=turns,
                timeups=sum(1 for t, x in ev if x == 'timeup'), t_call=t_call, t_result=t_res, result=res_txt,
                call_to_result=round(t_res - t_call, 1) if (t_call and t_res and t_res > t_call) else None)

def importance(o):
    t = o['title'].lower(); k = (o.get('kind') or '').lower(); s = 0; why = []
    if 'appropriat' in t or 'budget' in t: s += 5; why.append('spending')
    if re.search(r'\brates?\b|\bfees?\b|\btax', t): s += 4; why.append('rates/fees')
    if 'annex' in k or t.startswith('annexing'): s += 3; why.append('annexation')
    if 'zoning' in t: s += 2; why.append('zoning')
    if 'code' in k or 'unified development code' in t: s += 2; why.append('city code')
    if re.search(r'data cent|water|sewer|police|warrant|inspection', t): s += 2; why.append('services/rights')
    acres = re.search(r'([\d.,]+)\s*acres', t)
    return s, why

def build():
    rows = []
    for o in O.merged_ordinances():
        if not any(r['date'].startswith('2026') for r in o['readings']): continue
        tt = O.terms(o['title'])
        if len(tt) < 2: continue
        imp, why = importance(o)
        for r in o['readings']:
            if not r['date'].startswith('2026'): continue
            m = O.meeting_for(r['date'], r['body'])
            if not m or m['body'] != 'City Council': continue
            try: loc = O.locate(m['key'], tuple(tt))
            except Exception: loc = None
            if not loc: continue
            an = anatomy(m['key'], loc)
            rows.append(dict(slug=o['slug'], title=o['title'], kind=o.get('kind'), importance=imp, why=why, date=r['date'],
                             stage=O.stage_label(r, 0), key=m['key'], **loc, **an))
    json.dump(rows, open(path('hearings.json'), 'w'))
    print(f'{len(rows)} council readings measured')
    return rows

if __name__ == '__main__':
    rows = build()
    q = [r for r in rows if r['aud_none'] and r['gov_none']]
    print(f'{len(q)} readings with "hearing none" from both the audience and the governing body')
    for r in sorted(rows, key=lambda r: (-r['importance'], r['total_min']))[:40]:
        print(f"{r['date']} {r['stage']:<12} imp{r['importance']} {r['total_min']:>5}m staff{r['staff_min']:>5} pub{r['public_min']:>5} cncl{r['council_min']:>5} "
              f"audNone={int(r['aud_none'])} govNone={int(r['gov_none'])} timeups={r['timeups']} | {r['title'][:70]}")
