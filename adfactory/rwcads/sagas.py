"""Ordinance storyline templates: follow an ordinance (or companion ordinances) reading by reading.
saga-full (2-4 min), saga-cut (60-100 s), saga-trailer (~45 s), arc (companion ordinances in two lanes)."""
import os, re, json, html, datetime, collections
from .core import CFG, path
from .plan import MONTH, nice, short, TOPIC, PHRASE, counter
from .ordinances import NEXT

ORD_WORDS = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}
SPOKEN_STAGE = {'1st reading': 'First reading', '2nd reading': 'Second reading', '3rd reading': 'Third reading'}
CHECK_SRC = 'RECORD CHECKS AGAINST THE REAL WINDY CITY READING LIST · QUESTIONS, NOT FINDINGS · CONFIRM WITH THE CITY CLERK'
SRC_LIST = 'SOURCE: THE REAL WINDY CITY ORDINANCE INDEX (AGENDA PACKETS AND CAPTIONS) · CONFIRM WITH THE CITY CLERK'

def d(x): return datetime.date.fromisoformat(x)
def spoken_date(x):
    y, m, dd = map(int, x.split('-')); return f'{MONTH[m-1]} {dd}'

def headline(st):
    t, kind, tt = st['title'], st['kind'], st['terms']
    places = [w for w in tt if not re.match(r'\d', w) and w not in ('agricultural', 'residential', 'business', 'park', 'light', 'industrial',
              'medium-density', 'medium', 'density', 'mixed-use', 'community', 'subdivision', 'interstate', 'between', 'eastern', 'western', 'southern')]
    secs = re.findall(r'(?:Section|Sections|Chapter)\s+([\d.]+)', t)
    subj = re.search(r'(?:Section|Chapter)\s+[\d.]+,?\s+([A-Z][A-Za-z ]{3,40}?)(?:[,;.]| of | to |$)', t)
    runs = []
    for mm in re.finditer(r"(?:[A-Z][a-zA-Z'-]+ )*[A-Z][a-zA-Z'-]+", t):
        ph = re.sub(r"\s+(Road|Avenue|Street|Boulevard|Drive|Highway|Lane|Parkway|Way|Court|Circle|Subdivision|Ranch)$", '', mm.group(0))
        if any(w in ph.lower().split() for w in places) and ph.upper() not in [r.upper() for r in runs] and len(ph) < 30:
            runs.append(ph)
    if runs: places = [r.lower() for r in runs]
    if kind == 'Annexation' or t.lower().startswith('annexing'):
        return 'ANNEXING ' + ' &amp; '.join(x.upper() for x in places[:2]) if places else 'AN ANNEXATION'
    if kind == 'Rezoning' or 'zoning map' in t.lower():
        z = re.search(r'classification of ([A-Z]{1,3}[\w-]*)[,\s–-]+([A-Za-z -]+?)(?: for| from|,)', t)
        lab = f' TO {z.group(1).upper()}' if z else ''
        return f'REZONING {" &amp; ".join(x.upper() for x in places[:2])}{lab}' if places else 'A REZONING'
    if subj: return f'{("SEC. " + secs[0]) if secs else ""}: {subj.group(1).strip().upper()}'
    words = [w for w in tt if not re.match(r'\d', w)][:3]
    if secs: return f'SEC. {secs[0]}: {" ".join(words).upper()}' if words else f'SEC. {secs[0]}'
    t2 = re.sub(r'^(Amending|Creating|Approving and establishing|Approving|Establishing|Appropriating|Defining|Repealing and replacing)\s+', '', t)
    return ' '.join(t2.split()[:5]).rstrip(',.').upper()

