"""Quiet-vote and one-night ledger templates, driven by the agenda walker (agenda.json).
quietvote (level 2): one item decided fast with no public comment and no council comment heard, with a running clock.
night (level 3): a whole meeting's agenda as a ledger, the fastest decision on the clock, and the contrast with the public that night."""
import re, json, os, html, difflib
from .core import CFG, path, ROOT
from .plan import nice, short, MONTH
from . import agenda, captions, fetch

HON = re.compile(r'^"?(?:mr|mrs|ms|dr|mayor|madam|madame|councilman|councilwoman)\.?\s+(?:\[name\]|[a-z\-\']+)[.,]?"?$', re.I)

NAMEISH = re.compile(r'^"?(mr|mrs|ms|dr|madam|madame|mayor|councilman|councilwoman|\[name\][,.]?|collins[,.]?|[a-z][a-z\'\-]*[,.])"?$', re.I)

def collapse_roll(segs):
    """Replace roll-call runs (Mr. [Name], Dr. [Name], Mayor Collins...) with one [ROLL CALL] token, keeping word timing aligned."""
    from .render import tokens
    out = []
    for g in segs:
        tk = tokens(g['text']); wd = g.get('words') or []
        if len(wd) != len(tk): out.append(g); continue
        keep, i = [], 0
        while i < len(tk):
            j = i
            while j < len(tk) and NAMEISH.match(tk[j][0]) and (tk[j][0].lower().strip('".,') in ('mr', 'mrs', 'ms', 'dr', 'mayor', 'madam', 'madame') or j > i): j += 1
            run = tk[i:j]
            if j - i >= 4 and sum(1 for w, _ in run if w.lower().strip('".,') in ('mr', 'mrs', 'ms', 'dr', 'mayor')) >= 2:
                keep.append(('[ROLL CALL]', False, wd[i][0])); i = j; continue
            keep.append((tk[i][0], tk[i][1], wd[i][0])); i += 1
        txt = ' '.join(f'<span class="hl">{html.escape(w, quote=False)}</span>' if h else html.escape(w, quote=False) for w, h, _ in keep)
        if out and out[-1]['text'] == '[ROLL CALL]' and txt.strip('" ') == '[ROLL CALL]': continue
        out.append(dict(t0=g['t0'], text=txt, words=[[t, w] for w, _, t in keep]))
    return out

def plain_title(t):
    t = re.sub(r'^(third |second |first )?(an? )?(ordinance|resolution)[,.]?\s*((first|second|third)( and final)? reading[,.]?\s*)?', '', t.strip(), flags=re.I)
    t = t.strip(' ,.')
    return (t[:1].upper() + t[1:]) if t else 'An agenda item'

def full_title(item):
    """Prefer the agenda/ordinance index title (cleaner than captions) when one matches."""
    try:
        from . import ordinances as O
        best, bt = 0, None
        for o in O.merged_ordinances():
            if not any(r['date'] == item['date'] for r in o['readings']): continue
            r = difflib.SequenceMatcher(None, O.norm(o['title'])[:90], re.sub(r'[^a-z0-9 ]', '', item['title'].lower())[:90]).ratio()
            if r > best: best, bt = r, o['title']
        if best > 0.45: return O.clean_title(bt)
    except Exception:
        pass
    return plain_title(item['title'])

def mmss(s): s = int(round(s)); return f'{s // 60}:{s % 60:02d}'

def what_short(t, n=9):
    w = re.sub(r'\s+', ' ', t).split(); return (' '.join(w[:n]).rstrip(',.;:') + '...') if len(w) > n else ' '.join(w)

STOPEND = {'of', 'the', 'for', 'with', 'to', 'and', 'a', 'an', 'in', 'on', 'at', 'by', 'or', 'from', 'as', 'city', 'that', 'which', 'into'}

