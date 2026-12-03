#!/usr/bin/env python3
"""Build a Real Windy City edition (the same app as the Cheyenne archive) for every channel in the national
caption harvest: cities/<channel>/index.html plus cities/<channel>/data/*.json in the archive's schema.

From each channel's machine captions it builds:
  meetings         every video whose title reads as a meeting (episodes_index.json)
  season shards    per year: ordinance titles heard read aloud as agenda items, and clips (seasons/<year>.json)
  clips            caption excerpts around procedural moments (points of order, out of order, speakers cut
                   off for time, motions failing, calls for the question...), speaker unidentified (speaker_turns.json)
  ordinances       ordinance titles grouped into items with every hearing (ordinances.json)

Nothing here identifies a speaker or a vote: names, roll calls and documents need official records.

  build_editions.py OUTDIR [--local DIR] [--only id,id] [--max-clips N]
"""
import bisect, collections, datetime, gzip, io, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caption_patterns as cp  # noqa: E402

STATES = {'AK': 'Alaska', 'AL': 'Alabama', 'AR': 'Arkansas', 'AZ': 'Arizona', 'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut', 'DE': 'Delaware', 'FL': 'Florida', 'GA': 'Georgia', 'IA': 'Iowa', 'ID': 'Idaho', 'IL': 'Illinois', 'IN': 'Indiana', 'KS': 'Kansas', 'KY': 'Kentucky', 'LA': 'Louisiana', 'MA': 'Massachusetts', 'MD': 'Maryland', 'ME': 'Maine', 'MI': 'Michigan', 'MN': 'Minnesota', 'MO': 'Missouri', 'MS': 'Mississippi', 'MT': 'Montana', 'NC': 'North Carolina', 'ND': 'North Dakota', 'NE': 'Nebraska', 'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico', 'NV': 'Nevada', 'NY': 'New York', 'OH': 'Ohio', 'OK': 'Oklahoma', 'OR': 'Oregon', 'PA': 'Pennsylvania', 'RI': 'Rhode Island', 'SC': 'South Carolina', 'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah', 'VA': 'Virginia', 'VT': 'Vermont', 'WA': 'Washington', 'WI': 'Wisconsin', 'WV': 'West Virginia', 'WY': 'Wyoming', 'DC': 'District of Columbia'}
FB = 'https://www.facebook.com/profile.php?id=61576260305204'
BODY = {'council': ('council', 'City Council'), 'budget': ('finance', 'Budget & finance'), 'planning': ('other', 'Planning & zoning'), 'county': ('other', 'County board'),
        'school': ('other', 'School board'), 'other_meeting': ('other', 'Board / commission / committee')}
# Procedural moments turned into clips: pattern key -> (label, parliamentary event type for the app, point-of-order type)
EVENTS = {
    'point_of_order': ('Point of order', 'point_of_order', 'Point of order'),
    'out_of_order': ('Ruled or called out of order', 'point_of_order', 'Out of order'),
    'germane': ('Germane / relevance', 'point_of_order', 'Relevance'),
    'time_up': ('Speaker cut off for time', 'time_limit', "Chair ended the speaker's time"),
    'call_question': ('Calling the question', 'motion', None), 'motion_fails': ('Motion fails', 'motion', None),
    'reconsider': ('Motion to reconsider', 'motion', None), 'table_motion': ('Motion to table', 'motion', None),
    'divide_question': ('Divide the question', 'motion', None), 'suspend_rules': ('Suspend the rules', 'motion', None),
    'tie_vote': ('Tie vote', 'roll_call', None), 'roberts_rules': ("Robert's Rules", 'point_of_order', "Robert's Rules"),
    'decorum': ('Decorum', 'point_of_order', 'Decorum'), 'removed': ('Removal from the room', 'point_of_order', 'Removal'),
}
TOPICS = [k for k, _, g, _ in cp.PATTERNS if g == 'Topic']
COMPILED = {k: re.compile(rx) for k, _, _, rx in cp.PATTERNS}
KINDS = [(k, re.compile(rx, re.I)) for k, rx in cp.KINDS]
W_BEFORE, W_AFTER = 25, 45


def hms(s): return f'{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}'


