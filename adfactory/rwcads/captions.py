"""Word-level timing from the archive's auto-caption SRTs (inline <hh:mm:ss.mmm> tags), and caption segments."""
import re, html

HONOR = {'Mr.', 'Ms.', 'Mrs.', 'Dr.', 'Mister', 'Miss', 'Councilman', 'Councilwoman', 'Councilmember'}
TITLES = {'Mayor', 'Chair', 'Chairman', 'Chairwoman', 'President', 'Speaker', 'Clerk', 'Attorney'}
FILLERS = {'um', 'uh', 'umm', 'uhh', 'er', 'ah', 'hmm', 'mhm'}

def _ts(s):
    h, m, x = s.replace(',', '.').split(':'); return int(h) * 3600 + int(m) * 60 + float(x)

def words(srt_path):
    """[(t, word)] in time order; '>>' kept as a speaker-change marker."""
    out = []
    for b in open(srt_path, encoding='utf-8', errors='ignore').read().split('\n\n'):
        L = b.strip().split('\n')
        if len(L) < 3 or '-->' not in L[1]: continue
        tagged = [x for x in L[2:] if re.search(r'<\d\d:\d\d', x)]
        if not tagged: continue
        txt = html.unescape(' '.join(tagged))
        t = _ts(L[1].split(' --> ')[0])
        parts = re.split(r'<(\d\d:\d\d:\d\d[.,]\d+)>', txt)
        for i in range(0, len(parts), 2):
            for w in re.sub(r'</?c[^>]*>', '', parts[i]).split():
                out.append((t, w))
            if i + 1 < len(parts): t = _ts(parts[i + 1])
    out.sort(key=lambda x: x[0])
    ded, last = [], None
    for t, w in out:
        if last and abs(t - last[0]) < 0.005 and w == last[1]: continue
        ded.append((t, w)); last = (t, w)
    return ded

def plain(ws):
    return ' '.join(w for _, w in ws if w != '>>')

def segments(ws, a, b, hl=None, max_words=13):
    """Caption segments for words in [a,b], times relative to a. hl: set of word indices (in ws) to highlight."""
    hl = hl or set()
    seg, segs, prev_t = [], [], None
    def flush():
        if not seg: return
        toks = [(t, w) for t, w, _ in seg]
        txt = []
        for j, (t, w, h) in enumerate(seg):
            ww = w
            if j == 0: ww = '"' + (ww[:1].upper() + ww[1:])
            if j == len(seg) - 1: ww = ww + '"'
            ww = html.escape(ww, quote=False)
            txt.append(f'<span class="hl">{ww}</span>' if h else ww)
        segs.append(dict(t0=round(seg[0][0] - a, 3), text=' '.join(txt), words=[[round(t - a, 3), w] for t, w in toks]))
        seg.clear()
    for i, (t, w) in enumerate(ws):
        if t < a or t > b: continue
        if w == '>>': flush(); prev_t = t; continue
        if w.lower().strip(',.') in FILLERS: continue
        if seg and ((prev_t is not None and t - prev_t > 1.4 and len(seg) >= 4) or len(seg) >= max_words
                    or (len(seg) >= 6 and seg[-1][1][-1:] in '.?!')):
            flush()
        if seg and seg[-1][1].rstrip(',') in HONOR and w[:1].isupper() and w.strip(',.') not in TITLES:
            w = '[Name]' + (w[-1] if w[-1] in ',.' else '')   # spoken names in machine captions are unreliable
        seg.append((t, w, i in hl)); prev_t = t
    flush()
    merged = []
    for g in segs:
        if merged and len(g['words']) < 3 and g['t0'] - merged[-1]['words'][-1][0] < 2.0:
            m = merged[-1]; m['text'] = re.sub(r'"(</span>)?$', r'\1', m['text']) + ' ' + re.sub(r'^(<span class="hl">)?"', r'\1', g['text']); m['words'] += g['words']
        else: merged.append(g)
    return merged
