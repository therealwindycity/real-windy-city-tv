"""Friction on the dais: council vs. council, the chair vs. members, members vs. staff.
Built only from data/friction_verified.json (every clip read against the transcript; names only as recognized on the record).
Templates
  exchange   (level 1) one exchange: cold open, what was on the table, the question
  dais_night (level 2) every verified exchange from one meeting
  dais_type  (level 2) one kind of friction across the year (points of order, mayor vs. council, colleague vs. colleague, the dais vs. the room)
  dais_year  (level 3) "Order in the Chamber": the whole year, chaptered by month, with the head-to-head pairs as split screens
  our_show   (level 3) "This Is Our Show": one member's year-long argument with the chair over process
Run: python -m rwcads.dais  -> specs_dais.jsonl (also merged by plan.py)."""
import json, os, html, collections
from .core import CFG, path, ROOT
from .investigations import T, clip as _clip, anim, card
from .plan import nice

MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
SRC = f'SOURCE: CITY OF {CFG["city"].upper()} MEETING VIDEO · CAPTIONS CHECKED AGAINST THE RECORDING · MACHINE CAPTIONS, LIGHTLY CLEANED'
QUESTION = {
    'order':   ('WHO DECIDES<br>WHAT\'S <span class="hl">IN ORDER</span>?', 'Who decides what is in order?'),
    'dispute': ('TWO ELECTED OFFICIALS.<br><span class="hl">ONE RECORD.</span><br>WATCH IT ALL.', 'Two elected officials. One record. Watch the whole thing.'),
    'tone':    ('IS THIS HOW<br>THE CITY\'S <span class="hl">BUSINESS</span><br>GETS DONE?', 'Is this how the city\'s business gets done?'),
    'cutoff':  ('WHO GETS<br><span class="hl">THE FLOOR</span>?', 'Who gets the floor?'),
    'room':    ('ORDER IN<br><span class="hl">THE CHAMBER.</span>', 'Order in the chamber.'),
    'staff':   ('ASK THE<br><span class="hl">FOLLOW-UP.</span>', 'Ask the follow-up.'),
}
TYPES = {
    'order':  ('POINT OF <span class="hl">ORDER</span>', 'Point of order', 'Every time the rules themselves became the fight.', ['order']),
    'mayor':  ('THE CHAIR VS. <span class="hl">THE COUNCIL</span>', 'The chair versus the council', 'When the person running the meeting and a member of the council disagree on the record.', None),
    'peers':  ('COLLEAGUE VS. <span class="hl">COLLEAGUE</span>', 'Colleague versus colleague', 'Council members answering each other, by name and by ward.', None),
    'room':   ('THE DAIS VS. <span class="hl">THE ROOM</span>', 'The dais versus the room', 'When the people on the dais turn to the people in the seats.', None),
}

def load():
    D = json.load(open(os.path.join(ROOT, 'data', 'friction_verified.json')))
    for d in D: d['t0'] = T(d['a']); d['t1'] = T(d['b'])
    return sorted(D, key=lambda d: (d['date'], d['t0']))

def when(d): return f'{d["body"]} · {nice(d["date"])}'
def spoken(d): m, day = int(d['date'][5:7]), int(d['date'][8:]); return f'{MON[m - 1]} {day}'

def clip(d, tag=None, bw=False):
    return _clip(d['key'], d['a'], d['b'], tag or d['tag'], d['who'], when(d), d['caps'], bw=bw, src=SRC)

def vs(dt, db, head):
    side = lambda d: dict(media=d['key'], start=d['t0'], end=d['t1'], label=d['who'][:46], date=when(d),
                          segs=[dict(t0=round(T(t) - d['t0'], 2), text=x) for t, x in d['caps']])
    return dict(kind='vs', head=head, top=side(dt), bot=side(db), src=SRC)

def context(d, kick='What was on the table'):
    return card(f'<div class="k">{kick} &middot; {nice(d["date"])}</div><div class="q s">{html.escape(d["ctx"])}</div><div class="lbl" style="margin-top:22px">{html.escape(d["body"])}</div>',
                f'{spoken(d)}. {d["ctx"]}', src=f'AGENDA AND MEETING VIDEO · {d["body"].upper()} · {nice(d["date"]).upper()}')

