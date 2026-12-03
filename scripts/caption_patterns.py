#!/usr/bin/env python3
"""Pattern index across the national meeting-caption harvest (releases cc-<collection>).

For every captioned video it records the date, the kind of meeting (read from the title), and how often
each civic pattern below is said, with the time of its first mention. Output: one gzip JSON file read by
the MCP server's caption tools. Counts come from machine captions, which mishear words; they show where
to look, not what happened.

  build OUT.json.gz [--local DIR] [--ordinances ORD.json.gz]
      DIR: use <coll>.gz files already on disk instead of downloading.
      ORD: also write every ordinance title read aloud (ordinance moments), with the reading, the outcome
      heard in the next 10 minutes, and how many people identified themselves to speak in that window.
"""
import bisect, gzip, io, json, os, re, subprocess, sys, urllib.request

REPO = os.environ.get('GITHUB_REPOSITORY', 'therealwindycity/real-windy-city-tv')

# key, label, group, regex (captions are lower-cased before matching)
PATTERNS = [
    ('out_of_order', 'Ruled or called out of order', 'Procedure', r'\bout of order\b'),
    ('point_of_order', 'Point of order', 'Procedure', r'\bpoints? of order\b'),
    ('roberts_rules', "Robert's Rules", 'Procedure', r"\brobert'?s rules?\b"),
    ('call_question', 'Calling the question', 'Procedure', r'\bcall(?:ing)? (?:for )?the question\b'),
    ('motion_fails', 'Motion fails', 'Procedure', r'\bmotion (?:fails|failed)\b'),
    ('tie_vote', 'Tie vote', 'Procedure', r'\b(?:tie vote|tied vote|vote is tied|it\'?s a tie)\b'),
    ('reconsider', 'Motion to reconsider', 'Procedure', r'\b(?:motion to reconsider|reconsideration)\b'),
    ('table_motion', 'Motion to table', 'Procedure', r'\b(?:motion to table|lay (?:it|this) on the table)\b'),
    ('postpone', 'Postpone', 'Procedure', r'\bpostpone\w*\b'),
    ('divide_question', 'Divide the question', 'Procedure', r'\b(?:divide the question|division of the question|motion to divide)\b'),
    ('suspend_rules', 'Suspend the rules', 'Procedure', r'\bsuspend the rules\b'),
    ('executive_session', 'Executive or closed session', 'Procedure', r'\b(?:executive|closed) session\b'),
    ('recess', 'Recess', 'Procedure', r'\brecess\b'),
    ('germane', 'Germane / relevance', 'Procedure', r'\bgermane\b'),
    ('public_comment', 'Public comment', 'Participation', r'\bpublic comments?\b'),
    ('public_hearing', 'Public hearing', 'Participation', r'\bpublic hearings?\b'),
    ('time_limit', 'Speaking time limits', 'Participation', r'\b(?:three|3|two|2|five|5) minutes\b'),
    ('time_up', 'Speaker cut off for time', 'Participation', r'\b(?:out of time|your time is up|time is up|time has expired|times up)\b'),
    ('remote', 'Zoom / remote participants', 'Participation', r'\b(?:zoom|remotely|virtual(?:ly)?)\b'),
    ('decorum', 'Decorum', 'Conflict', r'\bdecorum\b'),
    ('removed', 'Removal from the room', 'Conflict', r'\b(?:escort\w* (?:him|her|them|you) out|remove\w* from the (?:room|chamber|meeting)|sergeant at arms)\b'),
    ('apologize', 'Apology', 'Conflict', r'\bapologi[sz]e\b'),
    ('lawsuit', 'Lawsuit / suing', 'Conflict', r'\b(?:lawsuit|litigation|sue the city|sue the county)\b'),
    ('recall', 'Recall', 'Conflict', r'\brecall (?:election|petition|effort)\b'),
    ('open_meetings', 'Open meetings law', 'Transparency', r'\b(?:open meetings? (?:law|act)|sunshine law|brown act)\b'),
    ('public_records', 'Public records requests', 'Transparency', r'\b(?:public records? requests?|records request|foia|freedom of information)\b'),
    ('first_amendment', 'First Amendment', 'Transparency', r'\bfirst amendment\b'),
    ('transparency', 'Transparency', 'Transparency', r'\btransparen(?:cy|t)\b'),
    ('annexation', 'Annexation', 'Topic', r'\bannex\w*\b'),
    ('rezoning', 'Rezoning', 'Topic', r'\brezon\w*\b'),
    ('farm', 'Farms and agriculture', 'Topic', r'\b(?:farm\w*|agricultur\w*|ranch\w*|chickens?|livestock)\b'),
    ('data_center', 'Data centers', 'Topic', r'\bdata cent(?:er|re)s?\b'),
    ('housing', 'Affordable housing', 'Topic', r'\baffordable housing\b'),
    ('homeless', 'Homelessness', 'Topic', r'\bhomeless\w*\b'),
    ('police', 'Police', 'Topic', r'\bpolice\b'),
    ('surveillance', 'License-plate readers / Flock', 'Topic', r'\b(?:flock|license plate readers?|alpr)\b'),
    ('property_tax', 'Property tax', 'Topic', r'\bproperty tax\w*\b'),
    ('water', 'Water rights and supply', 'Topic', r'\b(?:water rights?|water supply|drought)\b'),
    ('short_term_rental', 'Short-term rentals', 'Topic', r'\b(?:short[- ]term rentals?|airbnb)\b'),
    ('cannabis', 'Cannabis', 'Topic', r'\b(?:cannabis|marijuana|dispensar\w*)\b'),
    ('ai', 'Artificial intelligence', 'Topic', r'\bartificial intelligence\b'),
]

