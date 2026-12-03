"""Friction on the dais: exchanges between council members, the chair and staff (not the public).
Mines every meeting's captions for contested-exchange language spoken outside public-comment turns,
scores windows by phrase weight and back-and-forth, writes friction_candidates.json for human review.
Only moments listed in data/friction_verified.json (checked against the recording) are used in videos."""
import re, json, os
from .core import path, ROOT
from . import fetch, captions

# (regex, weight, type)
PHRASES = [
    (r"point of order", 2.5, 'order'), (r"(you're|you are|that's|that is|is) out of order", 2.5, 'order'),
    (r"robert'?s rules|rules of order|parliamentary", 1.5, 'order'), (r"call (for )?the question", 1.2, 'order'),
    (r"\bi object\b|\bobjection\b", 2.0, 'order'), (r"\b(gavel|recess)\b", 0.6, 'order'),
    (r"let me finish|i'?m not (finished|done)|can i finish|may i finish|allow me to finish|i wasn't finished", 3.0, 'cutoff'),
    (r"(stop|don't|quit) interrupt|you interrupted|you'?re interrupting|keep interrupting", 3.0, 'cutoff'),
    (r"i have the floor|you don'?t have the floor|i'?m speaking|i was speaking|i'?m talking", 3.0, 'cutoff'),
    (r"that'?s not (true|accurate|correct|what i said|fair|right)|that is not (true|accurate|correct|what i said)|that'?s false", 2.5, 'dispute'),
    (r"you'?re wrong|you are wrong|that'?s your opinion|i disagree|i strongly disagree", 2.0, 'dispute'),
    (r"misinformation|misleading|mischaracteriz|misrepresent", 2.0, 'dispute'),
    (r"with all due respect|respectfully", 1.3, 'tone'), (r"i (take offense|resent|don'?t appreciate)|offended|disrespect", 3.0, 'tone'),
    (r"that'?s enough|are you (done|finished)|personal attack|not appropriate|inappropriate|out of line", 2.6, 'tone'),
    (r"we'?ve (been over|discussed) this|we already (discussed|talked about|voted)|again and again|for the (third|fourth|fifth) time", 1.6, 'tone'),
    (r"read the (ordinance|code|statute|packet)|did you read|if you had read|you would know", 2.2, 'process'),
    (r"we were never (told|given)|nobody told|first time (i'?ve|we'?ve) (seen|heard)|blindsided|last minute|didn'?t get (it|the packet)", 2.2, 'process'),
    (r"answer the question|you didn'?t answer|that'?s not my question|i'?m asking (you )?the question|my question (was|is) simple", 2.4, 'dispute'),
    (r"appeal the (decision|ruling) of the chair|overrul|the chair (rules|has ruled)|i'?ll rule|we'?ve already ruled", 2.4, 'order'),
    (r"hold on|wait a minute|wait,? wait|let (him|her) finish|you'?ve made your point|can we move on|let'?s move on", 1.2, 'cutoff'),
    (r"ridiculous|absurd|embarrass|ashamed|insult|lectur|condescend|grandstand|frustrat|coerc|extortion|bully", 1.4, 'tone'),
    (r"don'?t need you to|i don'?t need (a|the) lecture|not your (job|place|role)|that'?s (our|my) job|we'?re the ones who", 2.4, 'tone'),
    (r"staff (should|needs to|didn'?t)|why (wasn'?t|weren'?t|didn'?t) (this|we|staff)|that'?s not how (this|it) works", 1.8, 'process'),
]
CRX = [(re.compile(r, re.I), w, t) for r, w, t in PHRASES]
PUBLIC = re.compile(r"\bcharles miller\b|\bcan you hear me\b|\bfor the record,? (my name|i'?m|this is)\b|\bthrough you,? mr\.? (chairman|mayor),? [a-z]+ [a-z]+\b|\bi'?m speaking (today|tonight|in|to)\b|\bmy name is\b|\bi live (at|in|on)\b|\bmy address\b|\bresident of\b|\bi'?m here (tonight|today) to\b|\bthank you for (letting|allowing) me\b|\bfor the record,? my name\b", re.I)
DAIS = re.compile(r"\bmr\.? (mayor|chairman|president)\b|\bmadam (clerk|chair)\b|\bcouncil ?(man|woman|member)s?\b|\bmembers of the governing body\b|\bcity attorney\b|\bthe chair\b|\bmr\.? (wolf|moody|white|rainey)\b|\bdr\.? aldri", re.I)