def chapter(d, n=None):
    return card(f'<div class="k">{("No. " + str(n) + " &middot; ") if n else ""}{nice(d["date"])} &middot; {html.escape(d["body"])}</div>'
                f'<div class="t m">{d["tag"]}</div>', f'{spoken(d)}.', still=True, tail=0.5)

def cta():
    return card(f'<div class="k">See it for yourself</div><div class="cta">{CFG["next_meeting"].replace(" · ", "<br><span class=hl>")}</span></div>'
                f'<div class="em">{CFG["next_meeting_place"]}</div>', f'Watch it yourself. Next council meeting: {CFG["next_meeting_spoken"]}', tail=1.2)

def caveat():
    return card('<div class="k">A note on the record</div><div class="q s" style="font-size:40px">Disagreement on the dais is part of the job. '
                'These are the moments it showed, as recorded, in full sentences, with no reaction shots added.</div>'
                '<div class="lbl" style="margin-top:22px">Speakers named only where the chair or the clerk named them on the recording.</div>',
                'Disagreement on the dais is part of the job. These are the moments it showed, as recorded.', tail=0.8)

def spec(sid, tpl, title, scenes, level, post, ids):
    return dict(id=sid, template=tpl, topic='dais', title=title, level=level, post_text=post,
                review=[f'{d["key"]} {d["a"]}-{d["b"]}' for d in ids], notes='friction_verified', scenes=scenes + [dict(kind='end')])

def hashtags(): return f'Watch the full meetings: {CFG["facebook_url"]} #Cheyenne #Wyoming #CityCouncil #PublicRecord'

# ---------------------------------------------------------------- level 1
def exchange(d):
    q, qv = QUESTION.get(d['type'], QUESTION['dispute'])
    sc = [clip(d), context(d), card(f'<div class="k">The question</div><div class="t m">{q}</div>', qv, tail=1.0), cta()]
    plain = html.unescape(d['tag'].replace('<span class="hl">', '').replace('</span>', ''))
    return spec(f'exchange-dais-{d["id"]}', 'exchange', plain.title() if not plain.startswith('"') else plain, sc, 1,
                f'{plain} — {d["body"]}, {nice(d["date"])}. {d["ctx"]} {hashtags()}', [d])

# ---------------------------------------------------------------- level 2
def night(key, ds):
    d0 = ds[0]
    rows = ''.join(f'<div class="ev a" style="animation-delay:{.5 + .6 * i:.1f}s"><div class="d">{d["a"]}</div><div class="x">{d["tag"]}</div></div>' for i, d in enumerate(ds))
    sc = [anim(f'<div class="k a">{html.escape(d0["body"])} &middot; {nice(d0["date"])}</div><div class="t s a" style="margin-bottom:22px">ONE NIGHT ON<br><span class="hl">THE DAIS</span></div><div class="tl">{rows}</div>',
               f'{spoken(d0)}. {len(ds)} moments on the dais, in the order they happened.', src='TIMES ARE MEETING VIDEO TIMESTAMPS', tail=1.2)]
    for i, d in enumerate(ds):
        sc += [chapter(d, i + 1), clip(d)]
    sc += [card(f'<div class="k">The question</div><div class="t m">{QUESTION[ds[-1]["type"]][0]}</div>', QUESTION[ds[-1]['type']][1]), cta()]
    return spec(f'dais_night-dais-{d0["date"]}', 'dais_night', f'One night on the dais: {nice(d0["date"])}', sc, 2,
                f'{len(ds)} moments from the dais, {d0["body"]}, {nice(d0["date"])}, in order. {hashtags()}', ds)

def by_type(kind, ds):
    head, sp, sub, _ = TYPES[kind]
    sc = [anim(f'<div class="k a">Cheyenne, 2026 &middot; on the record</div><div class="t a" style="font-size:118px">{head}</div><div class="lbl a" style="animation-delay:1s;margin-top:24px">{sub}</div>'
               f'<div class="row a" style="animation-delay:1.6s;margin-top:40px"><div class="num">{len(ds)}</div><div class="lbl">exchanges, {nice(ds[0]["date"]).split(",")[0]} to {nice(ds[-1]["date"]).split(",")[0]}</div></div>',
               f'{sp}. {sub} {len(ds)} exchanges this year.', tail=1.2)]
    for i, d in enumerate(ds):
        sc += [chapter(d, i + 1), clip(d)]
    q = {'order': 'order', 'mayor': 'dispute', 'peers': 'tone', 'room': 'room'}[kind]
    sc += [card(f'<div class="k">The question</div><div class="t m">{QUESTION[q][0]}</div>', QUESTION[q][1]), cta()]
    return spec(f'dais_type-dais-{kind}', 'dais_type', html.unescape(head.replace('<span class="hl">', '').replace('</span>', '')).title(), sc, 2,
                f'{sp}: {len(ds)} exchanges from Cheyenne public meetings in 2026, straight from the recordings. {hashtags()}', ds)

