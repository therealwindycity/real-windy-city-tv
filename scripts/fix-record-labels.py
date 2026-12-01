"""Record-integrity fixes for real-windy-city-tv data. Run from the repo root."""
import json, re, glob, collections as C

def load(p): return json.load(open(p))
def dump(o, p): open(p, 'w').write(json.dumps(o, separators=(',', ':')))

turns = load('data/speaker_turns.json')
dirx = load('data/speakers_directory.json')
slugs = {d['slug']: d for d in dirx}
by_surname = C.defaultdict(set)
for d in dirx:
    for w in re.findall(r"[A-Z][a-z]+", d['name']):
        by_surname[w.lower()].add(d['slug'])

# A. Editorial cards and promotional exhibits: not meeting speech.
EDITORIAL_IDS = {1, 8, 9, 10, 11, 12} | set(range(16, 34))
# Advocacy text written about officials, not their speech.
UNATTRIB_IDS = {436, 2303, 2323}

MIN = re.compile(r"^(?:Mr\.|Ms\.|Mrs\.|Dr\.|Councilman|Councilwoman|Mayor) ([A-Z][a-z]+) (?:moved|raised|ruled|stated that|stated verbatim)\b")
INTRO = re.compile(r"([A-Z][a-z]+ [A-Z][a-z]+),? for the record|for the record,? (?:(?:um|uh),? )?([A-Z][a-z]+ [A-Z][a-z]+)|my name is ([A-Z][a-z]+(?: [A-Z][a-z]+)?)")
OFFICIAL = lambda t: (t.get('speakingCapacity') == 'Elected official') or re.search(r"Mayor|Council", t.get('speakerRole') or '')

log = C.Counter(); changes = []
editorial, kept = [], []
for t in turns:
    if t['id'] in EDITORIAL_IDS or t['speakerSlug'] == 'compiled-exhibit':
        editorial.append(t); log['editorial_removed'] += 1; continue
    text = t.get('text') or ''
    m = MIN.match(text)
    if m and not re.search(r"\b(I|I'm|I've|my|we)\b", text[:200]):
        t['sourceKind'] = 'minutes_text'
        t['sourceKindNote'] = 'Text from the official minutes, not a transcript of speech.'
        t['speakerUnverifiedReason'] = 'Official minutes text, not a transcript of speech; the named member is the one the minutes record.'
        actor = m.group(1).lower()
        cand = by_surname.get(actor, set())
        if len(cand) == 1 and t['speakerSlug'] not in cand:
            new = next(iter(cand)); changes.append((t['id'], t['speakerSlug'], new, 'minutes actor'))
            t['originalSpeakerSlug'] = t['speakerSlug']; t['speakerSlug'] = new
            t['speakerName'] = slugs[new]['name']; t['speakerRole'] = slugs[new].get('role', t.get('speakerRole'))
            log['minutes_actor_relabelled'] += 1
        log['minutes_text_marked'] += 1
    unat = t['id'] in UNATTRIB_IDS
    if not unat and OFFICIAL(t):
        for im in INTRO.finditer(text):
            name = (im.group(1) or im.group(2) or im.group(3) or '').strip()
            if not name: continue
            sur = name.split()[-1].lower()
            if sur not in t['speakerSlug']:
                unat = True; break
    if unat and t['speakerSlug'] != 'unattributed':
        changes.append((t['id'], t['speakerSlug'], 'unattributed', 'public-comment text under an official label'))
        t['originalSpeakerSlug'] = t['speakerSlug']; t['speakerSlug'] = 'unattributed'
        t['speakerName'] = 'Unattributed speaker (needs review)'; t['speakerRole'] = 'Unattributed'
        t['speakingCapacity'] = 'Unattributed'; t['representingOrg'] = None
        t['verifiedClip'] = False; t['speakerAttributionVerified'] = False
        t['attributionNote'] = 'The text includes another speaker introducing themselves or is commentary about the labelled official; the original label was removed pending review.'
        t['speakerUnverifiedReason'] = t['attributionNote']
        log['unattributed'] += 1
    kept.append(t)

# Directory: drop the exhibit pseudo-speaker, add the unattributed bucket, refresh counts.
cnt = C.Counter(t['speakerSlug'] for t in kept)
dirx = [d for d in dirx if d['slug'] != 'compiled-exhibit']
if 'unattributed' not in {d['slug'] for d in dirx}:
    dirx.append({'slug': 'unattributed', 'name': 'Unattributed speaker (needs review)', 'role': 'Unattributed', 'turnCount': 0})
for d in dirx:
    if d['slug'] in cnt or d['slug'] == 'unattributed': d['turnCount'] = cnt.get(d['slug'], 0)

dump(kept, 'data/speaker_turns.json'); dump(dirx, 'data/speakers_directory.json')
json.dump(editorial, open('data/editorial_exhibits.json', 'w'), indent=1)

# Shards carry copies of the turns; apply the same result by id.
keep_by_id = {t['id']: t for t in kept}
agenda_fixed = 0
WB = 'https://web.archive.org/web/2024/'
for f in sorted(glob.glob('data/seasons/*.json')):
    S = load(f); ch = False
    for k, m in S.items():
        if m.get('turns'):
            new = [keep_by_id[t['id']] for t in m['turns'] if t['id'] in keep_by_id]
            if new != m['turns']: m['turns'] = new; ch = True
        for key in ('agendaUrl', 'minutesUrl'):
            if isinstance(m.get(key), str) and m[key].startswith(WB): m[key] = m[key][len(WB):]; agenda_fixed += 1; ch = True
    if ch: dump(S, f)
E = load('data/episodes_index.json')
for e in E:
    for key in ('agendaUrl', 'minutesUrl'):
        if isinstance(e.get(key), str) and e[key].startswith(WB): e[key] = e[key][len(WB):]; agenda_fixed += 1
dump(E, 'data/episodes_index.json')
log['wayback_links_replaced'] = agenda_fixed
print(dict(log))
for c in changes: print(c)