# Ordinance moments: a clerk or chair reading an ordinance title aloud.
ORD_INTRO = re.compile(r"\b(?:an? |the )?ordinance (?:(?:no\.?|number) [\w-]+(?: [\w-]+)? )?(?:of the (?:city|town|village|county|borough|township|parish) of [a-z .']{3,40}? )?(?:(?:that|which) )?(?:amending|adding|repealing|establishing|creating|enacting|regulating|relating to|concerning|providing for|to amend|to establish|to create|to adopt|adopting|approving|authorizing|annexing|rezoning|prohibiting|imposing|granting|vacating|levying|setting|banning|restricting|requiring|allowing|permitting)\b")
ORD_OUT = [('passed', re.compile(r"motion (?:carries|carried|passes|passed)|(?:ordinance|it|that|item) (?:is|was|has been) (?:approved|adopted|passed)|passes (?:unanimously|\d)|adopted unanimously")),
           ('failed', re.compile(r"motion (?:fails|failed|is defeated|dies)|(?:is|was) (?:denied|defeated|voted down)")),
           ('postponed', re.compile(r"postpone|\btabled?\b|continued? (?:it |this |the item )?(?:to|until) (?:the )?(?:next|a future|january|february|march|april|may|june|july|august|september|october|november|december)|withdr[ae]w"))]
ORD_READ = re.compile(r"\b(first|second|third|final) reading")
ORD_SPEAKER = re.compile(r"\b(?:my name is|state your name|name and address|i live (?:at|on|in)|i'm a resident)\b")
ORD_WINDOW = 600  # seconds after the title is read


def ordinance_moments(text, starts, lines):
    seen, out = set(), []
    times = [t for t, _ in lines]
    for m in ORD_INTRO.finditer(text):
        words = text[m.start():m.start() + 320].split()[:28]
        key = ' '.join(words[:9])
        if key in seen: continue
        seen.add(key)
        t = lines[bisect.bisect_right(starts, m.start()) - 1][0]
        e = bisect.bisect_right(times, t + ORD_WINDOW)
        w = text[m.start():starts[e] if e < len(starts) else len(text)]
        hits = [(mm.start(), k) for k, rx in ORD_OUT for mm in [rx.search(w)] if mm]
        rd = ORD_READ.search(text[max(0, m.start() - 200):m.start() + 400])
        out.append([t, ' '.join(words), rd.group(1) if rd else None, min(hits)[1] if hits else None, len(ORD_SPEAKER.findall(w))])
    return out