def groups(D):
    I = {d['id']: d for d in D}
    pick = lambda ids: [I[i] for i in ids if i in I]
    return {
        'order': [d for d in D if d['type'] == 'order'],
        'mayor': pick(['jan12-pause', 'feb09-speaking-amendments', 'jun08-staff-job', 'jun08-extortion', 'jul13-statute', 'aug28-our-show', 'sep14-three-minutes']),
        'peers': pick(['jan12-credibility', 'feb23-divide', 'jun08-courtroom', 'sep28-ad-hoc', 'sep28-pomposity', 'sep28-respect', 'sep28-no-shows', 'sep28-w2', 'nov09-two-weeks', 'nov16-answer']),
        'room':  pick(['jan12-pause', 'mar09-trust', 'may18-frustrated']),
    }

# ---------------------------------------------------------------- level 3
def year(D):
    I = {d['id']: d for d in D}
    months = collections.OrderedDict()
    for d in D: months.setdefault(int(d['date'][5:7]), []).append(d)
    bars = ''.join(f'<div class="a" style="animation-delay:{.5 + .25 * i:.2f}s;display:flex;align-items:center;margin:0 0 12px"><div style="width:150px;font:400 34px Anton;color:#94a3b8">{MON[m - 1][:3].upper()}</div>'
                   + ''.join(f'<div style="width:46px;height:30px;margin-right:8px;background:{"#e11d2a" if x["stars"] >= 3 else "#fbbf24" if x["stars"] == 2 else "#475569"}"></div>' for x in xs)
                   + '</div>' for i, (m, xs) in enumerate(months.items()))
    sc = [clip(I['aug28-our-show'], 'COLD OPEN: <span class="hl">"YOU\'RE OUT OF ORDER"</span>'),
          anim('<div class="k a">The Real Windy City &middot; a year on the record</div><div class="t a" style="font-size:128px">ORDER IN<br><span class="hl">THE CHAMBER</span></div>'
               '<div class="lbl a" style="animation-delay:1.1s;margin-top:24px;font-size:32px">Cheyenne City Council and its committees, 2026: points of order, interruptions, and colleagues answering colleagues.</div>',
               'Order in the chamber. A year of the Cheyenne City Council, its committees, and the moments the disagreement showed.', tail=1.0),
          anim(f'<div class="k a">Verified exchanges, by month</div><div class="t s a" style="margin-bottom:26px">{len(D)} MOMENTS</div>{bars}'
               '<div class="lbl a" style="animation-delay:3.2s;margin-top:16px;font-size:24px"><span class="rd">Red</span> = the sharpest. Each one read against the recording before it went in.</div>',
               f'{len(D)} moments this year, each one checked against the recording.', src='CAPTION SEARCH OF EVERY 2026 MEETING IN THE ARCHIVE, THEN READ BY HAND · THIS IS NOT A COUNT OF EVERY DISAGREEMENT', tail=1.4),
          caveat()]
    used = {'aug28-our-show'}
    pairs = {'sep28-ad-hoc': ('sep28-pomposity', 'SEPT. 28: <span class="hl">"AD HOC" VS. "POMPOSITY"</span>'),
             'sep28-no-shows': ('sep28-w2', 'SEPT. 28: <span class="hl">WHO SHOWS UP</span>'),
             'jun08-staff-job': ('jun08-extortion', None)}
    for m, xs in months.items():
        sc.append(card(f'<div class="k">Chapter</div><div class="t" style="font-size:170px">{MON[m - 1].upper()}</div>', f'{MON[m - 1]}.', still=True, tail=0.4))
        for d in xs:
            if d['id'] in used: continue
            used.add(d['id'])
            if d['id'] in pairs and pairs[d['id']][1] and pairs[d['id']][0] in I:
                b = I[pairs[d['id']][0]]; used.add(b['id'])
                sc += [context(d, 'Same night, two council members'), vs(d, b, pairs[d['id']][1])]
            else:
                sc += [chapter(d), clip(d)]
    sc += [card('<div class="k">What it adds up to</div><div class="t m">DISAGREEMENT<br>IS THE JOB.</div><div class="t m" style="margin-top:24px"><span class="hl">WHO GETS HEARD</span><br>IS THE QUESTION.</div>',
                'Disagreement is the job. Who gets heard is the question.', tail=1.4), cta()]
    return spec('dais_year-dais-order-in-the-chamber', 'dais_year', 'Order in the Chamber', sc, 3,
                f'Order in the Chamber: {len(D)} moments from the Cheyenne dais in 2026 (points of order, "you\'re out of order," "it\'s not extortion," "the pomposity that I just heard"), each read against the recording. {hashtags()}', D)