def slugify(s): return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:60] or 'item'


def body_of(kind, title):
    b, name = BODY[kind]
    if re.search(r'work ?session|study session|workshop', title, re.I): b, name = 'work', name + ' work session'
    elif re.search(r'\bspecial\b', title, re.I): b, name = 'special', name + ' (special)'
    return b, name


def build_channel(cid, src, place, out, max_clips):
    eps, shards, turns, ord_items = [], collections.defaultdict(dict), [], collections.OrderedDict()
    slugs, tid, n_clip = collections.Counter(), 1, 0
    recs = []
    for rec in cp.records(src):
        lines = rec.get('lines'); title = rec.get('title') or ''
        kind = next((k for k, rx in KINDS if rx.search(title)), 'not_meeting')
        if not lines or kind == 'not_meeting' or not rec.get('date'): continue
        recs.append((rec, lines, title, kind))
    recs.sort(key=lambda x: x[0]['date'], reverse=True)
    for rec, lines, title, kind in recs:
        date = rec['date'][:10]; body, body_name = body_of(kind, title)
        base = f'{date}-{body}'; slugs[base] += 1; slug = base if slugs[base] == 1 else f'{base}-{slugs[base]}'
        starts, parts, pos = [], [], 0
        for t, txt in lines: starts.append(pos); parts.append(txt.lower()); pos += len(txt) + 1
        text = ' '.join(parts); times = [t for t, _ in lines]
        found = {k: [lines[bisect.bisect_right(starts, m.start()) - 1][0] for m in rx.finditer(text)] for k, rx in COMPILED.items()}
        present = [k for k, v in found.items() if v]
        moments = cp.ordinance_moments(text, starts, lines)
        watch = lambda s: f'https://archive.org/details/{rec["id"]}?start={max(0, s - 5)}'
        items = []
        for p, (t, otitle, reading, outcome, speakers) in enumerate(moments, 1):
            items.append({'meeting': slug, 'pos': p, 'itemNo': str(p), 'title': otitle, 'action': f'Heard: {outcome}' if outcome else 'Outcome not heard in captions', 'sponsor': '', 'consent': False,
                          'kind': 'ordinance', 'reading': reading, 'amountUsd': None, 'at': hms(t), 'watch': watch(t), 'publicSpeakersHeard': speakers})
            key = ' '.join(cp_tokens(otitle)[:6])
            it = ord_items.setdefault(key, {'title': otitle, 'readings': []})
            it['readings'].append({'date': date, 'body': body_name, 'stage': reading or 'heard', 'context': f'Outcome heard: {outcome or "not heard"}; public speakers heard: {speakers}', 'meeting': slug, 'itemNo': str(p), 'source': 'Machine captions (Internet Archive)', 'watch': watch(t)})
        clips = []
        if n_clip < max_clips:
            seen = set()
            for k, (lab, ev, pot) in EVENTS.items():
                for t in found.get(k, [])[:3]:
                    if (t // 30) in seen or n_clip >= max_clips: continue
                    seen.add(t // 30); n_clip += 1
                    a, b = max(0, t - W_BEFORE), t + W_AFTER
                    i0, i1 = bisect.bisect_left(times, a), bisect.bisect_right(times, b)
                    excerpt = ' '.join(lines[i][1] for i in range(i0, i1)).replace('&gt;&gt;', '—').strip()
                    clip = {'id': tid, 'speakerSlug': 'unidentified-speaker', 'speakerName': 'Unidentified speaker (machine captions)', 'speakerRole': 'Speaker not identified', 'meetingSlug': slug, 'date': date,
                            'season': int(date[:4]), 'body': body, 'bodyName': body_name, 'turnIndex': n_clip, 'startSec': a, 'endSec': b, 'durationSec': b - a, 'hms': hms(a),
                            'directMp4Url': watch(t), 'embedUrl': f'https://archive.org/details/{rec["id"]}', 'youtubeId': None, 'text': excerpt[:1200], 'ordinances': [],
                            'themes': [x for x in present if x in TOPICS][:5], 'verifiedClip': False, 'hasPointOfOrder': ev == 'point_of_order', 'pointOfOrderType': pot,
                            'parliamentaryEvents': [ev], 'momentLabel': lab, 'speakerUnverifiedReason': 'Excerpt from machine captions; the speaker is not identified.'}
                    tid += 1; clips.append(clip); turns.append(clip)
        tags = [EVENTS[k][0] for k in EVENTS if k in present][:4] + (['Ordinance titles heard'] if moments else [])
        bits = []
        if moments: bits.append(f'{len(moments)} ordinance title{"s" if len(moments) != 1 else ""} heard')
        for k, lab in [('public_comment', 'public comment'), ('public_hearing', 'public hearing'), ('time_up', 'speakers cut off for time'), ('point_of_order', 'point of order'), ('out_of_order', 'out of order'), ('executive_session', 'executive session')]:
            if k in present: bits.append(lab + (f' ×{len(found[k])}' if len(found[k]) > 1 and k in ('time_up', 'point_of_order', 'out_of_order') else ''))
        topics = [cp_label(k) for k in present if k in TOPICS][:5]
        logline = f'{body_name} · {date}. From machine captions: ' + (', '.join(bits) or 'no procedural moments heard') + '.' + (f' Topics: {", ".join(topics)}.' if topics else '')
        eps.append({'slug': slug, 'date': date, 'body': body, 'bodyName': body_name, 'season': int(date[:4]), 'title': title, 'logline': logline, 'phase': 'aired', 'featured': False, 'tags': tags,
                    'agendaUrl': None, 'minutesUrl': None, 'videoUrl': f'https://archive.org/details/{rec["id"]}', 'mp4Url': None, 'runtimeMin': round(lines[-1][0] / 60),
                    'extraLinks': [], 'itemCount': len(items), 'docCount': 0, 'turnCount': len(clips), 'voteCount': 0, 'archiveId': rec['id']})
        shards[int(date[:4])][slug] = {'items': items, 'docs': [], 'votes': [], 'briefs': [], 'turns': clips}
    if not eps: return None
    by_year = collections.Counter(e['season'] for e in eps); no = collections.Counter()
    for e in sorted(eps, key=lambda e: e['date']):
        no[e['season']] += 1; e['episodeNo'] = no[e['season']]; e['seasonSize'] = by_year[e['season']]
    ords = []
    for key, it in ord_items.items():
        rs = sorted(it['readings'], key=lambda r: r['date'])
        ords.append({'slug': 'o-' + slugify(key)[:40] + '-' + rs[0]['date'], 'key': key, 'title': it['title'], 'kind': 'Ordinance (title heard)', 'sources': [f'archive.org/{cid}'], 'firstDate': rs[0]['date'], 'lastDate': rs[-1]['date'], 'readings': rs})
    name, st = place.get('name', cid), place.get('state')
    d = f'{out}/cities/{cid}/data'; os.makedirs(f'{d}/seasons', exist_ok=True)
    first, last = min(e['date'] for e in eps), max(e['date'] for e in eps)
    city = {'id': cid, 'name': re.sub(r',\s*[A-Z]{2}$', '', name), 'region': STATES.get(st, st or ''), 'title': f'The Real Windy City · {name}', 'status': 'caption archive',
            'officialUrl': None, 'sourceChannel': f'https://archive.org/details/{cid}',
            'coverageNote': f'{len(eps):,} meetings from {first[:4]} to {last[:4]}, built from the machine captions of this government channel on the Internet Archive. Clips are caption excerpts around procedural moments with the speaker not identified; ordinances are titles heard read aloud, with the outcome heard in the next ten minutes. No official minutes, roll calls or documents are included yet. Captions mishear words: watch the linked moment before relying on anything here.',
            'editions': [{'title': 'Statistics for this place', 'url': f'../../places/{cid}/'}, {'title': 'All places', 'url': '../../places/'}, {'title': 'Source channel on the Internet Archive', 'url': f'https://archive.org/details/{cid}'}, {'title': 'Cheyenne archive', 'url': '../../'}, {'title': 'The Real Windy City on Facebook', 'url': FB}]}
    dump = lambda p, v: json.dump(v, open(f'{d}/{p}', 'w'), separators=(',', ':'))
    dump('city.json', city); dump('episodes_index.json', sorted(eps, key=lambda e: e['date'], reverse=True)); dump('speaker_turns.json', turns); dump('ordinances.json', ords)
    dump('speakers_directory.json', [{'slug': 'unidentified-speaker', 'name': 'Unidentified speaker (machine captions)', 'role': 'Speaker not identified', 'turnCount': len(turns), 'meetingCount': len({t['meetingSlug'] for t in turns}),
          'totalDurationSec': sum(t['durationSec'] for t in turns), 'firstDate': first, 'lastDate': last, 'topThemes': [], 'emotions': {}}] if turns else [])
    dump('people.json', []); dump('documents_compact.json', [])
    tense = max(eps, key=lambda e: (e['turnCount'], e['itemCount']))
    dump('featured.json', {'slug': tense['slug'], 'title': tense['title'], 'tagline': 'The meeting with the most procedural moments heard in its captions.', 'logline': tense['logline'], 'provenance': {'official': 'Not yet collected.', 'watchdog': 'Machine captions from the Internet Archive.'}})
    dump('provenance_videos.json', {'generatedAt': last, 'summaryStats': {'meetings': len(eps), 'clips': len(turns), 'ordinances': len(ords)}, 'masterFilms': [], 'chapters': [], 'investigativeReels': []})
    for y, v in shards.items(): dump(f'seasons/{y}.json', v)
    return {'id': cid, 'name': name, 'meetings': len(eps), 'clips': len(turns), 'ordinances': len(ords), 'first': first, 'last': last}


def fetch(url, tries=5):
    import time, urllib.request
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=600) as r: return r.read()
        except Exception as e:
            if i == tries - 1: raise
            print(f'  retry {i + 1} for {url}: {e}', file=sys.stderr); time.sleep(10 * (i + 1))


def cp_tokens(s):
    stop = {'ordinance', 'the', 'and', 'of', 'to', 'an', 'a', 'for', 'city', 'town', 'county', 'amending', 'chapter', 'section', 'code', 'municipal', 'that', 'this', 'with', 'by', 'in', 'on'}
    return [w for w in re.sub(r'[^a-z0-9 ]+', ' ', s.lower()).split() if w not in stop and not w.isdigit() and len(w) > 2]


def cp_label(k): return next(l for kk, l, _, _ in cp.PATTERNS if kk == k)


def edition_index(root_html):
    html = root_html.replace('href="./styles.css"', 'href="../../styles.css"').replace('src="./app.js"', 'src="../../app.js"')
    return html.replace('<script type="module"', '<script>window.RWC_BASE = "./";</script>\n  <script type="module"', 1)


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    out = a[0]; opt = lambda k: a[a.index(k) + 1] if k in a else None
    places = json.load(open(os.path.join(os.path.dirname(__file__), 'channel_places.json')))
    root = open(os.path.join(os.path.dirname(__file__), '..', 'index.html')).read()
    local, only, maxc = opt('--local'), (opt('--only') or '').split(',') if opt('--only') else None, int(opt('--max-clips') or 300)
    chans = cp.channels_from_releases() if not local else [{'id': f[:-3], 'complete': True, 'url': os.path.join(local, f)} for f in sorted(os.listdir(local)) if f.endswith('.gz')]
    built = []
    for ch in chans:
        if only and ch['id'] not in only: continue
        src = ch['url'] if local else io.BytesIO(fetch(ch['url']))
        try: r = build_channel(ch['id'], src, places.get(ch['id'], {}), out, maxc)
        except Exception as e: print(f'{ch["id"]}: failed: {e}', file=sys.stderr); continue
        if not r: continue
        open(f'{out}/cities/{ch["id"]}/index.html', 'w').write(edition_index(root).replace('<title>Civic public meeting records</title>', f'<title>{r["name"]} · The Real Windy City</title>'))
        built.append(r); print(f'{ch["id"]}: {r["meetings"]} meetings, {r["clips"]} clips, {r["ordinances"]} ordinances', file=sys.stderr)
    json.dump(built, open(f'{out}/cities/editions.json', 'w'), separators=(',', ':'))
    print(f'{len(built)} editions -> {out}/cities/')


if __name__ == '__main__':
    main()
