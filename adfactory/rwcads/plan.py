"""Turn mined moments + stats into hundreds of ad specs across templates, lengths and complexity levels.
Every number shown is computed from the caption index; every clip is labelled machine captions;
officials are named only from data/verified_moments.json."""
import json, random, datetime, collections, html, os
from .core import CFG, ROOT, path
from . import mine

MONTH = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
def nice(d):
    y, m, dd = map(int, d.split('-')); return f'{MONTH[m-1]} {dd}, {y}'
def short(d):
    y, m, dd = map(int, d.split('-')); return f'{m}/{dd}'

TOPIC = {  # title, question card, ask, spoken topic, patterns
 'clock':        ('YOUR TIME<br>IS UP', 'WHO SPEAKS<br>WITHOUT<br><span class="hl">THE CLOCK?</span>', 'Ask who gets more than three minutes, and why.', 'the three-minute clock', ['time_up']),
 'order':        ('POINT<br>OF ORDER', 'KEEPING ORDER,<br>OR <span class="hl">ENDING<br>TESTIMONY?</span>', 'Ask them to run it by the book.', 'points of order', ['point_of_order', 'out_of_order']),
 'data_centers': ('DATA<br>CENTERS', 'WHO DECIDES,<br>AND <span class="hl">WHO PAYS?</span>', 'Ask for the full build-out numbers, in writing.', 'data centers', ['data_center']),
 'water':        ('THE WATER<br>QUESTION', 'HOW MUCH,<br>FROM WHERE,<br><span class="hl">AT PEAK?</span>', 'Ask for the peak-day water number, in writing.', 'water', ['water']),
 'annexation':   ('ANNEXATION<br>NATION', 'WHOSE WATER.<br>WHOSE ROADS.<br><span class="hl">WHOSE RULES.</span>', 'Ask before the next annexation is final.', 'annexation', ['annex']),
 'money':        ('WHO<br>PAYS?', 'FOLLOW<br>THE <span class="hl">MONEY.</span>', 'Ask where the money goes.', 'taxes, rates and budgets', ['rates_taxes', 'budget']),
 'transparency': ('IN THE<br>OPEN?', 'WHAT HAPPENS<br><span class="hl">BEHIND<br>CLOSED DOORS?</span>', 'Ask for the records.', 'transparency', ['transparency']),
 'legal':        ('IS IT<br>LEGAL?', 'SHOW US<br>THE <span class="hl">LAW.</span>', 'Ask for the legal basis, in writing.', 'legal questions', ['legal']),
 'housing':      ('CAN YOU<br>AFFORD IT?', 'WHO CAN STILL<br><span class="hl">AFFORD</span><br>CHEYENNE?', 'Ask what the plan is for housing costs.', 'housing', ['housing']),
 'roads':        ('ROADS &amp;<br>TRAFFIC', 'WHO FIXES<br><span class="hl">THE ROADS?</span>', 'Ask when your street gets fixed.', 'roads and traffic', ['roads']),
 'safety':       ('PUBLIC<br>SAFETY', 'IS THE CITY<br><span class="hl">READY?</span>', 'Ask what public safety is getting.', 'public safety', ['safety']),
 'growth':       ('GROWTH<br>AT WHAT COST?', 'GROWTH<br>FOR <span class="hl">WHOM?</span>', 'Ask who growth is for.', 'growth and development', ['growth']),
}
PHRASE = {'time_up': '"YOUR TIME IS UP"', 'point_of_order': '"POINT OF ORDER"', 'out_of_order': '"OUT OF ORDER"', 'data_center': '"DATA CENTER"',
          'annex': '"ANNEX"', 'water': 'WATER WORDS', 'rates_taxes': 'TAX &amp; RATE WORDS', 'budget': 'BUDGET WORDS', 'transparency': 'OPENNESS WORDS',
          'legal': 'LEGAL WORDS', 'housing': 'HOUSING WORDS', 'roads': 'ROAD WORDS', 'safety': 'SAFETY WORDS', 'growth': 'GROWTH WORDS'}