MAX_TIMES = 40  # mention times kept per pattern per video, for sequence analysis

KINDS = [  # first match wins; read from the video title
    ('school', r'school board|board of education|school committee|school district|\bboe\b'),
    ('county', r'county (?:board|commission|council)|board of supervisors|commissioners court|freeholders|fiscal court|legislat'),
    ('planning', r'planning|zoning|\bp ?& ?z\b|plan commission|board of (?:zoning )?appeals|\bzba\b|historic|design review|architectural'),
    ('council', r'city council|town council|council meeting|common council|city commission|board of aldermen|aldermen|village board|select ?board|selectmen|board of trustees|council (?:regular|special|work|study)|regular (?:city )?council|commission meeting|town meeting'),
    ('budget', r'budget|finance'),
    ('other_meeting', r'committee|board|commission|authority|council|work ?session|study session|workshop|hearing|meeting|session|trustees|task force'),
]


def gh(*a):
    return subprocess.run(['gh', *a], capture_output=True, text=True)


def channels_from_releases():
    r = gh('api', '--paginate', f'repos/{REPO}/releases?per_page=100', '--jq',
           '.[]|select(.tag_name|startswith("cc-"))|[.tag_name, (.body|test("complete: true")|tostring), ([.assets[]|select(.name|endswith(".captions.jsonl.gz"))|.browser_download_url][0] // "")]|@tsv')
    out = []
    for line in r.stdout.splitlines():
        tag, done, url = line.split('\t')
        if url: out.append({'id': tag[3:], 'complete': done == 'true', 'url': url})
    return out


def place(coll):
    """Channel title from the Archive, plus a two-letter state when the title carries one."""
    try:
        with urllib.request.urlopen(urllib.request.Request(f'https://archive.org/metadata/{coll}/metadata',
                headers={'User-Agent': 'real-windy-city-patterns/1.0'}), timeout=60) as r:
            title = json.load(r).get('result', {}).get('title') or coll
    except Exception:
        title = coll
    m = re.search(r'(?:,\s*|\s)([A-Z]{2})\b(?!.*\b[A-Z]{2}\b)', title)
    return title, (m.group(1) if m else None)


def records(src):
    with gzip.open(src, 'rt') as g:
        for line in g:
            try: yield json.loads(line)
            except ValueError: continue