def checks(st):
    """Record-check questions from the reading list itself."""
    out = []; ch = st['chapters']
    stages = collections.Counter(c['stage'] for c in ch if 'reading' in c['stage'] and c['body'] == 'City Council')
    for s, n in stages.items():
        if n > 1:
            ds = ', '.join(short(c['date']) for c in ch if c['stage'] == s and c['body'] == 'City Council')
            out.append(f'{s.upper()} AT COUNCIL LISTED {n} TIMES ({ds}). HELD OVER?')
    for a, b in zip(ch, ch[1:]):
        gap = (d(b['date']) - d(a['date'])).days
        if gap > 45: out.append(f'{gap} DAYS BETWEEN {a["stage"].upper()} ({short(a["date"])}) AND {b["stage"].upper()} ({short(b["date"])}). WHY THE PAUSE?')
    if not any(c['stage'] == '3rd reading' for c in ch): out.append('NO 3RD READING IN THE LIST YET. STILL PENDING?')
    for c in ch:
        if c['body'] != 'City Council' and c['stage'] == '3rd reading' and not any(x['stage'] == '3rd reading' and x['body'] == 'City Council' for x in ch):
            out.append(f'3RD READING LISTED AT {c["body"].upper()} ({short(c["date"])}), NOT COUNCIL. CHECK THE AGENDA.')
    return out[:4]

def timeline(st, lanes=None):
    """Animated calendar track with a dot per stop. lanes: [(label, chapters)] for companion arcs."""
    lanes = lanes or [('', st['chapters'])]
    allc = [c for _, cs in lanes for c in cs]
    t0 = d(min(c['date'] for c in allc)) - datetime.timedelta(days=10); t1 = d(max(c['date'] for c in allc)) + datetime.timedelta(days=10)
    span = (t1 - t0).days or 1; html_ = ''; k = 0
    months = ''
    m = datetime.date(t0.year, t0.month, 1)
    while m <= t1:
        x = (m - t0).days / span * 100
        if 0 <= x <= 100: months += f'<div style="position:absolute;left:{x:.1f}%;top:-34px;font:600 16px DejaVu Sans Mono;color:#64748b">{MONTH[m.month-1][:3].upper()}</div>'
        m = datetime.date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    for li, (lab, cs) in enumerate(lanes):
        y = 60 + li * 250
        html_ += (f'<div style="position:absolute;left:0;right:0;top:{y}px;height:4px;background:#334155;transform-origin:left;animation:growx 1s ease both;animation-delay:.3s"></div>')
        if lab: html_ += f'<div class="a" style="position:absolute;left:0;top:{y-58}px;font:800 20px Inter;color:#e2e8f0;letter-spacing:.06em">{lab}</div>'
        for i, c in enumerate(cs):
            x = (d(c['date']) - t0).days / span * 100; dl = 0.9 + 0.45 * k; k += 1
            col = '#fbbf24' if c['body'] == 'City Council' else '#38bdf8'
            ring = '' if c.get('anchor') is not None else 'opacity:.45;'
            up = i % 2 == 0
            html_ += (f'<div class="s" style="position:absolute;left:calc({x:.1f}% - 13px);top:{y-11}px;width:26px;height:26px;border-radius:50%;background:{col};{ring}animation-delay:{dl:.2f}s"></div>'
                      f'<div class="a" style="position:absolute;left:calc({x:.1f}% - 80px);width:160px;text-align:center;top:{y + (24 if up else -92)}px;animation-delay:{dl+.1:.2f}s">'
                      f'<div style="font:800 21px Inter;color:{col}">{c["stage"].replace(" reading", "").upper()}</div>'
                      f'<div style="font:600 17px DejaVu Sans Mono;color:#cbd5e1">{short(c["date"])}</div>'
                      f'<div style="font:600 15px Inter;color:#94a3b8">{"Council" if c["body"] == "City Council" else "Committee"}</div></div>')
    h = 60 + 250 * len(lanes)
    legend = ('<div class="a" style="margin-top:18px;font:600 20px Inter;color:#94a3b8;animation-delay:.6s">'
              '<span style="color:#fbbf24">&#9679;</span> City Council &nbsp; <span style="color:#38bdf8">&#9679;</span> Committee &nbsp; faded = no matching video found</div>')
    return f'<div style="position:relative;height:{h}px;margin-top:60px">{months}{html_}</div>{legend}', 0.9 + 0.45 * k