def smart_short(t, n=12):
    """A readable short title: agenda boilerplate stripped, cut at n words without ending on a dangling word."""
    t = re.sub(r'^(governing body\.?\s*)?', '', t.strip(), flags=re.I)
    t = re.sub(r'^(ordinance|resolution)\s*[-\u2013\u2014,]*\s*(\d(st|nd|rd)|first|second|third)?\s*(and final )?(reading)?\s*[-\u2013\u2014,]*\s*', '', t, flags=re.I)
    t = re.sub(r'^amending the official zoning map of the city of cheyenne,?\s*(by\s*)?', 'Rezoning: ', t, flags=re.I)
    t = re.sub(r'^annexing to the city of cheyenne,?\s*(wyoming,?)?\s*', 'Annexing ', t, flags=re.I)
    w = re.sub(r'\s+', ' ', t).split()
    if len(w) <= n: out = ' '.join(w).rstrip(',.;:')
    else:
        w = w[:n]
        while len(w) > 4 and w[-1].lower().strip(',.;:') in STOPEND: w.pop()
        out = ' '.join(w).rstrip(',.;:') + '...'
    return (out[:1].upper() + out[1:]) if out else 'An agenda item'

class Quiet:
    def __init__(self, planner):
        self.p = planner
        f = path('agenda.json')
        self.I = json.load(open(f)) if os.path.exists(f) else []
        self.Q = agenda.quiet(self.I)

    def item_clip(self, it, tag, max_len=115):
        a = it['t_call'] - 1.0; b = min((it['t_result'] or it['t_next']) + 3.0, it['t_next'] - 0.3, a + max_len)
        ws = captions.words(fetch.ensure_srt(fetch.by_key()[it['key']]))
        hl = {j for j, (t, w) in enumerate(ws) if a <= t <= b and re.match(r'(approved|adopted|passed|none\.?|hearing)$', w.lower().strip(',.'))}
        segs = collapse_roll(captions.segments(ws, a, b, hl=hl))
        return dict(kind='clip', media=it['key'], start=round(a, 2), end=round(b, 2), tag=tag, name='Cheyenne City Council',
                    date=f'{nice(it["date"])} · Item {it["n"]}{", " + it["stage"] + " reading" if it["stage"] else ""}', segs=segs,
                    timer={'from': 0, 'label': 'SINCE THE ITEM WAS CALLED'})

    def quietvote(self, it):
        same = [x for x in self.I if x['key'] == it['key']]
        longest = max(same, key=lambda x: x['seconds'])
        cut = sum(x['timeups'] for x in same)
        t = full_title(it); sec = int(round(it['seconds']))
        final = 'final approval' if it['stage'] == 'third' else ('approval on ' + it['stage'] + ' reading' if it['stage'] else 'approval')
        sc = [self.item_clip(it, f'{sec} SECONDS, <span class="hl">START TO FINISH</span>'),
              dict(kind='card', body=f'<div class="t" style="font-size:230px;color:#fbbf24">{sec}</div><div class="t m">SECONDS.</div>'
                   f'<div class="lbl" style="margin-top:24px">{html.escape(final.capitalize())}. No one from the audience. No council comment heard.</div>',
                   vo=f'{sec} seconds, from the item being called to the result. {final.capitalize()}. No one from the audience spoke. No council comment was heard.',
                   src=f'CITY COUNCIL VIDEO, {nice(it["date"]).upper()} · ITEM {it["n"]} CALLED TO RESULT ANNOUNCED · AS HEARD ON THE RECORDING'),
              dict(kind='card', body=f'<div class="k">What it was</div><div class="q s">{html.escape(t[:330])}{"..." if len(t) > 330 else ""}</div>',
                   vo=f'What it was: {what_short(t, 22)}', src='TITLE FROM THE AGENDA / THE REAL WINDY CITY ORDINANCE INDEX')]
        if longest['seconds'] > 600 and longest is not it:
            lt = what_short(full_title(longest), 8)
            sc.append(dict(kind='card', body=f'<div class="k">The same night</div><div class="t m">ITEM {longest["n"]}:<br><span class="hl">{int(longest["seconds"] // 60)} MINUTES.</span></div><div class="by">{html.escape(lt)}</div>'
                           + (f'<div class="lbl" style="margin-top:22px">Speakers told their time was up that night: {cut}</div>' if cut else ''),
                           vo=f'The same night, item {longest["n"]} took {int(longest["seconds"] // 60)} minutes: {lt}.' + (f' A speaker was told their time was up {cut} time{"s" if cut != 1 else ""}.' if cut else ''),
                           src=f'AGENDA WALK OF THE {nice(it["date"]).upper()} MEETING · MACHINE CAPTIONS'))
        sc += [dict(kind='card', body='<div class="k">The question</div><div class="t m">DECIDED IN<br>THE QUIET.<br><span class="hl">WERE YOU ASKED?</span></div>',
                    vo='Decided in the quiet. Were you asked?'),
               self.p.cta('transparency', 'meeting'), dict(kind='end')]
        self.p.spec('quietvote', 'quiet', sc[:-1], f'{sec} seconds: {what_short(t, 8)}', notes=f'{it["key"]} item {it["n"]}')
        self.p.specs[-1]['level'] = 2

    def night(self, key):
        items = [x for x in self.I if x['key'] == key and x['t_result'] and x['kind'] in ('ordinance', 'resolution')
                 and re.search(r'approved|adopted|passed|fail|denied|defeated|postponed', x['result'] or '')]
        if len(items) < 5: return
        items = sorted(items, key=lambda x: x['t_call'])[:8]
        mx = max(x['seconds'] for x in items); rows = ''
        q = [x for x in items if x['aud_none'] and x['gov_none'] is not False and x['intros'] == 0]
        for i, x in enumerate(items):
            quiet_ = x in q; dl = .6 + .4 * i; w = max(3, 100 * x['seconds'] / mx)
            rows += (f'<div class="a" style="animation-delay:{dl:.2f}s;margin:0 0 15px"><div style="display:flex;justify-content:space-between;align-items:baseline">'
                     f'<div style="font:800 24px Inter;max-width:780px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis">#{x["n"]} {html.escape(what_short(plain_title(x["title"]), 7))}</div>'
                     f'<div style="font:400 40px Anton;color:{"#e11d2a" if quiet_ else "#fbbf24"}">{mmss(x["seconds"])}</div></div>'
                     f'<div class="gt" style="height:12px;margin-top:4px"><div class="gb {"r" if quiet_ else ""}" style="width:{w:.1f}%;animation-delay:{dl+.15:.2f}s"></div></div></div>')
        date = items[0]['date']
        cut = sum(x['timeups'] for x in self.I if x['key'] == key)
        fastest = min(items, key=lambda x: x['seconds'])
        sc = [dict(kind='anim', body=f'<div class="k a">One night at Cheyenne City Council &middot; {nice(date)}</div><div class="t s a" style="margin-bottom:24px">THE LEDGER</div>{rows}'
                   f'<div class="lbl a" style="animation-delay:{.6+.4*len(items)+.3:.1f}s;margin-top:14px;font-size:24px"><span class="rd">Red</span> = no one from the audience, no council comment heard</div>',
                   vo=f'One night at Cheyenne City Council: {nice(date)}. {len(items)} ordinances and resolutions voted on. '
                      f'{len(q)} of them with no one from the audience and no council comment heard. The fastest: {int(fastest["seconds"])} seconds.',
                   src='AGENDA WALK FROM THE CLERK\'S SPOKEN ITEM CALLS · TIME FROM ITEM CALLED TO RESULT ANNOUNCED · MACHINE CAPTIONS', tail=1.6)]
        sc.append(self.item_clip(fastest, f'THE FASTEST: <span class="hl">{int(fastest["seconds"])} SECONDS</span>'))
        tu = [m for m in self.p.M if m['key'] == key and m['pattern'] == 'time_up']
        if tu:
            m = max(tu, key=lambda m: m['score']); sc.append(self.p.clip(m, 'THE SAME NIGHT: <span class="hl">THE CLOCK</span>'))
        sc.append(dict(kind='anim', body=f'<div class="row a"><div class="num rd">{len(q)}</div><div class="lbl">of {len(items)} decisions:<br>no public, no council comment heard</div></div>'
                       + (f'<div class="row a" style="animation-delay:1.2s"><div class="num">{cut}</div><div class="lbl">times a speaker was told<br>their time was up</div></div>' if cut else ''),
                       vo=f'{len(q)} of {len(items)} decided without a word from the public or the council.' + (f' And {cut} time{"s" if cut != 1 else ""}, a speaker was told their time was up.' if cut else ''),
                       src='AGENDA WALK · MACHINE CAPTIONS · AS HEARD ON THE RECORDING'))
        sc += [dict(kind='card', body='<div class="k">The question</div><div class="t m">WHO DECIDES<br>WHAT GETS<br><span class="hl">DEBATED?</span></div>', vo='Who decides what gets debated?'),
               self.p.cta('transparency', 'meeting')]
        self.p.spec('night', 'quiet', sc, f'One night at council: {nice(date)}', notes=key)
        self.p.specs[-1]['level'] = 3


    # ---------------------------------------------------------------- same night, two speeds (level 2)
    def resident_clip(self, it, ln=22):
        """First public speaker in an item ('my name is...'), ~22 s, self-stated names masked."""
        ws = captions.words(fetch.ensure_srt(fetch.by_key()[it['key']]))
        lo, hi = it['t_call'], (it['t_result'] or it['t_next'])
        for j in range(len(ws) - 3):
            t, w = ws[j]
            if lo < t < hi and w.lower() == 'name' and ws[j + 1][1].lower().strip(',.') == 'is' and ws[j - 1][1].lower() == 'my':
                # start after the introduction (name, address) so neither is heard: first sentence end within 10 s, else skip it
                k = next((i for i in range(j + 2, min(len(ws) - 1, j + 40)) if ws[i][0] - t < 10 and ws[i][1][-1:] in '.?!'), None)
                if k is None: continue
                a = ws[k + 1][0] - 0.25; b = a + ln
                for t2, w2 in ws[k + 1:]:
                    if t2 > a + 12 and w2 == '>>': b = t2 - 0.2; break
                    if t2 > b: break
                spoken = captions.plain([x for x in ws if a <= x[0] <= b])
                if re.search(r'\b\d{2,6} [A-Za-z]+ (avenue|ave|street|st|road|rd|drive|dr|lane|ln|court|ct|boulevard|blvd|way|place|circle|trail)\b|\bmy name\b', spoken, re.I):
                    continue
                segs = captions.segments(ws, a, b)
                for g in segs: g.pop('words', None)
                nw = sum(len(g['text'].split()) for g in segs)
                if nw < 30 or nw / max(1, len(segs)) < 6: continue   # too fragmented to carry a point
                return dict(media=it['key'], start=round(a, 2), end=round(b, 2), segs=segs)
        return None

    def samenight(self, key):
        named = lambda x: full_title(x) != 'An agenda item'
        qs = [q for q in self.Q if q['key'] == key and q['kind'] in ('ordinance', 'resolution') and named(q)]
        deb = [i for i in self.I if i['key'] == key and i['intros'] > 0 and i['t_result'] and 300 < i['seconds'] < 7200 and i not in qs and named(i)]
        if not qs or not deb: return
        q = min(qs, key=lambda x: x['seconds']); d = max(deb, key=lambda x: (x['intros'], x['seconds']))
        res = lambda r: (re.search(r'approved|adopted|passed|fails|failed|denied|postponed', r or '') or [None])[0]
        rq, rd = (res(q['result']) or 'decided').upper(), (res(d['result']) or 'decided').upper()
        tq, td = smart_short(full_title(q)), smart_short(full_title(d)); date = q['date']
        if difflib.SequenceMatcher(None, tq.lower(), td.lower()).ratio() > 0.75: return   # near-identical items make no contrast
        col = lambda k, head, rows, r, c: (f'<div class="a" style="flex:1;border-top:6px solid {c};padding-top:18px;animation-delay:{k}s">'
                                           f'<div style="font:400 44px Anton;color:{c}">{head}</div>'
                                           + ''.join(f'<div style="font:600 25px Inter;color:#cbd5e1;margin-top:14px;line-height:1.3">{x}</div>' for x in rows)
                                           + f'<div style="font:400 52px Anton;margin-top:22px">{r}</div></div>')
        pub = f'{d["intros"]} speaker introduction{"s" if d["intros"] != 1 else ""} heard'
        sc = [dict(kind='anim', body=f'<div class="k a">Same council &middot; same night &middot; {nice(date)}</div><div class="t s a" style="margin-bottom:30px">TWO SPEEDS</div>'
                   '<div style="display:flex;gap:40px">'
                   + col(.5, f'ITEM {q["n"]}', [html.escape(tq), 'Public: none heard', 'Council comment: none heard', f'Called to result: <b>{mmss(q["seconds"])}</b>'], rq, '#64748b')
                   + col(1.6, f'ITEM {d["n"]}', [html.escape(td), pub, f'Called to result: <b>{mmss(d["seconds"])}</b>'], rd, '#e11d2a') + '</div>',
                   vo=f'Same council, same night: {nice(date)}. Item {q["n"]}: {tq.rstrip(".")}. No one from the public, no council comment heard. {int(round(q["seconds"]))} seconds. '
                      f'Item {d["n"]}: {td.rstrip(".")}. {int(round(d["seconds"] // 60))} minutes.',
                   src=f'AGENDA WALK OF THE {nice(date).upper()} MEETING · TIME FROM ITEM CALLED TO RESULT ANNOUNCED · MACHINE CAPTIONS', tail=1.6)]
        tu = [m for m in self.p.M if m['key'] == key and m['pattern'] == 'time_up' and d['t_call'] <= m['start'] <= d['t_next']
              and re.search(r"time is up|time'?s up|your time", ' '.join(g['text'] for g in m['segs']), re.I)]
        rc = self.resident_clip(d)
        a = max(q['t_call'] - 1.0, (q['t_result'] or q['t_next']) - 22); b = (q['t_result'] or q['t_next']) + 3.0
        ws = captions.words(fetch.ensure_srt(fetch.by_key()[key]))
        hl = {j for j, (t, w) in enumerate(ws) if a <= t <= b and re.match(r'(approved|adopted|passed|none\.?|hearing)$', w.lower().strip(',.'))}
        top = dict(media=key, start=round(a, 2), end=round(b, 2), label=f'Item {q["n"]} · {mmss(q["seconds"])}', date='No public · no council comment heard', bw=True,
                   segs=[dict(g) for g in collapse_roll(captions.segments(ws, a, b, hl=hl))])
        bot = None
        if tu:
            m = max(tu, key=lambda m: m['score']); bot = dict(media=key, start=m['start'], end=m['end'], label=f'Item {d["n"]} · the public', date='Public comment', segs=m['segs'])
        elif rc:
            bot = dict(rc, label=f'Item {d["n"]} · the public', date='Public comment')
        if bot and (top['end'] - top['start']) + (bot['end'] - bot['start']) < 70:
            sc.append(dict(kind='vs', head=f'{nice(date).upper()}: <span class="hl">TWO SPEEDS</span>', top=top, bot=bot))
        else:
            sc.append(self.item_clip(q, f'ITEM {q["n"]}: <span class="hl">{int(round(q["seconds"]))} SECONDS</span>'))
        sc += [dict(kind='card', body=f'<div class="t m">{int(round(q["seconds"]))} SECONDS<br>WITH NO ONE<br>SPEAKING UP.</div><div class="t m" style="margin-top:26px"><span class="hl">{int(d["seconds"] // 60)} MINUTES</span><br>WHEN THE ROOM<br>SPOKE UP.</div>',
                    vo=f'{int(round(q["seconds"]))} seconds, with no one speaking up. {int(d["seconds"] // 60)} minutes, when the room spoke up.'),
               dict(kind='card', body='<div class="k">The question</div><div class="t m">WHAT ELSE<br>WENT THROUGH<br><span class="hl">IN THE QUIET?</span></div>',
                    vo='What else went through in the quiet?'),
               self.p.cta('transparency', 'meeting')]
        self.p.spec('samenight', 'quiet', sc, f'Two speeds, one night: {nice(date)}', notes=f'{key} items {q["n"]} vs {d["n"]}')
        self.p.specs[-1]['level'] = 2

    def plan_all(self):
        for it in self.Q:
            if it['kind'] in ('ordinance', 'resolution'): self.quietvote(it)
        for key in sorted({x['key'] for x in self.I}): self.night(key)
        for key in sorted({q['key'] for q in self.Q}): self.samenight(key)