def build(out, local=None, ord_out=None):
    compiled = [(k, re.compile(rx)) for k, _, _, rx in PATTERNS]
    kinds = [(k, re.compile(rx, re.I)) for k, rx in KINDS]
    geo = json.load(open(os.path.join(os.path.dirname(__file__), 'channel_places.json')))
    chans = channels_from_releases() if not local else [
        {'id': f[:-3], 'complete': True, 'url': os.path.join(local, f)} for f in sorted(os.listdir(local)) if f.endswith('.gz')]
    C, M, H, O = [], [], {k: [] for k, *_ in PATTERNS}, []
    for ci, ch in enumerate(chans):
        g = geo.get(ch['id'])
        name, state = (g['name'], g.get('state')) if g else place(ch['id'])
        src = ch['url'] if local else io.BytesIO(urllib.request.urlopen(ch['url'], timeout=600).read())
        stored = captioned = 0
        for rec in records(src):
            stored += 1
            lines = rec.get('lines')
            if not lines: continue
            captioned += 1
            title = rec.get('title') or ''
            kind = next((k for k, rx in kinds if rx.search(title)), 'not_meeting')
            mi = len(M)
            M.append([ci, rec['id'], rec.get('date'), kind, title[:140], lines[-1][0]])
            starts, parts, pos = [], [], 0
            for t, txt in lines:
                starts.append(pos); parts.append(txt.lower()); pos += len(txt) + 1
            text = ' '.join(parts)
            for k, rx in compiled:
                found, times = rx.finditer(text), []
                n = 0
                for m in found:
                    n += 1
                    if len(times) < MAX_TIMES:
                        t = lines[bisect.bisect_right(starts, m.start()) - 1][0]
                        if not times or times[-1] != t: times.append(t)
                if n: H[k].append([mi, n, *times])
            if ord_out:
                m_kind = kind
                for t, title, reading, outcome, speakers in ordinance_moments(text, starts, lines):
                    O.append([ci, rec['id'], rec.get('date'), m_kind, t, title, reading, outcome, speakers])
        C.append({'id': ch['id'], 'name': name, 'state': state, 'lat': g.get('lat') if g else None, 'lon': g.get('lon') if g else None,
                  'complete': ch['complete'], 'stored': stored, 'captioned': captioned})
        print(f'{ch["id"]}: {captioned}/{stored}', file=sys.stderr)
    doc = {'generated': __import__('datetime').datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'),
           'source': f'https://github.com/{REPO}/releases (cc-<collection>), machine captions from the Internet Archive',
           'method': 'Case-insensitive regular expressions over each video\'s joined machine captions; count of matches and time of the first. Kind of meeting is read from the video title.',
           'patterns': [{'key': k, 'label': l, 'group': gr, 'regex': rx} for k, l, gr, rx in PATTERNS],
           'meetingFields': ['channel', 'item', 'date', 'kind', 'title', 'lastCaptionSec'],
           'hitFields': ['meeting', 'count', 'firstSec', '...more mention times in seconds (distinct caption lines, up to 40)'],
           'channels': C, 'meetings': M, 'hits': H}
    with gzip.open(out, 'wt') as f: json.dump(doc, f, separators=(',', ':'))
    # Line-by-line columnar copy for the MCP server: one part per line keeps its memory use low.
    lines_out = re.sub(r'\.json\.gz$', '.jsonl.gz', out)
    if lines_out != out:
        kinds = sorted({m[3] for m in M}); ki = {k: i for i, k in enumerate(kinds)}
        meta = {k: v for k, v in doc.items() if k not in ('meetings', 'hits')}
        meta.update(format=3, kinds=kinds, meetingFields=None)
        with gzip.open(lines_out, 'wt') as f:
            w = lambda part, value: f.write(json.dumps({'part': part, 'value': value}, separators=(',', ':')) + '\n')
            w('meta', meta)
            for j, name in enumerate(['channel', 'item', 'date', 'kind', 'title', 'lastCaptionSec']):
                w('meetings.' + name, [ki[m[3]] if name == 'kind' else (m[j] or '') if name in ('date',) else (m[4] or '')[:70] if name == 'title' else m[j] for m in M])
            for k, rows in H.items():
                w('hits.' + k, {'video': [r[0] for r in rows], 'count': [r[1] for r in rows], 'timesPerHit': [len(r) - 2 for r in rows], 'times': [t for r in rows for t in r[2:]]})
    print(f'{len(C)} channels, {len(M)} captioned videos, {sum(map(len, H.values()))} pattern hits -> {out}')
    if ord_out:
        with gzip.open(ord_out, 'wt') as f:
            json.dump({'generated': doc['generated'], 'source': doc['source'],
                       'method': f'Ordinance titles read aloud, found with a regular expression over machine captions (first 28 words). Outcome: the first of passed / failed / postponed phrasing heard within {ORD_WINDOW // 60} minutes after the title, which may belong to a neighbouring item. Speakers: phrases people use to identify themselves (my name is, name and address...) in the same window, a proxy for public speakers.',
                       'fields': ['channel', 'item', 'date', 'kind', 'sec', 'title', 'reading', 'outcome', 'speakers'], 'channels': C, 'rows': O}, f, separators=(',', ':'))
        print(f'{len(O)} ordinance moments -> {ord_out}')


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2 or a[0] != 'build': sys.exit(__doc__)
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    build(a[1], opt('--local'), opt('--ordinances'))