PHRASE_SPOKEN = {'time_up': 'your time is up', 'point_of_order': 'point of order', 'out_of_order': 'out of order', 'data_center': 'data center', 'annex': 'annex',
                 'water': 'water words like aquifer, gallons and wells', 'rates_taxes': 'taxes and rates', 'budget': 'budget words', 'transparency': 'transparency and public records',
                 'legal': 'legal words like lawsuit and due process', 'housing': 'housing and affordability', 'roads': 'roads and traffic', 'safety': 'public safety', 'growth': 'growth and development'}
NAT = CFG['national']
IDX = lambda n, body: f'SOURCE: THE REAL WINDY CITY CAPTION INDEX · {n} {body.upper()} MEETINGS · MACHINE CAPTIONS · EXACT-PHRASE COUNTS'

def counter(el, to, t0, t1):
    return f"{{let p=Math.min(1,Math.max(0,(t-{t0})/({t1}-{t0})));p=1-Math.pow(1-p,3);document.getElementById('{el}').textContent=Math.round({to}*p).toLocaleString('en-US');}}"

class Planner:
    def __init__(self, seed=7):
        self.rng = random.Random(seed)
        self.M, self.S = mine.load()
        self.V = json.load(open(os.path.join(ROOT, 'data', 'verified_moments.json')))
        self.used = collections.Counter()
        self.bykey = {s['key']: s for s in self.S}
        self.by_topic = collections.defaultdict(list)
        for m in self.M:
            if m['score'] > 1.2: self.by_topic[m['topic']].append(m)
        for v in self.by_topic.values(): v.sort(key=lambda m: -m['score'])

    # ---------- helpers
    def pick(self, topic, n, distinct_meetings=True, key=None, body=None):
        pool = [m for m in self.by_topic[topic] if (not key or m['key'] == key) and (not body or m['body'] == body) and self.used[m['id']] < 2]
        pool = pool[:max(n * 8, 30)]; self.rng.shuffle(pool); pool.sort(key=lambda m: self.used[m['id']])
        out, seen = [], set()
        for m in pool:
            if distinct_meetings and m['key'] in seen: continue
            out.append(m); seen.add(m['key']); self.used[m['id']] += 1
            if len(out) == n: break
        return sorted(out, key=lambda m: (m['date'], m['start']))

    def clip(self, m, tag=None):
        t = tag or self.rng.choice([f'{short(m["date"])}: <span class="hl">{TOPIC[m["topic"]][0].replace("<br>", " ")}</span>',
                                    f'ON THE <span class="hl">RECORD</span>', f'{m["body"].upper()}', f'{MONTH[int(m["date"][5:7])-1].upper()} {int(m["date"][8:])}'])
        return dict(kind='clip', media=m['key'], start=m['start'], end=m['end'], tag=t, name='On the record',
                    date=f'{m["body"]} · {nice(m["date"])}', segs=m['segs'])

    def vclip(self, v):
        segs = [dict(t0=t, text=x) for t, x in v['segs']]
        k = self.bykey.get(v['key'], {}); date = k.get('date', '')
        return dict(kind='clip', media=v['key'], start=v['start'], end=v['end'], tag=v['tag'], name=v['name'],
                    date=f'{k.get("body", "City Council")} · {nice(date) if date else ""}', segs=segs, bw=True)

    def stats_for(self, pats, body='City Council', year='2026'):
        rows = sorted([s for s in self.S if s['body'] == body and s['date'].startswith(year)], key=lambda s: s['date'])
        per = [sum(s['counts'].get(p, 0) for p in pats) for s in rows]
        return rows, per

    def title(self, topic, vo=None, kick=None):
        t = TOPIC[topic]
        kick = kick or self.rng.choice([f'{CFG["city"]} &middot; on the record', 'The Real Windy City', f'{CFG["city"]} public meetings &middot; 2026'])
        vo = vo or self.rng.choice([f"{CFG['city']}. {t[3].capitalize()}. Here's what was said, on the record.",
                                    f"What does {CFG['city']} city government say about {t[3]}? Let the record speak.",
                                    f"{t[3].capitalize()}. Straight from {CFG['city']}'s public meetings."])
        return dict(kind='card', body=f'<div class="k">{kick}</div><div class="t" style="font-size:150px">{t[0]}</div>', vo=vo)

    def question(self, topic):
        t = TOPIC[topic]
        return dict(kind='card', body=f'<div class="k">The question</div><div class="t m">{t[1]}</div>',
                    vo=self.rng.choice(['So here is the question.', 'The record raises a question.', 'Which leaves one question.']) + ' ' + t[1].replace('<br>', ' ').replace('<span class="hl">', '').replace('</span>', '').capitalize().replace('?', '?'))

    def cta(self, topic, mode=None):
        t = TOPIC[topic]; mode = mode or self.rng.choice(['call', 'meeting'])
        if mode == 'call':
            return dict(kind='card', body=f'<div class="k">Call {CFG["contact_name"]}</div><div class="cta" style="font-size:84px">{html.escape(t[2])}</div>'
                        f'<div class="ph">{CFG["contact_phone"]}</div><div class="em">{CFG["contact_email"]}</div>',
                        vo=f'Call {CFG["contact_name"]} at {CFG["contact_phone_spoken"]}. {t[2]}', tail=1.2)
        return dict(kind='card', body=f'<div class="k">Next City Council meeting</div><div class="cta">{CFG["next_meeting"].replace(" · ", "<br><span class=hl>")}</span></div>'
                    f'<div class="em">{CFG["next_meeting_place"]}</div>',
                    vo=f'Next council meeting: {CFG["next_meeting_spoken"]} Be there.', tail=1.2)

    def spec(self, tpl, topic, scenes, title, notes=''):
        sid = f'{tpl}-{topic}-{len(self.specs):04d}'
        clips = [s for s in scenes if s['kind'] in ('clip', 'vs')]
        n = len(clips)
        post = (f'{title}. {n} moment{"s" if n != 1 else ""} from {CFG["city"]} public meetings, straight from the record. '
                f'Watch the full meetings and decide for yourself: {CFG["facebook_url"]} '
                f'#{CFG["city"]} #Wyoming #LocalGovernment #PublicRecord\n(Quotes are machine captions; speakers are not identified unless confirmed.)')
        quotes = []
        for s in scenes:
            for c in ([s] if s['kind'] == 'clip' else [s.get('top'), s.get('bot')] if s['kind'] == 'vs' else []):
                quotes.append(f'{c["media"]} {c["start"]:.1f}-{c["end"]:.1f}: ' + ' / '.join(g['text'] for g in c['segs']))
        self.specs.append(dict(id=sid, template=tpl, topic=topic, title=title, post_text=post, review=quotes, notes=notes, scenes=scenes + [dict(kind='end')]))

    # ---------- templates
    def t_montage(self, topic, n):
        ms = self.pick(topic, n)
        if len(ms) < max(1, n - 1): return
        sc = [self.title(topic)]
        if n >= 3 and topic in ('clock', 'order', 'data_centers', 'water', 'annexation'):
            sc.append(self.stat_counter(TOPIC[topic][4]))
        sc += [self.clip(m) for m in ms]
        sc += [self.question(topic), self.cta(topic)]
        self.spec('montage', topic, sc, TOPIC[topic][0].replace('<br>', ' ').replace('&amp;', '&').title())

    def stat_counter(self, pats, body='City Council'):
        rows, per = self.stats_for(pats, body)
        tot = sum(per); hit = sum(1 for x in per if x)
        nm = ' &amp; '.join(PHRASE[p] for p in pats)
        return dict(kind='anim', body=f'<div class="k a">{nm}, said on the record</div>'
                    f'<div class="row a" style="animation-delay:.2s"><div class="num" id="c1">0</div><div class="lbl">times in {len(rows)} {body}<br>meetings this year</div></div>'
                    f'<div class="row a" style="animation-delay:1.6s"><div class="num rd">{hit}</div><div class="lbl">of {len(rows)} meetings<br>had at least one</div></div>',
                    vo=f'{" and ".join(PHRASE_SPOKEN[p] for p in pats).capitalize()}: {tot} times in this year\'s {body} captions. In {hit} of {len(rows)} meetings.',
                    src=IDX(len(rows), body), js=counter('c1', tot, 0.3, 2.0))

    def t_year_chart(self, topic, body='City Council'):
        pats = TOPIC[topic][4]; rows, per = self.stats_for(pats, body)
        if len(rows) < 6 or sum(per) < 10: return
        mx = max(per) * 1.12 or 1; n = len(per); slot = 912 / n; bw = slot * 0.62
        peaks = sorted(range(n), key=lambda i: -per[i])[:3]; bars = ''
        for i, v in enumerate(per):
            h = 520 * v / mx; x = slot * i + (slot - bw) / 2; dl = 1.2 + 0.1 * i
            bars += f'<div class="bar {"r" if i in peaks else ""}" style="left:{x:.0f}px;width:{bw:.0f}px;height:{max(h,2):.0f}px;animation-delay:{dl:.2f}s"></div>'
            if i in peaks: bars += f'<div class="bv" style="left:{x+bw/2:.0f}px;bottom:{h+8:.0f}px;animation-delay:{dl+.4:.2f}s">{v}</div>'
            if i % max(1, n // 6) == 0 or i in peaks: bars += f'<div class="bx" style="left:{x+bw/2:.0f}px">{short(rows[i]["date"])}</div>'
        hours = sum(r['hours'] for r in rows); top = rows[peaks[0]]
        nm = ' &amp; '.join(PHRASE[p] for p in pats)
        sc = [dict(kind='anim', body=f'<div class="k a">{nm} &middot; every {body} meeting, {top["date"][:4]}</div>'
                   f'<div class="row a" style="animation-delay:.2s"><div class="num" id="c1">0</div><div class="lbl">mentions in {hours:.0f} hours<br>of meetings</div></div>'
                   f'<div class="chart">{bars}</div>',
                   vo=f'We counted {PHRASE_SPOKEN[pats[0]] if len(pats)==1 else TOPIC[topic][3]} in every {body} meeting this year. {sum(per)} mentions, in {hours:.0f} hours of meetings. '
                      f'The peak: {nice(top["date"])}, with {per[peaks[0]]}.',
                   src=IDX(len(rows), body), js=counter('c1', sum(per), 0.3, 3.0), tail=1.3)]
        for i in sorted(peaks[:2], key=lambda i: rows[i]['date']):
            ms = self.pick(topic, 1, key=rows[i]['key'])
            sc += [self.clip(m, f'PEAK: <span class="hl">{short(m["date"])}</span>') for m in ms]
        sc += [self.question(topic), self.cta(topic)]
        self.spec('yearchart', topic, sc, f'{TOPIC[topic][3].capitalize()}, by the numbers')

    def t_compare(self, pat):
        rows, per = self.stats_for([pat]); hit = round(100 * sum(1 for x in per if x) / max(1, len(rows))); nat = NAT.get(pat)
        if nat is None or not rows: return
        topic = mine.PATTERNS[pat][1]
        bar = lambda lab, v, c, dl: (f'<div class="a" style="animation-delay:{dl}s;margin-top:28px"><div class="lbl">{lab}</div>'
                                     f'<div style="display:flex;align-items:center;gap:18px;margin-top:8px"><div class="gt" style="flex:1;height:54px"><div class="gb {c}" style="width:{v}%;animation-delay:{dl+.2}s"></div></div>'
                                     f'<div style="font:400 64px Anton;width:150px" class="{"rd" if c=="r" else "gy"}">{v}</div></div></div>')
        sc = [self.title(topic), dict(kind='anim', body=f'<div class="k a">Meetings where {PHRASE[pat]} came up, per 100</div>'
                   + bar(f'{CFG["city"]} City Council, 2026', hit, 'r', .4) + bar('Long council meetings elsewhere in the U.S.', nat, 'g', 1.4),
                   vo=f'{PHRASE_SPOKEN[pat].capitalize()}. It came up in {hit} of every hundred {CFG["city"]} council meetings this year. At long council meetings elsewhere in the country: {nat}.',
                   src=IDX(len(rows), 'City Council') + ' · U.S.: 9,059 COUNCIL MEETINGS OF 3+ HOURS')]
        sc += [self.clip(m) for m in self.pick(topic, self.rng.choice([1, 2, 3]))]
        sc += [self.question(topic), self.cta(topic)]
        self.spec('compare', topic, sc, f'{CFG["city"]} vs. the country: {PHRASE[pat].strip(chr(34)).title()}')

    def t_recap(self, s):
        moms = [m for m in self.M if m['key'] == s['key'] and m['score'] > 1.2]
        if len(moms) < 3: return
        counts = sorted(((sum(s['counts'].get(p, 0) for p in TOPIC[t][4]), t) for t in TOPIC if t != 'growth'), reverse=True)[:5]
        if counts[0][0] < 3: return
        mx = counts[0][0]; rows = ''
        for i, (c, t) in enumerate(counts):
            rows += (f'<div class="gr a" style="animation-delay:{.5+i*.3:.1f}s;grid-template-columns:260px 1fr 90px;font-size:26px"><div>{TOPIC[t][3].capitalize()}</div>'
                     f'<div class="gt" style="height:40px"><div class="gb {"r" if i==0 else ""}" style="width:{100*c/mx:.0f}%;animation-delay:{.7+i*.3:.1f}s"></div></div><div style="text-align:right;font:400 44px Anton">{c}</div></div>')
        sc = [dict(kind='anim', body=f'<div class="k a">{s["body"]} &middot; {nice(s["date"])} &middot; {s["hours"]:.1f} hours</div>'
                   f'<div class="t s a" style="margin-bottom:30px">WHAT CAME UP</div>{rows}',
                   vo=f'{s["body"]}, {nice(s["date"])}. {s["hours"]:.1f} hours on the record. Here is what came up most: {TOPIC[counts[0][1]][3]}, mentioned {counts[0][0]} times.',
                   src=f'SOURCE: THE REAL WINDY CITY CAPTION INDEX · MACHINE CAPTIONS · EXACT-PHRASE COUNTS FOR THIS MEETING', tail=1.2)]
        best = sorted(moms, key=lambda m: -m['score']); seen = set(); pick = []
        for m in best:
            if m['topic'] in seen or self.used[m['id']] >= 2 or any(abs(m['start'] - p['start']) < 30 for p in pick): continue
            pick.append(m); seen.add(m['topic']); self.used[m['id']] += 1
            if len(pick) == self.rng.choice([2, 3, 4]): break
        sc += [self.clip(m) for m in sorted(pick, key=lambda m: m['start'])]
        sc.append(dict(kind='card', body=f'<div class="k">Watch the whole meeting</div><div class="t m">{s["hours"]:.1f} HOURS.<br><span class="hl">YOUR CITY.</span></div>',
                       vo=f'That was {s["hours"]:.1f} hours of your city government. Watch the whole meeting, then decide.'))
        self.spec('recap', counts[0][1], sc, f'{s["body"]}, {nice(s["date"])}: the recap')

    def t_voice(self, topic):
        ms = self.pick(topic, self.rng.choice([1, 2]))
        if not ms: return
        sc = [dict(kind='anim', body=f'<div class="k a">The Real Windy City</div><div class="t a" style="font-size:150px">IN THEIR<br><span class="hl">OWN WORDS</span></div>'
                   f'<div class="lbl a" style="animation-delay:1s;margin-top:20px">{TOPIC[topic][3].capitalize()}, at {CFG["city"]}\'s public meetings.</div>',
                   vo=f'In their own words. {TOPIC[topic][3].capitalize()}, at {CFG["city"]}\'s public meetings.')]
        sc += [self.clip(m, 'IN THEIR <span class="hl">OWN WORDS</span>') for m in ms]
        sc.append(dict(kind='card', body=f'<div class="k">Your turn</div><div class="t m">WHAT WOULD<br><span class="hl">YOU</span> SAY?</div><div class="em">{CFG["next_meeting"]} &middot; public comment is open to all</div>',
                       vo=f'What would you say? Public comment is open to everyone. Next council meeting: {CFG["next_meeting_spoken"]}'))
        self.spec('voice', topic, sc, f'In their own words: {TOPIC[topic][3]}')

    def t_then_now(self, topic):
        pool = [m for m in self.by_topic[topic] if self.used[m['id']] < 2]
        if len(pool) < 4: return
        early = sorted(pool, key=lambda m: m['date'])[:12]; late = sorted(pool, key=lambda m: m['date'])[-12:]
        a = max(early, key=lambda m: m['score']); b = max(late, key=lambda m: m['score'])
        if a['date'][:7] == b['date'][:7]: return
        self.used[a['id']] += 1; self.used[b['id']] += 1
        cut = lambda m: dict(media=m['key'], start=m['start'], end=min(m['end'], m['start'] + 14), label=f'{MONTH[int(m["date"][5:7])-1]} {int(m["date"][8:])}',
                             date=f'{m["body"]} · {m["date"][:4]}', segs=[g for g in m['segs'] if g['t0'] < 13])
        head = f'{MONTH[int(a["date"][5:7])-1][:3].upper()} <span class="hl">VS.</span> {MONTH[int(b["date"][5:7])-1][:3].upper()}: {TOPIC[topic][0].replace("<br>", " ")}'
        sc = [self.title(topic, vo=f'{TOPIC[topic][3].capitalize()}. Then, and now.'), dict(kind='vs', head=head, top=cut(a), bot=cut(b)),
              self.question(topic), self.cta(topic)]
        self.spec('thennow', topic, sc, f'{TOPIC[topic][3].capitalize()}: then and now')

    def t_teaser(self, topic):
        ms = self.pick(topic, 1)
        if not ms: return
        m = ms[0]
        sc = [self.clip(m), dict(kind='card', body=f'<div class="t m">{TOPIC[topic][1]}</div>', vo=TOPIC[topic][2])]
        self.spec('teaser', topic, sc, f'{TOPIC[topic][3].capitalize()}, in 20 seconds')

    def t_spotlight(self, v):
        topic = v['topic']; sc = []
        sc.append(self.vclip(v))
        if v.get('pull'):
            sc.append(dict(kind='freeze', media=v['key'], start=v['start'], end=v['end'], t=v['freeze_t'], fx=v.get('fx', .5),
                           body=f'<div class="t">"{v["pull"]}"</div><div class="by">{v["name"]}</div>', vo=v['pull_vo']))
        if topic in ('water', 'data_centers'):
            f = self.rng.choice(self.V['facts'])
            sc.append(dict(kind='card', body=f'<div class="k">On the record</div><div class="q s">{html.escape(f["text"])}</div>', vo=f['text'].replace('BOPU', 'the water utility'), src=f'SOURCE: {f["source"]}'))
        sc += [self.clip(m) for m in self.pick(topic, self.rng.choice([1, 2]))]
        sc += [self.question(topic), self.cta(topic, 'call')]
        self.spec('spotlight', topic, sc, f'{v["name"].split(",")[0]} on {TOPIC[topic][3]}')

    def t_clock(self):
        ms = self.pick('clock', self.rng.choice([3, 4, 5, 6]))
        if len(ms) < 2: return
        sc = [dict(kind='card', body='<div class="num" style="font-size:330px">3:00</div><div class="t s">That\'s what you get.</div>',
                   vo=self.rng.choice([f'In {CFG["city"]}, you get three minutes.', 'Three minutes. That is your time at the microphone.']), tick=True, tail=1.0)]
        sc += [self.clip(m, 'YOUR TIME <span class="hl">IS UP</span>') for m in ms]
        if self.rng.random() < .6: sc.insert(1, self.stat_counter(['time_up']))
        sc += [self.question('clock'), self.cta('clock')]
        self.spec('clock', 'clock', sc, 'Your time is up')

    # ---------- run
    def plan(self, n=300, sagas=True):
        self.specs = []
        topics = [t for t in TOPIC if len(self.by_topic[t]) >= 3]
        council = [s for s in self.S if s['body'] == 'City Council']
        recaps = sorted(self.S, key=lambda s: -s['hours']); ri = 0
        jobs = []
        if sagas:
            from .sagas import Sagas
            Sagas(self).plan_all()
            from .quiet import Quiet
            Quiet(self).plan_all()
            try:
                from . import investigations
                for fn in investigations.ALL: self.specs.append(fn())
            except Exception as e: print('investigations skipped:', e)
            try:
                from . import dais
                self.specs += dais.plan_all()
            except Exception as e: print('dais skipped:', e)
        for v in self.V['moments']: jobs.append(('spotlight', v))
        for p in NAT:
            if not p.startswith('_'): jobs.append(('compare', p))
        weights = [('montage', 30), ('yearchart', 10), ('recap', 18), ('voice', 14), ('thennow', 10), ('teaser', 12), ('clock', 6)]
        bag = [w for w, k in weights for _ in range(k)]
        tries = 0
        while len(self.specs) + len(jobs) < n and tries < n * 6:  # ordinance storylines come first, then the rest
            tries += 1; kind = self.rng.choice(bag); t = self.rng.choice(topics)
            jobs.append((kind, t if kind not in ('recap',) else None))
        for kind, arg in jobs:
            if len(self.specs) >= n: break
            if kind == 'spotlight': self.t_spotlight(arg)
            elif kind == 'compare': self.t_compare(arg)
            elif kind == 'montage': self.t_montage(arg, self.rng.choice([2, 3, 3, 4, 5, 6]))
            elif kind == 'yearchart': self.t_year_chart(arg, self.rng.choice(['City Council', 'City Council', 'Public Services Committee', 'Finance Committee']))
            elif kind == 'recap':
                if ri < len(recaps): self.t_recap(recaps[ri]); ri += 1
            elif kind == 'voice': self.t_voice(arg)
            elif kind == 'thennow': self.t_then_now(arg)
            elif kind == 'teaser': self.t_teaser(arg)
            elif kind == 'clock': self.t_clock()
        LEVEL = {'teaser': 1, 'sagatrailer': 1, 'clock': 2, 'montage': 2, 'compare': 2, 'voice': 2, 'thennow': 2, 'spotlight': 2, 'sagacut': 2,
                 'quietvote': 2, 'yearchart': 3, 'recap': 3, 'sagafull': 3, 'arc': 3, 'night': 3, 'investigation': 3,
                 'samenight': 2, 'exchange': 1, 'dais_night': 2, 'dais_type': 2, 'dais_year': 3, 'our_show': 3}
        for s in self.specs: s.setdefault('level', LEVEL.get(s['template'], 2))
        with open(path('specs.jsonl'), 'w') as f:
            for s in self.specs: f.write(json.dumps(s) + '\n')
        print(f'planned {len(self.specs)} specs:', collections.Counter(s['template'] for s in self.specs))
        return self.specs

if __name__ == '__main__':
    import sys
    Planner(int(sys.argv[2]) if len(sys.argv) > 2 else 7).plan(int(sys.argv[1]) if len(sys.argv) > 1 else 300)