def attention(chs):
    lc = [c for c in chs if c.get('minutes')]
    if len(lc) < 2: return None, None
    mx = max(c['minutes'] for c in lc) * 1.15; n = len(lc); slot = 912 / n; bw = min(130, slot * .6); out = ''
    for i, c in enumerate(lc):
        h = 380 * c['minutes'] / mx; x = slot * i + (slot - bw) / 2; dl = .8 + .35 * i
        out += (f'<div class="bar {"r" if c["minutes"] == max(x["minutes"] for x in lc) else ""}" style="left:{x:.0f}px;width:{bw:.0f}px;height:{max(h,3):.0f}px;animation-delay:{dl:.2f}s"></div>'
                f'<div class="bv" style="left:{x+bw/2:.0f}px;bottom:{h+8:.0f}px;animation-delay:{dl+.3:.2f}s">{c["minutes"]:.0f} min</div>'
                f'<div class="bx" style="left:{x+bw/2:.0f}px;width:150px;margin-left:-75px">{c["stage"].replace(" reading","").upper()} {short(c["date"])}</div>')
    return f'<div class="chart sm">{out}</div>', lc

class Sagas:
    def __init__(self, planner):
        self.p = planner
        f = path('stories.jsonl')
        self.S = [json.loads(l) for l in open(f)] if os.path.exists(f) else []
        self.mom = collections.defaultdict(list)
        for m in planner.M: self.mom[m['key']].append(m)

    def clip_from(self, key, c, tag, name='On the record', maxlen=None):
        meet = self.p.bykey.get(key, {})
        end = c['end'] if not maxlen else min(c['end'], c['start'] + maxlen)
        segs = [g for g in c['segs'] if g['t0'] < end - c['start'] - 0.8]
        if not segs: return None
        return dict(kind='clip', media=key, start=c['start'], end=end, tag=tag, name=name,
                    date=f'{meet.get("body", "")} · {nice(meet["date"]) if meet else ""}', segs=segs)

    def inner(self, ch, n, avoid=(), terms=(), need_rel=False):
        """Best mined moments inside this reading's span, preferring ones that mention the ordinance's own words."""
        if not ch.get('key') or ch.get('anchor') is None: return []
        stems = [t[:5] for t in terms if len(t) >= 4]
        rel = lambda m: sum(1 for w in m['quote'].lower().split() if any(w.startswith(x) for x in stems))
        pool = [m for m in self.mom[ch['key']] if ch['start'] - 5 <= m['start'] <= ch['end'] and m['score'] > 0.9
                and len(m['quote'].split()) >= 14 and all(abs(m['start'] - a) > 20 for a in avoid)
                and self.p.used[m['id']] < 2 and m['id'] not in self.local
                and (rel(m) > 0 or (not need_rel and m['start'] - ch['anchor'] < 420))
                and not (NEXT.search(m['quote'].lower()) and rel(m) < 2)]
        pool.sort(key=lambda m: (-min(rel(m), 3), -m['score'])); out = []
        for m in pool:
            if any(abs(m['start'] - o['start']) < 25 for o in out): continue
            out.append(m); self.p.used[m['id']] += 1; self.local.add(m['id'])
            if len(out) == n: break
        return sorted(out, key=lambda m: m['start'])

    def chapter_card(self, st, i, c, total):
        top = sorted((c.get('counts') or {}).items(), key=lambda kv: -kv[1])[:3]
        chips = ''.join(f'<div class="a" style="animation-delay:{1.2+.3*j:.1f}s;display:inline-block;margin:0 14px 14px 0;padding:8px 16px;border:2px solid #334155;font:700 26px Inter">'
                        f'{PHRASE[k]} <span class="am">&times;{v}</span></div>' for j, (k, v) in enumerate(top))
        if c.get('amend'):
            chips += (f'<div class="a" style="animation-delay:{1.2+.3*len(top):.1f}s;display:inline-block;margin:0 14px 14px 0;padding:8px 16px;border:2px solid #e11d2a;font:700 26px Inter">'
                      f'POSTPONE / AMEND / REFER <span class="rd">&times;{c["amend"]}</span></div>')
        mins = f'&asymp; {max(1, round(c["minutes"]))} MIN ON THE ITEM' if c.get('minutes') else 'NO MATCHING VIDEO FOUND'
        vo = f'{SPOKEN_STAGE.get(c["stage"], "Stop " + ORD_WORDS.get(i + 1, str(i + 1)))}. {c["body"]}, {spoken_date(c["date"])}.'
        if c.get('minutes'):
            mm = max(1, round(c['minutes'])); vo += f' About {mm} minute{"s" if mm != 1 else ""} on the record.'
        if top: vo += f' Heard most: {top[0][0].replace("_", " ")}.'
        if c.get('amend', 0) >= 2: vo += f' Talk of postponing, amending or referring it: {c["amend"]} times.'
        return dict(kind='anim', body=f'<div class="sec a">CHAPTER {i+1} OF {total}</div><div class="t s" style="font-size:150px">{c["stage"].upper().replace(" READING", "<br>READING")}</div>'
                    f'<div class="lbl a" style="animation-delay:.5s;font-size:36px;margin-top:10px">{c["body"]} &middot; {nice(c["date"])}</div>'
                    f'<div class="t xs a am" style="animation-delay:.9s;margin:26px 0 22px">{mins}</div>{chips}',
                    vo=vo, src='MINUTES ESTIMATED FROM CAPTIONS (ITEM CALLED TO MOTION OR NEXT ITEM) · PHRASE COUNTS WITHIN THE ITEM · MACHINE CAPTIONS', tail=0.6)

    def opener(self, st, lanes=None):
        hl = headline(st); n = sum(len(cs) for _, cs in lanes) if lanes else len(st['chapters'])
        days = (d(st['last']) - d(st['first'])).days
        tl, t_end = timeline(st, lanes)
        vo = (f'{hl.replace("&amp;", "and").title()}. {n} stops on the record over {days} days. ' +
              ' '.join(f'{SPOKEN_STAGE.get(c["stage"], "A stop")} at {"council" if c["body"] == "City Council" else "committee"}, {spoken_date(c["date"])}.' for c in st['chapters'][:6]))
        return dict(kind='anim', body=f'<div class="k a">The life of an ordinance &middot; {html.escape(st["kind"])}</div>'
                    f'<div class="t m a" style="animation-delay:.15s">{hl}</div>'
                    f'<div class="by a" style="animation-delay:.4s;font-size:22px;line-height:1.35">{html.escape(st["title"][:170])}{"..." if len(st["title"]) > 170 else ""}</div>{tl}',
                    vo=vo, src=SRC_LIST, tail=max(1.0, t_end - 6))

    def attention_card(self, st):
        bars, lc = attention(st['chapters'])
        if not bars: return None
        a, b = lc[0], max(lc, key=lambda c: c['minutes'])
        sp = lambda c: SPOKEN_STAGE.get(c['stage'], 'first stop').lower()
        mn = lambda c: f'{max(1, round(c["minutes"]))} minute{"s" if max(1, round(c["minutes"])) != 1 else ""}'
        vo = (f'Time on the item, reading by reading. {mn(a)} at the {sp(a)}'
              + (f', up to {mn(b)} on {spoken_date(b["date"])}.' if b is not a else '.'))
        return dict(kind='anim', body=f'<div class="k a">How long the room spent on it</div><div class="t s a" style="margin-bottom:20px">THE ATTENTION CURVE</div>{bars}',
                    vo=vo, src='MINUTES ESTIMATED FROM CAPTIONS: ITEM CALLED TO MOTION OR NEXT ITEM · MACHINE CAPTIONS', tail=1.0)

    def checks_card(self, st):
        cs = checks(st)
        if not cs: return None
        rows = ''.join(f'<div class="a" style="animation-delay:{.6+.5*i:.1f}s;display:flex;gap:18px;margin:0 0 22px"><div style="font:400 44px Anton;color:#e11d2a">?</div>'
                       f'<div style="font:700 32px Inter;line-height:1.3">{x}</div></div>' for i, x in enumerate(cs))
        vo = 'Record checks. ' + ' '.join(x.capitalize().replace('?', '?') for x in cs)
        return dict(kind='anim', body=f'<div class="k a">Record checks</div><div class="t s a" style="margin-bottom:34px">WHAT THE LIST RAISES</div>{rows}',
                    vo=re.sub(r'\b(\d+)(ST|ND|RD) READING', lambda m: {'1': 'first', '2': 'second', '3': 'third'}[m.group(1)] + ' reading', vo, flags=re.I),
                    src=CHECK_SRC, tail=1.2)

    def question(self, st):
        k = st['kind'].lower(); t = st['title'].lower()
        if 'annex' in k or t.startswith('annexing'): q, v = 'WHOSE WATER.<br>WHOSE ROADS.<br><span class="hl">WHOSE RULES.</span>', 'Whose water. Whose roads. Whose rules.'
        elif 'zoning' in t or 'rezon' in k: q, v = 'WHAT GETS BUILT,<br>AND <span class="hl">FOR WHOM?</span>', 'What gets built, and for whom?'
        elif 'appropriat' in t or 'fee' in t or 'rate' in t or 'fiscal' in k: q, v = 'WHO PAYS,<br>AND <span class="hl">HOW MUCH?</span>', 'Who pays, and how much?'
        else: q, v = 'WHO DOES<br>THIS RULE<br><span class="hl">REACH?</span>', 'Who does this rule reach?'
        return dict(kind='card', body=f'<div class="k">Before the final vote</div><div class="t m">{q}</div>', vo=f'Before the final vote, ask: {v}')

    def outcome(self, st):
        last = [c for c in st['chapters'] if c.get('clips')]
        for c in reversed(last):
            v = [x for x in c['clips'] if x['role'] == 'vote']
            if v: return self.clip_from(c['key'], v[0], 'THE MOTION, <span class="hl">AS HEARD</span>')
        return None

    def cta(self, st, mode=None):
        mode = mode or self.p.rng.choice(['call', 'meeting'])
        ask = 'Ask for the final text, and the vote record, before third reading.'
        if mode == 'call':
            return dict(kind='card', body=f'<div class="k">Call {CFG["contact_name"]}</div><div class="cta" style="font-size:78px">ASK FOR THE FINAL TEXT<br><span class="hl">AND THE VOTE RECORD.</span></div>'
                        f'<div class="ph">{CFG["contact_phone"]}</div><div class="em">{CFG["contact_email"]}</div>',
                        vo=f'Call {CFG["contact_name"]} at {CFG["contact_phone_spoken"]}. {ask}', tail=1.2)
        return self.p.cta('growth', 'meeting')

    # ------------------------------------------------ templates
    def saga(self, st, variant):
        self.local = set()
        chs = st['chapters']; loc = [c for c in chs if c.get('anchor') is not None]
        sc = [self.opener(st)]
        for i, c in enumerate(chs):
            if variant == 'trailer': break
            if c.get('anchor') is None: continue
            sc.append(self.chapter_card(st, i, c, len(chs)))
            if c.get('anchor') is None: continue
            title = [x for x in c.get('clips', []) if x['role'] == 'title']
            if title and (variant == 'full' or i == 0):
                cl = self.clip_from(c['key'], title[0], f'{c["stage"].upper()}: <span class="hl">THE ITEM IS CALLED</span>', maxlen=12)
                if cl: sc.append(cl)
            for m in self.inner(c, 2 if variant == 'full' else 1, avoid=[c['anchor']] + ([c['vote']] if c.get('vote') else []), terms=st['terms']):
                sc.append(self.p.clip(m, f'{c["stage"].upper()}: <span class="hl">ON THE RECORD</span>'))
        if variant == 'trailer':
            best = []
            for c in loc: best += self.inner(c, 1, avoid=[c['anchor']], terms=st['terms'], need_rel=True)
            if best: sc.append(self.p.clip(max(best, key=lambda m: m['score']), 'FROM THE <span class="hl">RECORD</span>'))
        a = self.attention_card(st)
        if a and variant != 'trailer': sc.append(a)
        o = self.outcome(st)
        if o and variant != 'trailer': sc.append(o)
        k = self.checks_card(st)
        if k: sc.append(k)
        sc += [self.question(st), self.cta(st, 'meeting' if variant == 'trailer' else None)]
        clips = sum(1 for s in sc if s['kind'] == 'clip')
        if clips == 0: return
        self.p.spec(f'saga{variant}', 'ordinance', sc, f'The life of an ordinance: {headline(st).replace("&amp;", "&").title()}',
                    notes=f'{st["slug"]} · {len(chs)} stops · {st["first"]} to {st["last"]}')

    def arcs(self):
        """Companion ordinances (e.g. annexation + its zoning) moving together: two-lane storyline."""
        out, used = [], set()
        for i, a in enumerate(self.S):
            for b in self.S[i + 1:]:
                if a['slug'] in used or b['slug'] in used: continue
                pa = {w for w in a['terms'] if not re.match(r'\d', w)}; pb = {w for w in b['terms'] if not re.match(r'\d', w)}
                same = {c['date'] for c in a['chapters']} & {c['date'] for c in b['chapters']}
                if len(pa & pb) >= 2 and len(same) >= 2 and a['kind'] != b['kind']:
                    out.append((a, b)); used |= {a['slug'], b['slug']}
        return out

    def arc(self, a, b):
        self.local = set()
        la = 'ANNEXATION' if 'annex' in a['title'].lower() else headline(a)[:28]; lb = 'ZONING' if 'zoning' in b['title'].lower() else headline(b)[:28]
        merged = dict(a, chapters=sorted(a['chapters'] + b['chapters'], key=lambda c: c['date']),
                      first=min(a['first'], b['first']), last=max(a['last'], b['last']))
        op = self.opener(merged, lanes=[(la, a['chapters']), (lb, b['chapters'])])
        op['vo'] = (f'Two ordinances, one piece of land. {headline(a).replace("&amp;", "and").title()}, and its companion, '
                    f'{headline(b).replace("&amp;", "and").title()}. They moved together, stop by stop.')
        sc = [op]
        for c in sorted([c for c in a['chapters'] + b['chapters'] if c.get('anchor') is not None], key=lambda c: (c['date'], c['anchor']))[:6]:
            for m in self.inner(c, 1, avoid=[c['anchor']], terms=(a if c in a['chapters'] else b)['terms']):
                sc.append(self.p.clip(m, f'{short(c["date"])} &middot; {c["stage"].upper()}: <span class="hl">{("ANNEX" if c in a["chapters"] else "ZONING")}</span>'))
        for st in (a, b):
            k = self.checks_card(st)
            if k: sc.append(k); break
        sc += [self.question(a), self.cta(a)]
        if sum(1 for s in sc if s['kind'] == 'clip') < 2: return
        self.p.spec('arc', 'ordinance', sc, f'Companion ordinances: {headline(a).replace("&amp;", "&").title()}',
                    notes=f'{a["slug"]} + {b["slug"]}')

    def plan_all(self, variants=('full', 'cut', 'trailer')):
        for st in self.S:
            for v in variants: self.saga(st, v)
        for a, b in self.arcs(): self.arc(a, b)