def our_show(D):
    I = {d['id']: d for d in D}
    ids = ['jan12-credibility', 'feb09-speaking-amendments', 'jun08-staff-job', 'jun08-extortion', 'jul13-statute', 'aug28-our-show', 'sep28-ad-hoc', 'sep28-pomposity', 'sep28-lecture', 'nov09-two-weeks']
    ds = [I[i] for i in ids if i in I]
    tl = ''.join(f'<div class="ev a" style="animation-delay:{.4 + .45 * i:.2f}s"><div class="d">{nice(d["date"]).split(",")[0].upper()}</div><div class="x">{d["tag"]}</div></div>' for i, d in enumerate(ds))
    sc = [clip(I['aug28-our-show'], '"THIS IS <span class="hl">OUR SHOW</span>"'),
          anim('<div class="k a">The Real Windy City &middot; a year on the record</div><div class="t a" style="font-size:136px">THIS IS<br><span class="hl">OUR SHOW</span></div>'
               '<div class="lbl a" style="animation-delay:1.1s;margin-top:24px;font-size:32px">One council member, the chair, and the same argument all year: how much time should the biggest decisions get?</div>',
               'This is our show. One council member, the chair, and the same argument all year: how much time should the biggest decisions get?', tail=1.0),
          anim(f'<div class="k a">The year, in his words and theirs</div><div class="tl" style="margin-top:20px">{tl}</div>',
               'January to November, on the record.', tail=1.2),
          caveat()]
    for d in ds:
        if d['id'] == 'aug28-our-show':
            sc += [context(d), clip(d, 'THE FULL EXCHANGE')]
        elif d['id'] == 'sep28-ad-hoc':
            sc += [context(d, 'Sept. 28: the final data center vote'), vs(d, I['sep28-pomposity'], 'SAME VOTE: <span class="hl">"AD HOC" VS. "POMPOSITY"</span>')]
        elif d['id'] == 'sep28-pomposity':
            continue
        else:
            sc += [chapter(d), clip(d)]
    sc += [card('<div class="k">The question</div><div class="t m">OUT OF ORDER:<br>THE MEMBER,<br><span class="hl">OR THE PROCESS?</span></div>',
                'Out of order: the member, or the process? Watch the meetings and decide.', tail=1.4), cta()]
    return spec('our_show-dais-this-is-our-show', 'our_show', 'This Is Our Show', sc, 3,
                f'"This is our show, Mr. President." "Councilman Wolf, you\'re out of order." A year of one council member\'s argument with the chair over how much time big decisions get: '
                f'points of order, "it\'s not extortion," "I don\'t need you to argue the statute," "every one of these decisions is made ad hoc." {hashtags()}', ds)

def plan_all():
    D = load(); out = [exchange(d) for d in D if d['stars'] >= 2]
    bykey = collections.defaultdict(list)
    for d in D: bykey[d['key']].append(d)
    out += [night(k, ds) for k, ds in bykey.items() if len(ds) >= 2]
    out += [by_type(k, ds) for k, ds in groups(D).items() if len(ds) >= 3]
    out += [year(D), our_show(D)]
    return out

def write():
    S = plan_all()
    with open(path('specs_dais.jsonl'), 'w') as f:
        for s in S: f.write(json.dumps(s) + '\n')
    print(f'{len(S)} dais specs -> {path("specs_dais.jsonl")}', collections.Counter(s['template'] for s in S))
    return S

if __name__ == '__main__':
    write()