def turns(ws):
    """Split word list on '>>' speaker-change marks: [(t0, t1, [(t,w)...])]."""
    out, cur = [], []
    for t, w in ws:
        if w == '>>':
            if cur: out.append(cur); cur = []
            continue
        cur.append((t, w))
    if cur: out.append(cur)
    return [(c[0][0], c[-1][0], c) for c in out]

def public_turns(T):
    """Mark turns that belong to a public speaker: introduced with name/address, or within a public-comment run."""
    pub = [False] * len(T); run_end = -1
    for i, (a, b, c) in enumerate(T):
        head = captions.plain(c[:40])
        if PUBLIC.search(head):
            pub[i] = True; run_end = b + 200       # the same person usually keeps speaking a few minutes across caption turns
        elif a < run_end and not DAIS.search(captions.plain(c)) and len(c) > 25:
            pub[i] = True
    return pub

def mine_meeting(m):
    ws = captions.words(fetch.ensure_srt(m)); T = turns(ws); pub = public_turns(T)
    hits = []
    for i, (a, b, c) in enumerate(T):
        if pub[i]: continue
        txt = ' '.join(w for _, w in c).lower()
        for rx, wt, ty in CRX:
            for mm in rx.finditer(txt):
                k = len(txt[:mm.start()].split()); t = c[min(k, len(c) - 1)][0]
                hits.append(dict(t=t, w=wt, type=ty, phrase=mm.group(0), turn=i))
    hits.sort(key=lambda h: h['t'])
    # cluster hits within 40 s
    cl = []
    for h in hits:
        if cl and h['t'] - cl[-1][-1]['t'] < 40: cl[-1].append(h)
        else: cl.append([h])
    out = []
    INVITE = re.compile(r"welcome (back|sir|ma'?am)|go ahead,? (mr|ms|mrs|sir)|we can hear you|come on up|anybody (else )?(in the audience|on the phone)", re.I)
    for g in cl:
        t0, t1 = g[0]['t'], g[-1]['t']
        ti = sorted({h['turn'] for h in g}); i0, i1 = max(0, ti[0] - 1), min(len(T) - 1, ti[-1] + 1)
        a = max(T[i0][0], t0 - 25); b = min(T[i1][1] + 1.0, t1 + 25)
        nturn = sum(1 for (x, y, _) in T if a <= x <= b)
        npub = sum(1 for i, (x, y, _) in enumerate(T) if a <= x <= b and pub[i])
        dais = len(DAIS.findall(captions.plain([x for x in ws if a <= x[0] <= b])))
        txt = captions.plain([x for x in ws if a <= x[0] <= b])
        caller = bool(re.search(r"\bmiller\b|chatg|chat gpt", txt, re.I))
        invited = bool(INVITE.search(captions.plain([x for x in ws if a - 90 <= x[0] <= b])))
        score = sum(h['w'] for h in g) - (6 if caller else 0) - (2 if invited else 0) + 0.35 * min(nturn, 10) + 0.4 * min(dais, 5) - 1.5 * npub
        types = sorted({h['type'] for h in g}, key=lambda t: -sum(h['w'] for h in g if h['type'] == t))
        out.append(dict(key=m['key'], date=m['date'], body=m['body'], start=round(a, 1), end=round(b, 1), score=round(score, 2),
                        caller=caller, invited=invited, types=types, phrases=[h['phrase'] for h in g], turns=nturn, public_turns=npub, dais_refs=dais,
                        text=captions.plain([x for x in ws if a <= x[0] <= b])[:900]))
    return out

def build(min_score=4.0):
    allc = []
    for m in fetch.meetings():
        try: allc += mine_meeting(m)
        except Exception as e: print('skip', m['key'], str(e)[:120])
    allc = [c for c in allc if c['score'] >= min_score]
    allc.sort(key=lambda c: -c['score'])
    json.dump(allc, open(path('friction_candidates.json'), 'w'), indent=1)
    print(f'{len(allc)} friction candidates -> {path("friction_candidates.json")}')
    return allc

def verified():
    f = os.path.join(ROOT, 'data', 'friction_verified.json')
    return json.load(open(f)) if os.path.exists(f) else []

if __name__ == '__main__':
    build()
