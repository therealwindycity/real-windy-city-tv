"""Meeting media table and downloads (captions + video) from the archive's GitHub releases."""
import os, re, subprocess, datetime
from .core import CFG, ROOT, path

MONTHS = {m: i + 1 for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                                          'September', 'October', 'November', 'December'])}
BODIES = [('City_Council', 'City Council'), ('Council_Work_Session', 'Council Work Session'), ('Work_Session', 'Work Session'),
          ('Finance_Committee', 'Finance Committee'), ('Public_Services_Committee', 'Public Services Committee'),
          ('Planning_Commission', 'Planning Commission'), ('Board_of_Adjustment', 'Board of Adjustment'),
          ('Historic_Preservation_Board', 'Historic Preservation Board')]

def parse_name(name):
    """-> (body label, date) from names like City_Council_-_04-27-26... or April_6_2026_Cheyenne_Planning_Commission_Meeting."""
    body = next((lab for key, lab in BODIES if key in name), 'Public meeting')
    if 'Goal_Setting' in name: body = 'City Council Goal Setting'
    m = re.search(r'(\d\d)-(\d\d)-(\d\d)', name)
    if m: return body, datetime.date(2000 + int(m.group(3)), int(m.group(1)), int(m.group(2)))
    m = re.search(r'(January|February|March|April|May|June|July|August|September|October|November|December)_(\d{1,2})_(\d{4})', name)
    if m: return body, datetime.date(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2)))
    m = re.search(r'(Sept?\.?|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Oct|Nov|Dec)\.?_(\d{1,2})_(20\d\d)', name)
    if m:
        ab = {'Sept': 9, 'Sep': 9, 'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'Jun': 6, 'Jul': 7, 'Aug': 8, 'Oct': 10, 'Nov': 11, 'Dec': 12}
        return body, datetime.date(int(m.group(3)), ab[m.group(1).rstrip('.')], int(m.group(2)))
    return body, None

def meetings():
    """All meetings in the media list: dict(tag, srt, mp4, body, date, key)."""
    out = []
    for line in open(os.path.join(ROOT, CFG['media_list'])):
        p = line.split()
        if len(p) < 3: continue
        tag, srt, mp4 = p[:3]
        body, date = parse_name(srt)
        if not date: continue
        out.append(dict(tag=tag, srt=srt, mp4=mp4, body=body, date=date.isoformat(), key=re.sub(r'(\.en)?(\.asr)?\.srt$', '', srt)))
    out.sort(key=lambda m: (m['date'], m['body']))
    return out

def _get(tag, name, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0: return dest
    url = f'{CFG["media_release_base"]}/{tag}/{name}'
    for _ in range(4):
        part = f'{dest}.{os.getpid()}.part'   # per-process temp name: two workers may fetch the same file
        r = subprocess.run(['curl', '-fsSL', '--retry', '3', '-o', part, url])
        if r.returncode == 0:
            os.replace(part, dest); return dest
        if os.path.exists(dest) and os.path.getsize(dest) > 0: return dest
    raise RuntimeError(f'download failed: {url}')

def ensure_srt(m):
    return _get(m['tag'], m['srt'], path('srt', m['srt']))

def media_url(m):
    """Final (signed) download URL for a meeting video, for ranged reads without downloading the whole file."""
    url = f'{CFG["media_release_base"]}/{m["tag"]}/{m["mp4"]}'
    r = subprocess.run(['curl', '-sIL', '-o', '/dev/null', '-w', '%{url_effective}', url], capture_output=True, text=True)
    return r.stdout.strip() or url

def local_media(m):
    p = path('media', m['mp4'])
    return p if os.path.exists(p) and os.path.getsize(p) > 0 else None

def ensure_media(m):
    return _get(m['tag'], m['mp4'], path('media', m['mp4']))

def by_key():
    return {m['key']: m for m in meetings()}
