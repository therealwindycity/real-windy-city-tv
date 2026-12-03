"""Agenda walker: split each council meeting into its items from the clerk's spoken calls
("Number 10, ordinance, third reading, ...", "Next item is number 22 on page four. Resolution ..."),
then measure each item: call -> result, public asks answered or met with "hearing none", speakers who
introduce themselves, time-limit cutoffs, governing-body comments, money mentioned, and the result as heard."""
import re, json, bisect, collections
from .core import path
from . import fetch, captions

WORDNUM = {w: i for i, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split())}
CALL = re.compile(r"\b(?:next item is |next is |we're on |item )?number (\d{1,2}[a-z]?|" + '|'.join(WORDNUM) + r")\b[,.]?(?: on page \w+[,.]?)?\s+")
KINDS = re.compile(r"^(?:an? |the |third |second |first )?(ordinance|resolution|professional services|agreement|contract|bid|award|appointment|appointments|final plat|plat|purchase|grant|memorandum|lease|budget|change order|amend|approv|authoriz|acceptance|accept)", re.I)
AUD = re.compile(r"\b(audience|public|anybody (?:here|else)|anyone (?:here|else))\b[^.?>]{0,40}?(speak|comment|address|questions?|talk)|go out to the audience|open it up to the audience")
GOV = re.compile(r"governing body|members of the council|from council|council members?")
NONE = re.compile(r"\b(hearing|seeing) none\b|\bi hear none\b")
RESULT = re.compile(r"\b(?:is|are|was|were|been) (?:approved|adopted|passed|denied|defeated|postponed|referred|tabled|withdrawn)\b[^.>]{0,90}|\b(?:motion|ordinance|resolution|amendment) (?:carries|passes|fails|failed)\b[^.>]{0,70}|\bwe(?:'ll| will) (?:send|refer|assign) this (?:item )?to (?:the )?[a-z ]{3,40}")
INTRO = re.compile(r"\b(my name is|for the record,? [a-z]+|i live (?:in|at|on)|i'm a resident|name and address|agent for the applicant|good evening,? (?:mr\.? )?mayor,? (?:and )?members)")
TIMEUP = re.compile(r"\b(your time is up|time is up|time's up|times up|out of time|three minutes are up)\b")
MONEY = re.compile(r"\$\s?\d[\d,.]*(?:\s?(?:million|billion|thousand))?|\b\d[\d,.]*\s(?:million|billion|thousand)?\s?dollars\b")
STAGE = re.compile(r"\b(first|second|third)(?: and final)? reading\b")

def walk(m):
    ws = captions.words(fetch.ensure_srt(m))
    low = [w.lower() for _, w in ws]; pos = []; p = 0
    for w in low: pos.append(p); p += len(w) + 1
    text = ' '.join(low); t_at = lambda ch: ws[min(len(ws) - 1, bisect.bisect_right(pos, ch) - 1)][0]
    calls = []
    for mm in CALL.finditer(text):
        tail = text[mm.end(): mm.end() + 160]
        if not KINDS.match(tail): continue
        n = mm.group(1); n = str(WORDNUM.get(n, n))
        t = t_at(mm.start())
        if calls and t - calls[-1][0] < 8: continue
        calls.append((t, n, mm.start(), mm.end()))
    items = []
    for i, (t, n, c0, c1) in enumerate(calls):
        t_next = calls[i + 1][0] if i + 1 < len(calls) else ws[-1][0]
        c_next = calls[i + 1][2] if i + 1 < len(calls) else len(text)
        seg = text[c0:c_next]; segn = re.sub(r'[.,]', '', seg)
        title = re.sub(r'\s*>>.*', '', text[c1:c1 + 400]).strip()
        title = re.split(r'(?<=[a-z]{3})\. ', title)[0][:300]
        res = list(RESULT.finditer(seg))
        final = res[-1] if res else None
        t_res = t_at(c0 + final.start()) if final else None
        aud = [mm for mm in AUD.finditer(segn)]
        aud_none = bool(NONE.search(segn[aud[0].end(): aud[0].end() + 220])) if aud else None
        gov = [mm for mm in GOV.finditer(segn) if mm.start() > (aud[0].end() if aud else 0)]
        gov_none = bool(NONE.search(segn[gov[0].end(): gov[0].end() + 120]) or re.search(r'^\W*(on the \w+ )?(\w+ )?none\b', segn[gov[0].end(): gov[0].end() + 40])) if gov else None
        intros = INTRO.findall(seg); applicant = sum(1 for x in intros if 'applicant' in x)
        st = STAGE.search(title[:120])
        items.append(dict(key=m['key'], date=m['date'], body=m['body'], n=n, t_call=round(t, 1), t_next=round(t_next, 1),
                          t_result=round(t_res, 1) if t_res else None, result=final.group(0).strip() if final else None,
                          seconds=round((t_res or t_next) - t, 1), title=title, stage=st.group(1) if st else None,
                          kind=KINDS.match(text[c1:c1 + 160]).group(1).lower(),
                          aud_asked=bool(aud), aud_none=aud_none, gov_none=gov_none,
                          intros=len(intros) - applicant, applicant=applicant, timeups=len(TIMEUP.findall(seg)), turns=seg.count('>>'),
                          money=sorted(set(MONEY.findall(title)))[:4], words=len(seg.split())))
    return items

def build(bodies=('City Council',)):
    out = []
    for m in fetch.meetings():
        if m['body'] not in bodies or not m['date'].startswith('2026'): continue
        try: out += walk(m)
        except Exception as e: print('skip', m['key'], e)
    json.dump(out, open(path('agenda.json'), 'w'))
    print(f'{len(out)} agenda items walked')
    return out

def quiet(items, max_s=150):
    """Items decided quickly with no public comment and no council comment heard."""
    return [i for i in items if i['t_result'] and i['seconds'] <= max_s and i['aud_none'] and i['gov_none'] is not False
            and i['intros'] == 0 and i['timeups'] == 0 and re.search(r'approved|adopted|passed', i['result'] or '')
            and (i['stage'] in ('second', 'third') or i['kind'] != 'ordinance')]

if __name__ == '__main__':
    it = build()
    q = quiet(it)
    print(len(q), 'quiet decisions')
    for i in sorted(q, key=lambda i: i['seconds'])[:40]:
        print(f"{i['date']} #{i['n']:<4} {i['seconds']:>5.0f}s {i['stage'] or '':<7} {i['result'][:40]:<40} | {i['title'][:90]}")
